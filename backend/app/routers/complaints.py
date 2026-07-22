"""
REST endpoints for complaint intake, retrieval, editing, and running the
LangGraph AI analysis workflow.
"""
import io
import itertools
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func
from pypdf import PdfReader

from app.database import get_db
from app import models, schemas
from app.agents.graph import complaint_agent

router = APIRouter(prefix="/api/complaints", tags=["complaints"])

_counter = itertools.count(1)


def _next_complaint_number(db: Session) -> str:
    count = db.query(func.count(models.Complaint.id)).scalar() or 0
    return f"CMP-{datetime.utcnow().year}-{count + 1:04d}"


@router.post("", response_model=schemas.ComplaintOut)
def create_complaint(payload: schemas.ComplaintCreate, db: Session = Depends(get_db)):
    complaint = models.Complaint(
        complaint_number=_next_complaint_number(db),
        raw_text=payload.raw_text,
        source_channel=payload.source_channel,
        customer_name=payload.customer_name,
        customer_contact=payload.customer_contact,
        product_name=payload.product_name,
        product_type=payload.product_type,
        batch_number=payload.batch_number,
        description=payload.description,
        status=models.ComplaintStatus.NEW,
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.post("/upload", response_model=schemas.ComplaintOut)
async def create_complaint_from_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Accepts a PDF, image, or plain-text file representing a complaint (email
    printout, scanned form, etc). Text extraction here is intentionally
    lightweight (pypdf for PDFs, raw decode for text) — the assessment does
    not require production-grade OCR.
    """
    content = await file.read()
    extracted_text = ""

    if file.filename.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        extracted_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        source_channel = "PDF"
    elif file.content_type and file.content_type.startswith("image/"):
        # Placeholder: a real pipeline would OCR this (e.g. Tesseract).
        extracted_text = "[Image attachment — OCR not implemented in this demo. " \
                          "Please review the attached image manually.]"
        source_channel = "IMAGE"
    else:
        extracted_text = content.decode("utf-8", errors="ignore")
        source_channel = "EMAIL"

    complaint = models.Complaint(
        complaint_number=_next_complaint_number(db),
        raw_text=extracted_text,
        source_channel=source_channel,
        status=models.ComplaintStatus.NEW,
    )
    db.add(complaint)
    db.flush()

    attachment = models.Attachment(
        complaint_id=complaint.id,
        filename=file.filename,
        file_type=source_channel,
        extracted_text=extracted_text,
    )
    db.add(attachment)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("", response_model=List[schemas.ComplaintListOut])
def list_complaints(
    status_filter: Optional[str] = None,
    risk_filter: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.Complaint)
    if status_filter:
        query = query.filter(models.Complaint.status == status_filter)
    if risk_filter:
        query = query.filter(models.Complaint.risk_level == risk_filter)
    return query.order_by(models.Complaint.created_at.desc()).all()


@router.get("/{complaint_id}", response_model=schemas.ComplaintOut)
def get_complaint(complaint_id: str, db: Session = Depends(get_db)):
    complaint = db.get(models.Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    return complaint


@router.patch("/{complaint_id}", response_model=schemas.ComplaintOut)
def update_complaint(complaint_id: str, payload: schemas.ComplaintUpdate, db: Session = Depends(get_db)):
    complaint = db.get(models.Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(complaint, field, value)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.post("/{complaint_id}/analyze", response_model=schemas.AIAnalysisOut)
def analyze_complaint(complaint_id: str, db: Session = Depends(get_db)):
    """
    Runs the full LangGraph agent workflow (extraction, completeness check,
    duplicate detection, risk classification, root cause + CAPA
    recommendation, summary) and persists the result.
    """
    complaint = db.get(models.Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    existing = (
        db.query(models.Complaint)
        .filter(models.Complaint.id != complaint_id)
        .all()
    )
    existing_payload = [
        {"id": c.id, "description": c.description or c.raw_text[:300], "batch_number": c.batch_number}
        for c in existing
    ]

    initial_state = {
        "complaint_id": complaint.id,
        "raw_text": complaint.raw_text,
        "existing_complaints": existing_payload,
        # seed with any values already captured manually so the LLM doesn't
        # need to re-derive fields a human already entered
        "customer_name": complaint.customer_name,
        "customer_contact": complaint.customer_contact,
        "product_name": complaint.product_name,
        "product_type": complaint.product_type.value if complaint.product_type else None,
        "batch_number": complaint.batch_number,
        "description": complaint.description,
    }

    result = complaint_agent.invoke(initial_state)

    # Persist structured fields back onto the complaint if they were empty
    complaint.customer_name = complaint.customer_name or result.get("customer_name")
    complaint.customer_contact = complaint.customer_contact or result.get("customer_contact")
    complaint.product_name = complaint.product_name or result.get("product_name")
    if not complaint.product_type and result.get("product_type") in ("API", "FDF"):
        complaint.product_type = result.get("product_type")
    complaint.batch_number = complaint.batch_number or result.get("batch_number")
    complaint.description = complaint.description or result.get("description")
    complaint.risk_level = result.get("risk_level", "UNCLASSIFIED")
    complaint.status = (
        models.ComplaintStatus.INCOMPLETE if not result.get("is_complete")
        else models.ComplaintStatus.UNDER_REVIEW
    )

    analysis = complaint.analysis or models.AIAnalysis(complaint_id=complaint.id)
    analysis.is_complete = result.get("is_complete", False)
    analysis.missing_fields = result.get("missing_fields", [])
    analysis.duplicate_of = result.get("duplicate_of")
    analysis.duplicate_score = result.get("duplicate_score")
    analysis.risk_level = result.get("risk_level", "UNCLASSIFIED")
    analysis.risk_rationale = result.get("risk_rationale")
    analysis.root_cause_suggestions = result.get("root_cause_suggestions", [])
    analysis.capa_suggestions = result.get("capa_suggestions", [])
    analysis.summary = result.get("summary")
    analysis.raw_agent_state = {k: v for k, v in result.items() if k != "existing_complaints"}

    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


@router.delete("/{complaint_id}")
def delete_complaint(complaint_id: str, db: Session = Depends(get_db)):
    complaint = db.get(models.Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    db.delete(complaint)
    db.commit()
    return {"deleted": True}
