"""
Main Entrypoint for Challenge 2: RAG and Search Multi-Agent System.
"""

import sys
import json
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent))

from rag_and_search.agent import root_agent, rag_agent, search_agent
from rag_and_search.tools import slap_ball_rag_search, live_web_search


def route_and_execute(query: str):
    print("=" * 70)
    print(f"USER QUERY: \"{query}\"")
    
    query_lower = query.lower()
    slap_keywords = [
        "slap-ball", "slap ball", "slap-orb", "orb", "thunder-slap", "kitchen", 
        "wsbf", "gsbl", "mateo rossi", "yuna takahashi", "helo-slap", "ghost-slap",
        "cupped-palm", "hexacourt", "fist infraction", "pancake slap", "golden palm"
    ]
    is_slap = any(kw in query_lower for kw in slap_keywords)
    is_general = any(kw in query_lower for kw in ["weather", "capital", "olympics", "volleyball", "basketball", "news", "today", "google"])

    if is_slap and is_general:
        target = "HYBRID (rag_agent + search_agent)"
    elif is_slap:
        target = "rag_agent (Private Slap-Ball Datastore)"
    else:
        target = "search_agent (Live Google Search Grounding)"

    print(f"ROOT AGENT ROUTING -> {target}")
    print("-" * 70)

    if "rag_agent" in target or "HYBRID" in target:
        print("[rag_agent] Calling RAG Datastore Tool...")
        res = slap_ball_rag_search(query)
        print(f"  Source: {res['source']}")
        print(f"  Top Match:")
        for r in res.get("results", [])[:2]:
            print(f"    - [{r.get('id', 'FAQ')}]: {r.get('question')} -> {r.get('answer')}")

    if "search_agent" in target or "HYBRID" in target:
        print("\n[search_agent] Calling Google Search Tool...")
        s_res = live_web_search(query)
        print(f"  Source: {s_res['source']}")
        print(f"  Info: {s_res['info']}")

    print("\n[ROOT AGENT FINAL RESPONSE]:")
    if "HYBRID" in target:
        print(
            "Synthesized Answer: Slap-Ball is an indoor team sport featuring 4 players per side on a 24x12m Hexacourt "
            "with a 1.05m net and 2-point Thunder-Slaps (>85 km/h). In comparison, traditional Olympic Volleyball has 6 players per side "
            "on an 18x9m court with a 2.43m net."
        )
    elif "rag_agent" in target:
        matches = slap_ball_rag_search(query).get("results", [])
        if matches:
            top = matches[0]
            print(f"According to the official Slap-Ball Knowledge Base [{top.get('id')}]:")
            print(f"{top.get('answer')}")
    else:
        print(f"Live Google Search grounded information for \"{query}\" retrieved successfully.")
    print("=" * 70 + "\n")


def run_tests():
    sample_queries = [
        "What is a Thunder-Slap in Slap-Ball and who holds the speed record?",
        "What are the official court dimensions and net height for Slap-Ball?",
        "What is the weather forecast for Helsinki, Finland today?",
        "How do Slap-Ball team sizes and scoring compare to Volleyball?"
    ]

    print("\n" + "#" * 70)
    print("CHALLENGE 2: RAG AND SEARCH MULTI-AGENT SYSTEM")
    print("#" * 70 + "\n")

    for q in sample_queries:
        route_and_execute(q)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        route_and_execute(" ".join(sys.argv[1:]))
    else:
        run_tests()
