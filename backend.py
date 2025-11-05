# Backend.py : FastAPI application for KMRL Document Management System

from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlmodel import Session, select
from database import User, Document, ForwardHistory, DocumentAnnotation, RoutingRule, init_db, get_session, engine
from typing import List, Optional
import shutil
import os
import hashlib
from pathlib import Path
import json
from datetime import datetime, timedelta

# Import from local modules
from database import User, Document, ForwardHistory, init_db, get_session, engine
from auth import hash_password, verify_password, create_access_token, verify_token
from document_processing import extract_text_from_file
from groq_service import generate_summary

app = FastAPI(title="KMRL Document Management API")
security = HTTPBearer()

UPLOAD_DIR = "./uploads"
Path(UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

def safe_parse_receiving_departments(receiving_departments):
    """
    Safely parse receiving_departments field that could be either:
    - A JSON string (from SQLite or manual input)
    - A Python list (from PostgreSQL JSON column)
    """
    if isinstance(receiving_departments, list):
        return receiving_departments
    elif isinstance(receiving_departments, str):
        try:
            parsed = json.loads(receiving_departments)
            return parsed if isinstance(parsed, list) else [parsed]
        except (json.JSONDecodeError, TypeError):
            return [receiving_departments]
    else:
        return []

def safe_serialize_receiving_departments(receiving_departments):
    """
    Safely serialize receiving_departments for database storage
    """
    if isinstance(receiving_departments, list):
        return json.dumps(receiving_departments)
    elif isinstance(receiving_departments, str):
        # Try to parse and re-serialize to ensure valid JSON
        try:
            parsed = json.loads(receiving_departments)
            return json.dumps(parsed if isinstance(parsed, list) else [parsed])
        except (json.JSONDecodeError, TypeError):
            return json.dumps([receiving_departments])
    else:
        return json.dumps([])

# Document classification helper function
def classify_document(text, title):
    """Classify document based on content analysis"""
    # Simplified classification rules based on keywords
    # In a real-world scenario, this would use a proper ML model
    
    # Document type classification
    classification = "General"
    
    finance_keywords = ['budget', 'financial', 'expense', 'payment', 'invoice', 'cost', 'fund', 'revenue']
    hr_keywords = ['employee', 'staff', 'recruitment', 'hiring', 'appraisal', 'payroll', 'leave', 'vacation']
    legal_keywords = ['legal', 'contract', 'agreement', 'compliance', 'policy', 'regulation', 'terms']
    engineering_keywords = ['technical', 'specification', 'design', 'maintenance', 'construction', 'project plan']
    procurement_keywords = ['tender', 'purchase', 'vendor', 'supplier', 'quotation', 'bid', 'procurement']
    operations_keywords = ['operations', 'procedure', 'process', 'workflow', 'operational', 'schedule']
    admin_keywords = ['administrative', 'management', 'facility', 'office', 'resource', 'admin', 'general']
    
    combined_text = f"{title} {text}".lower()
    
    if any(keyword in combined_text for keyword in finance_keywords):
        classification = "Finance"
    elif any(keyword in combined_text for keyword in hr_keywords):
        classification = "HR"
    elif any(keyword in combined_text for keyword in legal_keywords):
        classification = "Legal"
    elif any(keyword in combined_text for keyword in engineering_keywords):
        classification = "Engineering"
    elif any(keyword in combined_text for keyword in procurement_keywords):
        classification = "Procurement"
    elif any(keyword in combined_text for keyword in operations_keywords):
        classification = "Operations"
    elif any(keyword in combined_text for keyword in admin_keywords):
        classification = "Administrative"
    
    # Urgency detection
    urgency = "medium"  # Default urgency level
    
    urgent_keywords = ['urgent', 'immediate', 'asap', 'critical', 'emergency', 'priority', 'deadline']
    low_priority_keywords = ['fyi', 'information only', 'low priority', 'when convenient', 'routine']
    
    if any(keyword in combined_text for keyword in urgent_keywords):
        urgency = "high"
    elif any(keyword in combined_text for keyword in low_priority_keywords):
        urgency = "low"
    
    return {
        "classification": classification,
        "urgency_level": urgency
    }

# Dependency for getting current user
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), 
                     session: Session = Depends(get_session)):
    token = credentials.credentials
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    email = payload.get("sub")
    user = session.exec(select(User).where(User.email == email)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

# Initialize demo users
@app.on_event("startup")
def startup_event():
    init_db()
    with Session(engine) as session:
        # Check if users exist
        existing_users = session.exec(select(User)).all()
        if not existing_users:
            demo_users = [
                User(name="Admin", email="admin@kmrl.in", password_hash=hash_password("Admin@123"), 
                     department="Administration", role="admin"),
                User(name="HR Department", email="hr@kmrl.in", password_hash=hash_password("Hr@123"), 
                     department="HR", role="department"),
                User(name="Engineering Department", email="eng@kmrl.in", password_hash=hash_password("Eng@123"), 
                     department="Engineering", role="department"),
                User(name="Procurement Department", email="proc@kmrl.in", password_hash=hash_password("Proc@123"), 
                     department="Procurement", role="department"),
                User(name="Finance Department", email="fin@kmrl.in", password_hash=hash_password("Fin@123"), 
                     department="Finance", role="department"),
                User(name="Legal Department", email="legal@kmrl.in", password_hash=hash_password("Legal@123"), 
                     department="Legal", role="department"),
                User(name="Operations Department", email="ops@kmrl.in", password_hash=hash_password("Ops@123"), 
                     department="Operations", role="department"),
            ]
            for user in demo_users:
                session.add(user)
            session.commit()

# Update the document upload endpoint to include classification
@app.post("/documents/upload")
async def upload_document(
    title: str = Form(...),
    description: str = Form(...),
    receiving_departments: str = Form(...),  # JSON string
    file: UploadFile = File(...),
    domain: Optional[str] = Form("General"),
    document_type: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Check file type
    file_ext = file.filename.split(".")[-1].lower()
    if file_ext not in ["pdf", "docx", "jpg", "jpeg", "png"]:
        raise HTTPException(status_code=400, detail="Unsupported file type")
    
    # Read file content for hashing
    file_content = await file.read()
    file_hash = hashlib.sha256(file_content).hexdigest()
    
    # Check if file with same hash already exists
    existing_doc = session.exec(select(Document).where(Document.file_hash == file_hash)).first()
    
    if existing_doc:
        # File with same content already exists
        return {
            "message": "Duplicate document detected",
            "is_duplicate": True,
            "existing_document": {
                "id": existing_doc.id,
                "title": existing_doc.title,
                "uploaded_by": existing_doc.uploader_department,
                "uploaded_at": existing_doc.created_at.isoformat(),
                "file_path": existing_doc.file_path
            },
            "action": "file_reused",
            "storage_saved": f"{len(file_content)} bytes"
        }
    
    # Save new file (only if it's not a duplicate)
    file_path = os.path.join(UPLOAD_DIR, f"{datetime.utcnow().timestamp()}_{file.filename}")
    with open(file_path, "wb") as buffer:
        buffer.write(file_content)
    print(f"Saved new file: {file_path}")
    
    # Reset file position for potential text extraction
    await file.seek(0)
    
    # Parse receiving departments
    import json
    receiving_depts = safe_parse_receiving_departments(receiving_departments)
    
    # Extract text for classification
    text = extract_text_from_file(file_path, file_ext)
    
    # Classify document
    classification_result = classify_document(text if text else "", title)
    
    # Create document record
    doc = Document(
        title=title,
        description=description,
        uploader_department=current_user.department,
        receiving_departments=safe_serialize_receiving_departments(receiving_depts),
        file_path=file_path,
        file_type=file_ext,
        file_hash=file_hash,
        domain=domain,
        document_type=document_type,
        classification=classification_result["classification"],
        urgency_level=classification_result["urgency_level"]
    )
    session.add(doc)
    session.commit()
    session.refresh(doc)
    
    # Apply routing rules
    if text:
        auto_route_document(doc, text, session)
    
    # Generate summary
    if text and len(text) > 50:
        summaries = generate_summary(text)
        doc.summary_en = summaries["summary_en"]
        doc.summary_ml = summaries["summary_ml"]
        session.add(doc)
        session.commit()
    
    return {
        "message": "Document uploaded successfully", 
        "document_id": doc.id,
        "is_duplicate": False,
        "file_hash": file_hash,
        "file_size": len(file_content)
    }

@app.post("/documents/check-duplicate")
async def check_duplicate(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Check if a file is a duplicate before upload"""
    try:
        # Read file content for hashing
        file_content = await file.read()
        file_hash = hashlib.sha256(file_content).hexdigest()
        
        # Check if file with same hash already exists
        existing_doc = session.exec(select(Document).where(Document.file_hash == file_hash)).first()
        
        if existing_doc:
            return {
                "is_duplicate": True,
                "existing_document": {
                    "id": existing_doc.id,
                    "title": existing_doc.title,
                    "uploaded_by": existing_doc.uploader_department,
                    "uploaded_at": existing_doc.created_at.isoformat(),
                    "description": existing_doc.description
                },
                "file_hash": file_hash,
                "message": "This file already exists in the system"
            }
        else:
            return {
                "is_duplicate": False,
                "file_hash": file_hash,
                "file_size": len(file_content),
                "message": "File is unique and can be uploaded"
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking duplicate: {str(e)}")

@app.get("/documents/storage-stats")
def get_storage_stats(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get storage efficiency statistics"""
    try:
        # Count total documents
        total_docs = session.exec(select(Document)).all()
        
        # Group by file hash to find duplicates
        hash_groups = {}
        total_size = 0
        unique_files = set()
        
        for doc in total_docs:
            if doc.file_hash:
                if doc.file_hash not in hash_groups:
                    hash_groups[doc.file_hash] = []
                hash_groups[doc.file_hash].append(doc)
                unique_files.add(doc.file_hash)
                
                # Calculate file size (approximate)
                try:
                    if os.path.exists(doc.file_path):
                        file_size = os.path.getsize(doc.file_path)
                        if doc.file_hash not in [h for h in unique_files if h != doc.file_hash]:
                            total_size += file_size
                except:
                    pass
        
        duplicate_groups = {k: v for k, v in hash_groups.items() if len(v) > 1}
        storage_saved = sum(
            len(docs) - 1 for docs in duplicate_groups.values()
        ) * (total_size / len(unique_files) if unique_files else 0)
        
        return {
            "total_documents": len(total_docs),
            "unique_files": len(unique_files),
            "duplicate_groups": len(duplicate_groups),
            "storage_saved_estimate": f"{storage_saved / (1024*1024):.2f} MB",
            "efficiency_percentage": f"{((len(total_docs) - len(unique_files)) / len(total_docs) * 100) if total_docs else 0:.1f}%"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting storage stats: {str(e)}")

# Add function for automatic document routing
def auto_route_document(doc, text, session):
    """Apply routing rules to document based on content"""
    # Get all active routing rules
    rules = session.exec(select(RoutingRule).where(RoutingRule.active == True)).all()
    
    if not rules:
        return
    
    # Parse existing receiving departments
    import json
    receiving_depts = safe_parse_receiving_departments(doc.receiving_departments)
    
    # Check each rule against document text
    combined_text = f"{doc.title} {doc.description} {text}".lower()
    new_depts = []
    
    for rule in rules:
        if rule.keyword.lower() in combined_text and rule.target_department not in receiving_depts:
            receiving_depts.append(rule.target_department)
            new_depts.append(rule.target_department)
            
            # Add forwarding history entry
            history = ForwardHistory(
                document_id=doc.id,
                from_department="System (Auto-Routing)",
                to_department=rule.target_department,
                timestamp=datetime.utcnow()
            )
            session.add(history)
    
    if new_depts:
        doc.receiving_departments = safe_serialize_receiving_departments(receiving_depts)
        session.add(doc)
        session.commit()
        print(f"Auto-routed document to: {', '.join(new_depts)}")

# Add endpoints for routing rules management
@app.post("/rules/create")
def create_routing_rule(
    keyword: str = Form(...),
    target_department: str = Form(...),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Create new routing rule
    rule = RoutingRule(
        department=current_user.department,
        keyword=keyword,
        target_department=target_department,
        description=description
    )
    session.add(rule)
    session.commit()
    
    return {"message": "Routing rule created successfully", "rule_id": rule.id}

@app.get("/rules/list")
def list_routing_rules(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # List routing rules for current department
    rules = session.exec(select(RoutingRule).where(RoutingRule.department == current_user.department)).all()
    
    return [
        {
            "id": rule.id,
            "keyword": rule.keyword,
            "target_department": rule.target_department,
            "description": rule.description,
            "active": rule.active,
            "created_at": rule.created_at.isoformat()
        }
        for rule in rules
    ]

@app.delete("/rules/{rule_id}")
def delete_routing_rule(
    rule_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Delete routing rule
    rule = session.get(RoutingRule, rule_id)
    
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    # Check ownership
    if rule.department != current_user.department and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    
    session.delete(rule)
    session.commit()
    
    return {"message": "Rule deleted successfully"}

# Add endpoints for annotations
@app.post("/documents/annotate")
def add_annotation(
    doc_id: int = Form(...),
    text: str = Form(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Check if document exists
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Check access
    import json
    receiving_depts = safe_parse_receiving_departments(doc.receiving_departments)
    
    if current_user.role != "admin" and \
       current_user.department != doc.uploader_department and \
       current_user.department not in receiving_depts:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Create annotation
    annotation = DocumentAnnotation(
        document_id=doc_id,
        department=current_user.department,
        text=text
    )
    
    session.add(annotation)
    session.commit()
    
    return {"message": "Annotation added successfully"}

@app.get("/documents/{doc_id}/annotations")
def get_annotations(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Check if document exists
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Check access
    import json
    receiving_depts = safe_parse_receiving_departments(doc.receiving_departments)
    
    if current_user.role != "admin" and \
       current_user.department != doc.uploader_department and \
       current_user.department not in receiving_depts:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get annotations
    annotations = session.exec(
        select(DocumentAnnotation).where(DocumentAnnotation.document_id == doc_id)
    ).all()
    
    return [
        {
            "id": anno.id,
            "department": anno.department,
            "text": anno.text,
            "created_at": anno.created_at.isoformat()
        }
        for anno in annotations
    ]

# Auth endpoints
@app.post("/auth/login")
def login(email: str = Form(...), password: str = Form(...), session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == email)).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_access_token(data={"sub": user.email, "role": user.role, "department": user.department})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "name": user.name,
            "email": user.email,
            "department": user.department,
            "role": user.role
        }
    }

@app.post("/auth/register")
def register(name: str = Form(...), email: str = Form(...), password: str = Form(...), 
             department: str = Form(...), current_user: User = Depends(get_current_user),
             session: Session = Depends(get_session)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only admin can create users")
    
    existing_user = session.exec(select(User).where(User.email == email)).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    new_user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        department=department,
        role="department"
    )
    session.add(new_user)
    session.commit()
    session.refresh(new_user)
    return {"message": "User created successfully", "user_id": new_user.id}

@app.get("/documents/list")
def list_documents(
    current_user: User = Depends(get_current_user), 
    session: Session = Depends(get_session),
    search: Optional[str] = None,
    department: Optional[str] = None,
    doc_type: Optional[str] = None,
    urgency: Optional[str] = None,
    domain: Optional[str] = None,
    document_type: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None
):
    try:
        docs = session.exec(select(Document)).all()
        
        # Filter documents based on access
        accessible_docs = []
        for doc in docs:
            try:
                import json
                receiving_depts = safe_parse_receiving_departments(doc.receiving_departments)
                
                # Check basic access
                if current_user.role != "admin" and \
                   current_user.department != doc.uploader_department and \
                   current_user.department not in receiving_depts:
                    continue
                
                doc_data = {
                    "id": doc.id,
                    "title": doc.title,
                    "description": doc.description,
                    "uploader_department": doc.uploader_department,
                    "receiving_departments": receiving_depts,
                    "file_type": doc.file_type,
                    "file_path": doc.file_path,
                    "created_at": doc.created_at.isoformat(),
                    "domain": getattr(doc, 'domain', "General"),
                    "document_type": getattr(doc, 'document_type', None),
                    "classification": getattr(doc, 'classification', None),
                    "urgency_level": getattr(doc, 'urgency_level', "medium")
                }
                
                # Apply filters
                if search and search.lower() not in doc.title.lower() and search.lower() not in doc.description.lower():
                    if not getattr(doc, 'summary_en', '') or search.lower() not in doc.summary_en.lower():
                        continue
                
                if department and department != "All Departments" and doc.uploader_department != department and department not in receiving_depts:
                    continue
                
                if doc_type:
                    if doc_type == "Incoming" and doc.uploader_department == current_user.department:
                        continue
                    elif doc_type == "Outgoing" and doc.uploader_department != current_user.department:
                        continue
                
                # Domain and document type filtering
                if domain and getattr(doc, 'domain', '') != domain:
                    continue
                    
                if document_type and getattr(doc, 'document_type', '') != document_type:
                    continue
                
                # Urgency filtering
                if urgency and getattr(doc, 'urgency_level', '').lower() != urgency.lower():
                    continue
                
                # Date filtering
                if date_from or date_to:
                    if date_from:
                        from_date = datetime.fromisoformat(date_from)
                        if doc.created_at < from_date:
                            continue
                    
                    if date_to:
                        to_date = datetime.fromisoformat(date_to)
                        if doc.created_at > to_date:
                            continue
                
                accessible_docs.append(doc_data)
            
            except Exception as e:
                print(f"Error processing document {doc.id}: {str(e)}")
                continue
        
        return accessible_docs
    
    except Exception as e:
        print(f"Error in list_documents: {str(e)}")
        return []
    
    return accessible_docs

@app.get("/documents/{doc_id}")
def get_document(doc_id: int, current_user: User = Depends(get_current_user),
                 session: Session = Depends(get_session)):
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    import json
    receiving_depts = safe_parse_receiving_departments(doc.receiving_departments)
    
    # Check access
    if current_user.role != "admin" and \
       current_user.department != doc.uploader_department and \
       current_user.department not in receiving_depts:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return {
        "id": doc.id,
        "title": doc.title,
        "description": doc.description,
        "uploader_department": doc.uploader_department,
        "receiving_departments": receiving_depts,
        "file_path": doc.file_path,
        "file_type": doc.file_type,
        "created_at": doc.created_at.isoformat(),
        "domain": doc.domain if hasattr(doc, 'domain') else "General",
        "document_type": doc.document_type if hasattr(doc, 'document_type') else None,
        "classification": doc.classification if hasattr(doc, 'classification') else None,
        "urgency_level": doc.urgency_level if hasattr(doc, 'urgency_level') else "medium",
        "summary_en": doc.summary_en,
        "summary_ml": doc.summary_ml
    }

@app.post("/documents/forward")
def forward_document(doc_id: int = Form(...), to_departments: str = Form(...),
                     current_user: User = Depends(get_current_user),
                     session: Session = Depends(get_session)):
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    import json
    to_depts = json.loads(to_departments)
    receiving_depts = safe_parse_receiving_departments(doc.receiving_departments)
    
    # Add new departments
    for dept in to_depts:
        if dept not in receiving_depts:
            receiving_depts.append(dept)
        
        # Log forward history
        history = ForwardHistory(
            document_id=doc_id,
            from_department=current_user.department,
            to_department=dept,
            timestamp=datetime.utcnow()
        )
        session.add(history)
    
    doc.receiving_departments = safe_serialize_receiving_departments(receiving_depts)
    session.add(doc)
    session.commit()
    
    return {"message": "Document forwarded successfully"}

@app.get("/history/{doc_id}")
def get_forward_history(doc_id: int, current_user: User = Depends(get_current_user),
                        session: Session = Depends(get_session)):
    history = session.exec(select(ForwardHistory).where(ForwardHistory.document_id == doc_id)).all()
    return [
        {
            "from_department": h.from_department,
            "to_department": h.to_department,
            "timestamp": h.timestamp.isoformat()
        }
        for h in history
    ]

@app.post("/documents/regenerate-summary/{doc_id}")
def regenerate_summary(doc_id: int, current_user: User = Depends(get_current_user),
                       session: Session = Depends(get_session)):
    doc = session.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    text = extract_text_from_file(doc.file_path, doc.file_type)
    if text and len(text) > 50:
        summaries = generate_summary(text)
        doc.summary_en = summaries["summary_en"]
        doc.summary_ml = summaries["summary_ml"]
        session.add(doc)
        session.commit()
        return {"message": "Summary regenerated successfully"}
    else:
        raise HTTPException(status_code=400, detail="Could not extract text from document")

# Admin endpoints
@app.get("/admin/users")
def list_users(current_user: User = Depends(get_current_user),
               session: Session = Depends(get_session)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    users = session.exec(select(User)).all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "department": u.department,
            "role": u.role,
            "created_at": u.created_at.isoformat()
        }
        for u in users
    ]

@app.delete("/admin/users/{user_id}")
def delete_user(user_id: int, current_user: User = Depends(get_current_user),
                session: Session = Depends(get_session)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.role == "admin":
        raise HTTPException(status_code=400, detail="Cannot delete admin user")
    
    session.delete(user)
    session.commit()
    return {"message": "User deleted successfully"}

@app.post("/admin/reset-password")
def reset_password(user_id: int = Form(...), new_password: str = Form(...),
                   current_user: User = Depends(get_current_user),
                   session: Session = Depends(get_session)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.password_hash = hash_password(new_password)
    session.add(user)
    session.commit()
    return {"message": "Password reset successfully"}