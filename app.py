import streamlit as st
from streamlit_option_menu import option_menu
import requests
import json
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000"

# Custom CSS for KMRL theme
st.set_page_config(page_title="KMRL Document Management", page_icon="🚇", layout="wide")

st.markdown("""
<style>
    .main {
        background-color: #f0f2f6;
    }
    .stButton>button {
        background-color: #0066cc;
        color: white;
        border-radius: 5px;
        padding: 0.5rem 1rem;
        font-weight: 600;
    }
    .stButton>button:hover {
        background-color: #0052a3;
    }
    .doc-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
    .header-title {
        color: #0066cc;
        font-size: 2.5rem;
        font-weight: 700;
        text-align: center;
        margin-bottom: 2rem;
    }
    .summary-box {
        background: #e8f4f8;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #0066cc;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Session state initialization
if 'token' not in st.session_state:
    st.session_state.token = None
if 'user' not in st.session_state:
    st.session_state.user = None

def api_call(endpoint, method="GET", data=None, files=None):
    """Make API call with authentication"""
    headers = {}
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    
    url = f"{API_BASE_URL}{endpoint}"
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            if files:
                response = requests.post(url, headers=headers, data=data, files=files)
            else:
                response = requests.post(url, headers=headers, data=data)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers)
        
        if response.status_code in [200, 201]:
            return response.json()
        else:
            st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
            return None
    except Exception as e:
        st.error(f"Connection error: {str(e)}")
        return None

def login_page():
    """Login page"""
    st.markdown('<p class="header-title">🚇 KMRL Document Management System</p>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("### Login to Your Account")
        email = st.text_input("Email", placeholder="user@kmrl.in")
        password = st.text_input("Password", type="password")
        
        if st.button("Login", use_container_width=True):
            data = {"email": email, "password": password}
            result = api_call("/auth/login", "POST", data)
            
            if result:
                st.session_state.token = result["access_token"]
                st.session_state.user = result["user"]
                st.success("Login successful!")
                st.rerun()
        
        with st.expander("Demo Credentials"):
            st.markdown("""
            - **Admin**: admin@kmrl.in / Admin@123
            - **HR**: hr@kmrl.in / Hr@123
            - **Engineering**: eng@kmrl.in / Eng@123
            - **Procurement**: proc@kmrl.in / Proc@123
            - **Finance**: fin@kmrl.in / Fin@123
            - **Legal**: legal@kmrl.in / Legal@123
            - **Operations**: ops@kmrl.in / Ops@123
            """)

def dashboard_page():
    """Main dashboard"""
    st.markdown(f'<p class="header-title">📊 {st.session_state.user["department"]} Dashboard</p>', unsafe_allow_html=True)
    
    # Fetch documents
    docs = api_call("/documents/list")
    
    if docs:
        st.markdown(f"### 📥 Document Inbox ({len(docs)} documents)")
        
        for doc in docs:
            with st.container():
                st.markdown('<div class="doc-card">', unsafe_allow_html=True)
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.markdown(f"**📄 {doc['title']}**")
                    st.caption(f"From: {doc['uploader_department']} | Date: {doc['created_at'][:10]}")
                    st.write(doc['description'][:150] + "...")
                    st.caption(f"Recipients: {', '.join(doc['receiving_departments'])}")
                
                with col2:
                    if st.button("View Details", key=f"view_{doc['id']}", use_container_width=True):
                        st.session_state.selected_doc = doc['id']
                        st.session_state.page = "view_document"
                        st.rerun()
                    
                    if st.button("Forward", key=f"forward_{doc['id']}", use_container_width=True):
                        st.session_state.selected_doc = doc['id']
                        st.session_state.page = "forward"
                        st.rerun()
                
                st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info("No documents available")

def upload_page():
    """Document upload page"""
    st.markdown('<p class="header-title">📤 Upload Document</p>', unsafe_allow_html=True)
    
    title = st.text_input("Document Title")
    description = st.text_area("Description")
    
    departments = ["HR", "Engineering", "Procurement", "Finance", "Legal", "Operations", "Administration"]
    current_dept = st.session_state.user["department"]
    available_depts = [d for d in departments if d != current_dept]
    
    receiving_depts = st.multiselect("Select Receiving Departments", available_depts)
    
    uploaded_file = st.file_uploader("Choose file", type=["pdf", "docx", "jpg", "png"])
    
    if st.button("Upload Document"):
        if title and description and receiving_depts and uploaded_file:
            files = {"file": uploaded_file}
            data = {
                "title": title,
                "description": description,
                "receiving_departments": json.dumps(receiving_depts)
            }
            
            with st.spinner("Uploading and generating AI summary..."):
                result = api_call("/documents/upload", "POST", data, files)
            
            if result:
                st.success("✅ Document uploaded successfully with AI summary!")
                st.balloons()
        else:
            st.error("Please fill all fields")

def view_document_page():
    """View document details and summary"""
    if 'selected_doc' not in st.session_state:
        st.error("No document selected")
        if st.button("← Back to Dashboard"):
            st.session_state.page = "dashboard"
            st.rerun()
        return
    
    doc_id = st.session_state.selected_doc
    doc = api_call(f"/documents/{doc_id}")
    
    if doc:
        # Back button
        if st.button("← Back to Dashboard"):
            st.session_state.page = "dashboard"
            st.rerun()
        
        st.markdown(f'<p class="header-title">📄 {doc["title"]}</p>', unsafe_allow_html=True)
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown(f"**Description:** {doc['description']}")
            st.caption(f"Uploaded by: {doc['uploader_department']} on {doc['created_at'][:10]}")
            st.caption(f"File type: {doc['file_type'].upper()}")
            st.caption(f"Recipients: {', '.join(doc['receiving_departments'])}")
        
        with col2:
            if st.button("🔄 Regenerate Summary", use_container_width=True):
                with st.spinner("Regenerating summary..."):
                    result = api_call(f"/documents/regenerate-summary/{doc_id}", "POST")
                    if result:
                        st.success("Summary regenerated!")
                        st.rerun()
        
        st.divider()
        
        # Display AI Summary
        if doc.get("summary_en"):
            st.markdown("### 🤖 AI-Generated Summary")
            
            tab1, tab2 = st.tabs(["English", "Malayalam"])
            
            with tab1:
                st.markdown(f'<div class="summary-box">{doc["summary_en"]}</div>', unsafe_allow_html=True)
            
            with tab2:
                st.markdown(f'<div class="summary-box">{doc.get("summary_ml", "Not available")}</div>', unsafe_allow_html=True)
        else:
            st.info("No AI summary available for this document")
        
        st.divider()
        
        # Forward History
        history = api_call(f"/history/{doc_id}")
        if history:
            st.markdown("### 📜 Forwarding History")
            for h in history:
                st.caption(f"✉️ From **{h['from_department']}** → **{h['to_department']}** on {h['timestamp'][:10]}")
        else:
            st.info("No forwarding history yet")
    else:
        st.error("Failed to load document details")
        if st.button("← Back to Dashboard"):
            st.session_state.page = "dashboard"
            st.rerun()

def forward_page():
    """Forward document to other departments"""
    if 'selected_doc' not in st.session_state:
        st.error("No document selected")
        if st.button("← Back to Dashboard"):
            st.session_state.page = "dashboard"
            st.rerun()
        return
    
    doc_id = st.session_state.selected_doc
    doc = api_call(f"/documents/{doc_id}")
    
    if doc:
        # Back button
        if st.button("← Back to Dashboard"):
            st.session_state.page = "dashboard"
            st.rerun()
        
        st.markdown(f'<p class="header-title">➡️ Forward: {doc["title"]}</p>', unsafe_allow_html=True)
        
        st.info(f"**Current Recipients:** {', '.join(doc['receiving_departments'])}")
        
        departments = ["HR", "Engineering", "Procurement", "Finance", "Legal", "Operations", "Administration"]
        current_dept = st.session_state.user["department"]
        receiving = doc["receiving_departments"]
        
        available = [d for d in departments if d != current_dept and d not in receiving]
        
        if not available:
            st.warning("This document has already been forwarded to all departments.")
            if st.button("← Go Back"):
                st.session_state.page = "dashboard"
                st.rerun()
            return
        
        to_depts = st.multiselect("Forward to Departments", available)
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✉️ Forward Document", use_container_width=True):
                if to_depts:
                    data = {
                        "doc_id": doc_id,
                        "to_departments": json.dumps(to_depts)
                    }
                    result = api_call("/documents/forward", "POST", data)
                    
                    if result:
                        st.success(f"✅ Document forwarded to: {', '.join(to_depts)}")
                        st.balloons()
                        st.session_state.page = "dashboard"
                        st.rerun()
                else:
                    st.error("Please select at least one department")
        
        with col2:
            if st.button("Cancel", use_container_width=True):
                st.session_state.page = "dashboard"
                st.rerun()
    else:
        st.error("Failed to load document details")
        if st.button("← Back to Dashboard"):
            st.session_state.page = "dashboard"
            st.rerun()

def admin_panel():
    """Admin panel for user management"""
    st.markdown('<p class="header-title">⚙️ Admin Panel</p>', unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["User Management", "Create New User"])
    
    with tab1:
        st.markdown("### 👥 All Users")
        users = api_call("/admin/users")
        
        if users:
            for user in users:
                with st.container():
                    st.markdown('<div class="doc-card">', unsafe_allow_html=True)
                    col1, col2, col3 = st.columns([2, 2, 1])
                    
                    with col1:
                        st.markdown(f"**{user['name']}**")
                        st.caption(f"{user['email']}")
                    
                    with col2:
                        st.write(f"Department: {user['department']}")
                        st.caption(f"Role: {user['role']}")
                    
                    with col3:
                        if user['role'] != 'admin':
                            if st.button("Delete", key=f"del_{user['id']}"):
                                result = api_call(f"/admin/users/{user['id']}", "DELETE")
                                if result:
                                    st.success("User deleted")
                                    st.rerun()
                    
                    st.markdown('</div>', unsafe_allow_html=True)
    
    with tab2:
        st.markdown("### ➕ Create New User")
        
        name = st.text_input("Full Name")
        email = st.text_input("Email Address")
        password = st.text_input("Password", type="password")
        department = st.selectbox("Department", 
            ["HR", "Engineering", "Procurement", "Finance", "Legal", "Operations", "Administration"])
        
        if st.button("Create User"):
            if name and email and password and department:
                data = {
                    "name": name,
                    "email": email,
                    "password": password,
                    "department": department
                }
                result = api_call("/auth/register", "POST", data)
                
                if result:
                    st.success("✅ User created successfully!")
            else:
                st.error("Please fill all fields")

def history_page():
    """View all forwarding history"""
    st.markdown('<p class="header-title">📜 Document History</p>', unsafe_allow_html=True)
    
    docs = api_call("/documents/list")
    
    if docs:
        for doc in docs:
            history = api_call(f"/history/{doc['id']}")
            if history:
                st.markdown(f"### {doc['title']}")
                for h in history:
                    st.write(f"• From **{h['from_department']}** → **{h['to_department']}** on {h['timestamp'][:10]}")
                st.divider()

# Main App Logic
def main():
    if not st.session_state.token:
        login_page()
    else:
        # Sidebar navigation
        with st.sidebar:
            st.markdown(f"### Welcome, {st.session_state.user['name']}")
            st.caption(f"Department: {st.session_state.user['department']}")
            st.divider()
            
            menu_items = ["Dashboard", "Upload Document", "History"]
            menu_icons = ["speedometer2", "cloud-upload", "clock-history"]
            
            if st.session_state.user['role'] == 'admin':
                menu_items.append("Admin Panel")
                menu_icons.append("gear")
            
            selected = option_menu(
                "Navigation",
                menu_items,
                icons=menu_icons,
                menu_icon="list",
                default_index=0,
            )
            
            st.divider()
            
            if st.button("🚪 Logout", use_container_width=True):
                st.session_state.token = None
                st.session_state.user = None
                if 'selected_doc' in st.session_state:
                    del st.session_state.selected_doc
                if 'page' in st.session_state:
                    del st.session_state.page
                st.rerun()
        
        # Initialize page state
        if 'page' not in st.session_state:
            st.session_state.page = "dashboard"
        
        # Handle menu navigation (only if not on view/forward page)
        if st.session_state.page not in ["view_document", "forward"]:
            if selected == "Dashboard":
                st.session_state.page = "dashboard"
            elif selected == "Upload Document":
                st.session_state.page = "upload"
            elif selected == "History":
                st.session_state.page = "history"
            elif selected == "Admin Panel":
                st.session_state.page = "admin"
        
        # Render pages
        if st.session_state.page == "dashboard":
            dashboard_page()
        elif st.session_state.page == "upload":
            upload_page()
        elif st.session_state.page == "view_document":
            view_document_page()
        elif st.session_state.page == "forward":
            forward_page()
        elif st.session_state.page == "history":
            history_page()
        elif st.session_state.page == "admin":
            if st.session_state.user['role'] == 'admin':
                admin_panel()
            else:
                st.error("Access denied")
                st.session_state.page = "dashboard"

if __name__ == "__main__":
    main()