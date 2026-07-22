"""
Shared state object passed between LangGraph nodes.
"""
from typing import TypedDict, List, Optional, Dict, Any


class ComplaintState(TypedDict, total=False):
    # ---- input ----
    complaint_id: str
    raw_text: str
    existing_complaints: List[Dict[str, Any]]   # lightweight records for dup-check

    # ---- extract_complaint_data ----
    customer_name: Optional[str]
    customer_contact: Optional[str]
    product_name: Optional[str]
    product_type: Optional[str]      # API | FDF
    batch_number: Optional[str]
    description: Optional[str]

    # ---- completeness_check ----
    is_complete: bool
    missing_fields: List[str]

    # ---- duplicate_detection ----
    duplicate_of: Optional[str]
    duplicate_score: Optional[int]

    # ---- risk_classification ----
    risk_level: str
    risk_rationale: str

    # ---- root_cause_recommendation ----
    root_cause_suggestions: List[str]

    # ---- capa_recommendation ----
    capa_suggestions: List[str]

    # ---- summary ----
    summary: str

    # bookkeeping
    errors: List[str]
