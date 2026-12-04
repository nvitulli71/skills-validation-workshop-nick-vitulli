"""Unit and integration tests for Challenge 2 Slap-Ball RAG and Search agents."""

import pytest
from rag_and_search.tools import (
    slap_ball_rag_search,
    live_web_search,
    _bm25_search,
    SLAP_BALL_FAQS,
)
from rag_and_search.agent import root_agent, rag_agent, search_agent


def test_slap_ball_knowledge_base_loaded():
    """Verify that all 50 official Slap-Ball FAQs are loaded."""
    assert len(SLAP_BALL_FAQS) == 50
    assert any("Thunder-Slap" in faq["question"] or "Thunder-Slap" in faq["answer"] for faq in SLAP_BALL_FAQS)
    assert any("Hexacourt" in faq["answer"] for faq in SLAP_BALL_FAQS)


def test_bm25_search_retrieves_correct_rules():
    """Verify BM25 retrieval accuracy for Slap-Ball specific queries."""
    res = slap_ball_rag_search("What are the court dimensions and net height for Slap-Ball?")
    assert res["status"] == "success"
    assert len(res["results"]) > 0
    top_answers = " ".join(r["answer"] for r in res["results"])
    assert "24 meters" in top_answers or "Hexacourt" in top_answers or "1.05 meters" in top_answers


def test_bm25_search_speed_record():
    """Verify BM25 retrieves Mateo Rossi for highest recorded slap speed."""
    res = slap_ball_rag_search("Who holds the speed record for highest recorded slap speed?")
    assert res["status"] == "success"
    top_answers = " ".join(r["answer"] for r in res["results"])
    assert "Mateo" in top_answers or "98.4" in top_answers


def test_live_web_search_tool():
    """Verify live web search helper returns structured response."""
    res = live_web_search("Weather in Tokyo today")
    assert res["status"] == "success"
    assert "Tokyo" in res["query"]


def test_agent_definitions():
    """Verify ADK agents are properly instantiated."""
    assert root_agent is not None
    assert rag_agent is not None
    assert search_agent is not None
    assert root_agent.name == "root_agent"
    assert rag_agent.name in ("slap_ball_rag_agent", "rag_agent")
    assert search_agent.name in ("google_search_agent", "search_agent")
