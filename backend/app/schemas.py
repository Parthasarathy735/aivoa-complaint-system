"""Pydantic schemas for request/response validation."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class ComplaintCreate(BaseModel):
    raw_text: str
    source_channel: str = "MANUAL"
    customer_name: Optional[str] = None
    customer_contact: Optional[str] = None
    product_name: Optional[str] = None
    product_type: Optional[str] = None
    batch_number: Optional[str] = None
    description: Optional[str] = None


class ComplaintUpdate(BaseModel):
    customer_name: Optional[str] = None
    customer_contact: Optional[str] = None
    product_name: Optional[str] = None
    product_type: Optional[str] = None
    batch_number: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class AIAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    is_complete: bool
    missing_fields: List[str] = []
    duplicate_of: Optional[str] = None
    duplicate_score: Optional[int] = None
    risk_level: str
    risk_rationale: Optional[str] = None
    root_cause_suggestions: List[str] = []
    capa_suggestions: List[str] = []
    summary: Optional[str] = None


class ComplaintOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    complaint_number: str
    raw_text: str
    source_channel: str
    customer_name: Optional[str] = None
    customer_contact: Optional[str] = None
    product_name: Optional[str] = None
    product_type: Optional[str] = None
    batch_number: Optional[str] = None
    date_of_complaint: datetime
    description: Optional[str] = None
    status: str
    risk_level: str
    created_at: datetime
    updated_at: datetime
    analysis: Optional[AIAnalysisOut] = None


class ComplaintListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    complaint_number: str
    product_name: Optional[str] = None
    batch_number: Optional[str] = None
    status: str
    risk_level: str
    date_of_complaint: datetime
