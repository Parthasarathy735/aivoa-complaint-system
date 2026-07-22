"""
LangGraph node implementations for the Complaint Management AI workflow.

Each node is a pure function: (ComplaintState) -> partial ComplaintState update.
Nodes call Groq (gemma2-9b-it, with llama-3.3-70b-versatile fallback for the
more reasoning-heavy steps) and are defensive about parsing LLM output, since
small models occasionally wrap JSON in prose or markdown fences.
"""
import json
import re
from difflib import SequenceMatcher

from app.agents.state import ComplaintState
from app.agents.llm import invoke_with_fallback

REQUIRED_FIELDS = [
    "customer_name", "customer_contact", "product_name",
    "product_type", "batch_number", "description",
]


def _extract_json(text: str) -> dict:
    """Best-effort JSON extraction from an LLM response."""
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


# ---------------------------------------------------------------------------
# Node 1: Extract structured complaint data from raw free text
# ---------------------------------------------------------------------------
def extract_complaint_data(state: ComplaintState) -> ComplaintState:
    prompt = f"""You are a pharmaceutical Quality Assurance assistant. Extract the
following fields from a customer complaint (about an API - Active Pharmaceutical
Ingredient - or an FDF - Finished Dosage Form). Respond ONLY with valid JSON, no
prose, using exactly these keys: customer_name, customer_contact, product_name,
product_type (must be "API" or "FDF" or null if unclear), batch_number,
description (a 1-3 sentence neutral restatement of the issue).
If a field is not mentioned, use null.

Complaint text:
\"\"\"{state['raw_text']}\"\"\"
"""
    raw = invoke_with_fallback(prompt)
    data = _extract_json(raw)

    return {
        "customer_name": data.get("customer_name"),
        "customer_contact": data.get("customer_contact"),
        "product_name": data.get("product_name"),
        "product_type": data.get("product_type"),
        "batch_number": data.get("batch_number"),
        "description": data.get("description") or state["raw_text"][:300],
    }


# ---------------------------------------------------------------------------
# Node 2: Completeness Checker (bonus feature)
# ---------------------------------------------------------------------------
def completeness_check(state: ComplaintState) -> ComplaintState:
    missing = [f for f in REQUIRED_FIELDS if not state.get(f)]
    return {
        "is_complete": len(missing) == 0,
        "missing_fields": missing,
    }


# ---------------------------------------------------------------------------
# Node 3: Duplicate Complaint Detection (bonus feature)
# ---------------------------------------------------------------------------
def duplicate_detection(state: ComplaintState) -> ComplaintState:
    """
    Lightweight similarity check against existing complaints on the same
    product/batch, using text similarity on description. Good enough for a
    demo without needing a vector DB; swap in embeddings for production.
    """
    candidates = state.get("existing_complaints") or []
    best_score = 0
    best_id = None
    desc = (state.get("description") or "").lower()
    batch = (state.get("batch_number") or "").lower()

    for c in candidates:
        c_desc = (c.get("description") or "").lower()
        c_batch = (c.get("batch_number") or "").lower()
        score = SequenceMatcher(None, desc, c_desc).ratio()
        if batch and c_batch and batch == c_batch:
            score += 0.15  # boost same-batch matches
        score = min(score, 1.0)
        pct = int(score * 100)
        if pct > best_score:
            best_score = pct
            best_id = c.get("id")

    if best_score >= 60:
        return {"duplicate_of": best_id, "duplicate_score": best_score}
    return {"duplicate_of": None, "duplicate_score": best_score}


# ---------------------------------------------------------------------------
# Node 4: AI Risk Classification (bonus feature)
# ---------------------------------------------------------------------------
def risk_classification(state: ComplaintState) -> ComplaintState:
    prompt = f"""You are a pharmaceutical QA risk assessor. Classify the risk level
of this customer complaint as one of: CRITICAL, MAJOR, MINOR.

Guidance:
- CRITICAL: potential patient safety impact, contamination, mislabeling, wrong
  product/strength, sterility failure.
- MAJOR: quality defect affecting product performance but no immediate safety
  signal (e.g. dissolution failure, packaging defect, potency deviation).
- MINOR: cosmetic or administrative issues (e.g. carton damage, label smudge,
  delivery/documentation issues) with no product quality impact.

Respond ONLY with valid JSON: {{"risk_level": "...", "risk_rationale": "one sentence"}}

Product: {state.get('product_name')} ({state.get('product_type')})
Batch: {state.get('batch_number')}
Complaint description: {state.get('description')}
"""
    raw = invoke_with_fallback(prompt)
    data = _extract_json(raw)
    level = (data.get("risk_level") or "MAJOR").upper()
    if level not in ("CRITICAL", "MAJOR", "MINOR"):
        level = "MAJOR"
    return {
        "risk_level": level,
        "risk_rationale": data.get("risk_rationale", ""),
    }


# ---------------------------------------------------------------------------
# Node 5: Root Cause Recommendation (bonus feature)
# ---------------------------------------------------------------------------
def root_cause_recommendation(state: ComplaintState) -> ComplaintState:
    prompt = f"""You are a pharmaceutical QA investigator. Given the complaint
below, list 2-4 plausible probable root cause categories a QA team should
investigate first (e.g. raw material variability, equipment malfunction,
process deviation, storage/transport condition, packaging line issue,
operator error, supplier quality issue). Respond ONLY with valid JSON:
{{"root_causes": ["...", "..."]}}

Product: {state.get('product_name')} ({state.get('product_type')})
Risk level: {state.get('risk_level')}
Complaint description: {state.get('description')}
"""
    raw = invoke_with_fallback(prompt, use_fallback=True)  # reasoning-heavy -> larger model
    data = _extract_json(raw)
    return {"root_cause_suggestions": data.get("root_causes", [])}


# ---------------------------------------------------------------------------
# Node 6: CAPA Recommendation (bonus feature)
# ---------------------------------------------------------------------------
def capa_recommendation(state: ComplaintState) -> ComplaintState:
    prompt = f"""You are a pharmaceutical QA specialist drafting a CAPA
(Corrective and Preventive Action) recommendation. Based on the complaint and
probable root causes below, suggest 2-4 concrete CAPA actions (mix of
corrective and preventive). Respond ONLY with valid JSON:
{{"capa_actions": ["...", "..."]}}

Complaint description: {state.get('description')}
Probable root causes: {state.get('root_cause_suggestions')}
Risk level: {state.get('risk_level')}
"""
    raw = invoke_with_fallback(prompt, use_fallback=True)
    data = _extract_json(raw)
    return {"capa_suggestions": data.get("capa_actions", [])}


# ---------------------------------------------------------------------------
# Node 7: Complaint Summary (bonus feature)
# ---------------------------------------------------------------------------
def summary_generation(state: ComplaintState) -> ComplaintState:
    prompt = f"""Write a concise, professional 3-4 sentence QA summary of this
complaint suitable for a Quality Review Board, covering: what happened, product
and batch, current risk classification, and next recommended step. Plain text,
no JSON, no markdown.

Product: {state.get('product_name')} ({state.get('product_type')})
Batch: {state.get('batch_number')}
Description: {state.get('description')}
Risk level: {state.get('risk_level')} - {state.get('risk_rationale')}
Probable root causes: {state.get('root_cause_suggestions')}
"""
    summary = invoke_with_fallback(prompt).strip()
    return {"summary": summary}
