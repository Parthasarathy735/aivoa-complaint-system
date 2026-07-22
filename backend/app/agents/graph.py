"""
LangGraph StateGraph wiring the complaint-analysis workflow together.

Flow:
  START
    -> extract_complaint_data
    -> completeness_check
        -> [if incomplete] END  (complaint is flagged INCOMPLETE, routed back
           to a human QA reviewer to fill missing mandatory fields; we still
           run duplicate/risk so the reviewer has context)
    -> duplicate_detection
    -> risk_classification
    -> root_cause_recommendation
    -> capa_recommendation
    -> summary_generation
    -> END
"""
from langgraph.graph import StateGraph, END

from app.agents.state import ComplaintState
from app.agents.nodes import (
    extract_complaint_data,
    completeness_check,
    duplicate_detection,
    risk_classification,
    root_cause_recommendation,
    capa_recommendation,
    summary_generation,
)


def build_graph():
    graph = StateGraph(ComplaintState)

    graph.add_node("extract_complaint_data", extract_complaint_data)
    graph.add_node("completeness_check", completeness_check)
    graph.add_node("duplicate_detection", duplicate_detection)
    graph.add_node("risk_classification", risk_classification)
    graph.add_node("root_cause_recommendation", root_cause_recommendation)
    graph.add_node("capa_recommendation", capa_recommendation)
    graph.add_node("summary_generation", summary_generation)

    graph.set_entry_point("extract_complaint_data")
    graph.add_edge("extract_complaint_data", "completeness_check")

    # Even if incomplete, we still enrich with duplicate/risk info so a human
    # reviewer has full context while they fill in the gaps.
    graph.add_edge("completeness_check", "duplicate_detection")
    graph.add_edge("duplicate_detection", "risk_classification")
    graph.add_edge("risk_classification", "root_cause_recommendation")
    graph.add_edge("root_cause_recommendation", "capa_recommendation")
    graph.add_edge("capa_recommendation", "summary_generation")
    graph.add_edge("summary_generation", END)

    return graph.compile()


# Compiled once at import time; reused across requests.
complaint_agent = build_graph()
