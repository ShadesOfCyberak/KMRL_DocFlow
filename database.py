from sqlmodel import SQLModel, Field, create_engine, Session, select, JSON, Column
from typing import Optional, List
from datetime import datetime
import json
import os
from sqlalchemy import text
from sqlalchemy.sql.sqltypes import Integer, String, Text, Boolean, DateTime

# PostgreSQL database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://postgres:ajaykumar@localhost:5432/kmrl_docs"
)

# Create engine with PostgreSQL-specific settings
engine = create_engine(
    DATABASE_URL, 
    echo=False,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=300
)

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str = Field(unique=True, index=True)
    password_hash: str
    department: str
    role: str  # "admin" or "department"
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Document(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    description: str
    uploader_department: str
    receiving_departments: str = Field(sa_column=Column(JSON))  # Stored as JSON
    file_path: str
    file_type: str
    file_hash: Optional[str] = None  # Added hash field to check for duplicates
    domain: Optional[str] = "General"  # Document domain/category
    document_type: Optional[str] = None  # Type of document (memo, report, letter, etc.)
    classification: Optional[str] = None  # ML classified document type
    urgency_level: Optional[str] = "medium"  # high, medium, low
    routing_complete: Optional[bool] = False  # Whether routing is complete
    created_at: datetime = Field(default_factory=datetime.utcnow)
    summary_en: Optional[str] = None
    summary_ml: Optional[str] = None

class ForwardHistory(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id")
    from_department: str
    to_department: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Add DocumentAnnotation model
class DocumentAnnotation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="document.id")
    department: str  # Department that added the annotation
    text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Add RoutingRule model
class RoutingRule(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    department: str  # Department that created the rule
    keyword: str  # Keyword to match in document
    target_department: str  # Department to route to
    description: Optional[str] = None
    active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

def init_db():
    SQLModel.metadata.create_all(engine)
    _migrate_schema()

def _postgres_type_for(col) -> str:
    """Best-effort mapping of SQLAlchemy types to PostgreSQL column type strings.
    Falls back to TEXT for unknown types.
    """
    t = getattr(col.type, "__class__", type(col.type))
    # Use isinstance checks against common SQLAlchemy types
    try:
        if isinstance(col.type, Integer):
            return "INTEGER"
        if isinstance(col.type, Boolean):
            return "BOOLEAN"
        if isinstance(col.type, String):
            # Use VARCHAR with length if specified, otherwise TEXT
            if hasattr(col.type, 'length') and col.type.length:
                return f"VARCHAR({col.type.length})"
            return "TEXT"
        if isinstance(col.type, Text):
            return "TEXT"
        if isinstance(col.type, DateTime):
            return "TIMESTAMP"
    except Exception:
        pass
    # JSON/other custom -> JSONB (PostgreSQL native JSON type)
    if hasattr(col.type, '__class__') and 'JSON' in str(col.type.__class__):
        return "JSONB"
    return "TEXT"

def _migrate_schema():
    """Lightweight auto-migration: ensure any missing model columns exist in the PostgreSQL DB.
    - Reads current table schemas via information_schema
    - Compares to SQLModel metadata
    - Adds missing columns with a best-effort PostgreSQL type
    Notes:
      • Does not change existing column types or constraints
      • Adds columns as NULL-able for safety
      • Safe to run on each startup
    """
    try:
        with engine.begin() as conn:
            for table_name, table in SQLModel.metadata.tables.items():
                try:
                    # Fetch existing columns for this table using PostgreSQL information_schema
                    query = text("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = :table_name 
                        AND table_schema = current_schema()
                    """)
                    result = conn.execute(query, {"table_name": table_name}).fetchall()
                    existing_cols = {row[0] for row in result}  # row[0] is column name

                    # Iterate model columns and add any that are missing
                    for col in table.columns:
                        if col.name not in existing_cols:
                            col_type = _postgres_type_for(col)
                            alter_sql = f'ALTER TABLE "{table_name}" ADD COLUMN "{col.name}" {col_type}'
                            try:
                                conn.execute(text(alter_sql))
                                # No NOT NULL or DEFAULT to avoid migration failures
                                print(f"[DB MIGRATE] Added missing column '{col.name}' ({col_type}) to '{table_name}'")
                            except Exception as e:
                                print(f"[DB MIGRATE] Failed to add column '{col.name}' to '{table_name}': {e}")
                except Exception as e:
                    print(f"[DB MIGRATE] Skipping table '{table_name}' due to error: {e}")
    except Exception as e:
        print(f"[DB MIGRATE] Migration pass failed: {e}")

def get_session():
    with Session(engine) as session:
        yield session