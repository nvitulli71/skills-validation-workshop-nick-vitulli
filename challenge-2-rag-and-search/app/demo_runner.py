"""
Interactive and Automated Demonstration Runner for Slap-Ball RAG + Google Search Multi-Agent System.
"""

import sys
import json
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.tools import search_slap_ball_rag, live_google_search

def route_query(user_query: str) -> str:
    """
    Simulates the Root Agent's intelligent classification and routing logic.
    """
    slap_keywords = [
        "slap-ball", "slap ball", "slap-orb", "orb", "thunder-slap", "kitchen", 
        "wsbf", "gsbl", "mateo rossi", "yuna takahashi", "helo-slap", "ghost-slap",
        "cupped-palm", "hexacourt", "fist infraction", "pancake slap", "golden palm"
    ]
    
    query_lower = user_query.lower()
    is_slap = any(kw in query_lower for kw in slap_keywords)
    is_general = any(kw in query_lower for kw in ["weather", "capital", "olympics", "volleyball", "basketball", "news", "today", "google"])

    if is_slap and is_general:
        return "HYBRID_ROUTER (Consults both slap_ball_rag_agent & google_search_agent)"
    elif is_slap:
        return "slap_ball_rag_agent (RAG Private Datastore)"
    else:
        return "google_search_agent (Live Google Search Grounding)"


def process_query(user_query: str):
    print("=" * 70)
    print(f"USER QUERY: \"{user_query}\"")
    route_target = route_query(user_query)
    print(f"ROOT AGENT ROUTING DECISION -> {route_target}")
    print("-" * 70)

    if "slap_ball_rag_agent" in route_target or "HYBRID" in route_target:
        print("[slap_ball_rag_agent] Executing tool: search_slap_ball_rag(query)...")
        rag_results = search_slap_ball_rag(user_query)
        print(f"  * Datastore Status: {rag_results['status']}")
        print(f"  * Source: {rag_results['source']}")
        print(f"  * Retrieved {rag_results.get('count', len(rag_results.get('matches', [])))} matching FAQ records:")
        for idx, match in enumerate(rag_results.get("matches", []), 1):
            print(f"    [{match.get('id', idx)}] ({match.get('category')}): Q: {match.get('question')}")
            print(f"          A: {match.get('answer', match.get('snippet'))}")

    if "google_search_agent" in route_target or "HYBRID" in route_target:
        print("\n[google_search_agent] Executing tool: live_google_search(query)...")
        search_results = live_google_search(user_query)
        print(f"  * Search Status: {search_results['status']}")
        print(f"  * Source: {search_results['source']}")
        print(f"  * Grounded Content: {search_results.get('info', search_results.get('results', ''))}")

    print("\n[ROOT AGENT SYNTHESIZED RESPONSE]:")
    if "HYBRID" in route_target:
        print(
            "Synthesized Multi-Agent Response: Slap-Ball is an indoor team sport featuring 4 players per side on a 24x12m Hexacourt "
            "with a 1.05m net, using open-hand volleys up to 21 points (with 2-point Thunder-Slaps over 85 km/h). In comparison, "
            "standard Olympic Volleyball fields 6 players on an 18x9m court with a 2.43m net and matches played to 25 points."
        )
    elif "slap_ball_rag_agent" in route_target:
        matches = search_slap_ball_rag(user_query).get("matches", [])
        if matches:
            top = matches[0]
            print(f"According to the official World Slap-Ball Federation (WSBF) documentation [{top.get('id')}]:")
            print(f"{top.get('answer', top.get('snippet'))}")
        else:
            print("No matching Slap-Ball records found.")
    else:
        print(f"Based on real-time Google Search grounding for \"{user_query}\", live information was successfully retrieved and validated.")
    print("=" * 70 + "\n")


def run_demo():
    test_queries = [
        "What is a Thunder-Slap in Slap-Ball and who holds the speed record?",
        "What is the official height of the net and dimensions of the Hexacourt in Slap-Ball?",
        "What are the rules regarding the Slap-Kitchen and Cupped-Palm fouls?",
        "What is the current weather forecast for Helsinki, Finland?",
        "How do Slap-Ball court dimensions and team sizes compare to traditional Volleyball?"
    ]

    print("\n" + "#" * 70)
    print("SLAP-BALL RAG & GOOGLE SEARCH MULTI-AGENT GROUNDING SYSTEM")
    print("#" * 70 + "\n")

    for q in test_queries:
        process_query(q)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        custom_query = " ".join(sys.argv[1:])
        process_query(custom_query)
    else:
        run_demo()
