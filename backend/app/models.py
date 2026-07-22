"""
SQLAlchemy ORM models for the Customer Complaint Management System.

Domain notes (pharma QMS context):
- A "Complaint" is raised against a manufactured product — either an
  API (Active Pharmaceutical Ingredient) or FDF (Finished Dosage Form).
- Complaints flow through Intake -> Triage/AI Analysis -> Investigation
  -> CAPA -> Closure, mirroring a real QMS Complaint Handling module.
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Text, DateTime, ForeignKey, Enum, JSON, Boolean, Integer
)
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


class ProductType(str, enum.Enum):
    API = "API"
    FDF = "FDF"


class ComplaintStatus(str, enum.Enum):
    NEW = "NEW"
    INCOMPLETE = "INCOMPLETE"          # AI flagged missing mandatory info
    UNDER_REVIEW = "UNDER_REVIEW"
    INVESTIGATION = "INVESTIGATION"
    CAPA_ASSIGNED = "CAPA_ASSIGNED"
    CLOSED = "CLOSED"


class RiskLevel(str, enum.Enum):
    CRITICAL = "CRITICAL"
    MAJOR = "MAJOR"
    MINOR = "MINOR"
    UNCLASSIFIED = "UNCLASSIFIED"


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    complaint_number = Column(String(30), unique=True, nullable=False)

    # Source complaint content (raw text extracted from email / PDF / manual entry)
    raw_text = Column(Text, nullable=False)
    source_channel = Column(String(20), default="MANUAL")  # MANUAL, EMAIL, PDF, IMAGE

    # Structured fields (filled by AI extraction, editable by QA staff)
    customer_name = Column(String(200), nullable=True)
    customer_contact = Column(String(200), nullable=True)
    product_name = Column(String(200), nullable=True)
    product_type = Column(Enum(ProductType), nullable=True)
    batch_number = Column(String(100), nullable=True)
    date_of_complaint = Column(DateTime, default=datetime.utcnow)
    description = Column(Text, nullable=True)

    status = Column(Enum(ComplaintStatus), default=ComplaintStatus.NEW)
    risk_level = Column(Enum(RiskLevel), default=RiskLevel.UNCLASSIFIED)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    attachments = relationship("Attachment", back_populates="complaint", cascade="all, delete-orphan")
    analysis = relationship("AIAnalysis", back_populates="complaint", uselist=False, cascade="all, delete-orphan")


class Attachment(Base):
    __tablename__ = "attachments"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    complaint_id = Column(String(36), ForeignKey("complaints.id"), nullable=False)
    filename = Column(String(300), nullable=False)
    file_type = Column(String(50))          # pdf, image, email
    extracted_text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="attachments")


class AIAnalysis(Base):
    """
    Stores the full output of the LangGraph agent workflow for a complaint,
    so the frontend can render every AI feature without re-running the graph.
    """
    __tablename__ = "ai_analysis"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    complaint_id = Column(String(36), ForeignKey("complaints.id"), unique=True, nullable=False)

    is_complete = Column(Boolean, default=False)
    missing_fields = Column(JSON, default=list)          # Completeness Checker output

    duplicate_of = Column(String(36), nullable=True)      # complaint_id of likely duplicate
    duplicate_score = Column(Integer, nullable=True)      # 0-100 similarity

    risk_level = Column(Enum(RiskLevel), default=RiskLevel.UNCLASSIFIED)
    risk_rationale = Column(Text, nullable=True)

    root_cause_suggestions = Column(JSON, default=list)   # list[str]
    capa_suggestions = Column(JSON, default=list)         # list[str]
    summary = Column(Text, nullable=True)

    raw_agent_state = Column(JSON, nullable=True)         # full trace for debugging/demo
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="analysis")
