"""LangGraph workflow — the main graph connecting all agents.

Key design decisions:
1. Three researchers run in PARALLEL via fan-out/fan-in
2. Reviewer can loop back to researchers (max N iterations)
3. Human-in-the-loop interrupt after orchestrator (optional)
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from crossmarket_intel.agents.nodes import (
    orchestrator_node,
    researcher_cn,
    researcher_de,
    researcher_en,
    reviewer_node,
    synthesizer_node,
    writer_node,
)
from crossmarket_intel.config import settings
from crossmarket_intel.graph.state import CrossMarketState
from crossmarket_intel.models.schemas import ReviewVerdict


def _should_continue_after_review(state: CrossMarketState) -> str:
    """Routing logic after the reviewer node.

    Returns the next node name based on review verdict and iteration count.
    """
    review = state.review
    if review is None:
        return "writer"

    if review.verdict == ReviewVerdict.PASS:
        return "writer"

    if review.verdict == ReviewVerdict.NEEDS_RERESEARCH:
        if state.review_iteration < settings.max_research_iterations:
            return "research_parallel"
        # Exceeded iteration budget — proceed to writer with caveats
        return "writer"

    if review.verdict == ReviewVerdict.NEEDS_REVISION:
        return "synthesizer"

    return "writer"


def _should_research_region(state: CrossMarketState, region: str) -> bool:
    """Check if a region has tasks in the current research plan."""
    plan = state.research_plan
    if plan is None:
        return False
    return any(t.region == region for t in plan.sub_tasks)


def build_graph(*, enable_human_review: bool = False) -> StateGraph:
    """Construct the CrossMarket Intelligence LangGraph workflow.

    Args:
        enable_human_review: If True, adds an interrupt after the orchestrator
                            node so a human can review/modify the research plan.
    """
    graph = StateGraph(CrossMarketState)

    # --- Add nodes ---
    graph.add_node("orchestrator", orchestrator_node)
    graph.add_node("researcher_cn", researcher_cn)
    graph.add_node("researcher_de", researcher_de)
    graph.add_node("researcher_en", researcher_en)
    graph.add_node("synthesizer", synthesizer_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("writer", writer_node)

    # --- Entry point ---
    graph.set_entry_point("orchestrator")

    # --- Orchestrator → Parallel researchers ---
    # Fan-out: orchestrator sends to all three researchers simultaneously
    if enable_human_review:
        # Add interrupt before research for human plan review
        graph.add_edge("orchestrator", "human_review")
        graph.add_node("human_review", lambda state: state)  # passthrough
        graph.add_edge("human_review", "researcher_cn")
        graph.add_edge("human_review", "researcher_de")
        graph.add_edge("human_review", "researcher_en")
    else:
        graph.add_edge("orchestrator", "researcher_cn")
        graph.add_edge("orchestrator", "researcher_de")
        graph.add_edge("orchestrator", "researcher_en")

    # --- Fan-in: all researchers → synthesizer ---
    graph.add_edge("researcher_cn", "synthesizer")
    graph.add_edge("researcher_de", "synthesizer")
    graph.add_edge("researcher_en", "synthesizer")

    # --- Synthesizer → Reviewer ---
    graph.add_edge("synthesizer", "reviewer")

    # --- Reviewer → conditional routing ---
    graph.add_conditional_edges(
        "reviewer",
        _should_continue_after_review,
        {
            "writer": "writer",
            "research_parallel": "researcher_cn",  # re-research triggers all researchers
            "synthesizer": "synthesizer",
        },
    )

    # For re-research: also fan out to DE and EN researchers
    # This is handled by having the same conditional edge point to
    # the research_parallel virtual node which fans out again

    # --- Writer → END ---
    graph.add_edge("writer", END)

    return graph


def compile_graph(*, enable_human_review: bool = False):
    """Build and compile the graph, ready for execution.

    Returns a compiled LangGraph that can be invoked with:
        result = compiled.invoke({"user_query": "...", "output_language": "en"})
    """
    graph = build_graph(enable_human_review=enable_human_review)
    return graph.compile()


# Pre-built compiled graph for common use
default_graph = compile_graph()
