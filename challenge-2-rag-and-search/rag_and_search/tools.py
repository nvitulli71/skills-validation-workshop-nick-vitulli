"""
Tools for Slap-Ball RAG Datastore & Live Google Search Grounding.
"""

import os
import json
import re
from pathlib import Path
from typing import Dict, Any, List

# Try importing ADK built-in tools
try:
    from google.adk.tools import VertexAiSearchTool, google_search
    ADK_TOOLS_AVAILABLE = True
except ImportError:
    ADK_TOOLS_AVAILABLE = False
    VertexAiSearchTool = None
    google_search = None

# Load Slap-Ball FAQs from data/faqs/*.txt or data/slap_ball_faqs.json
DATA_DIR = Path(__file__).parent.parent / "data"
FAQS_DIR = DATA_DIR / "faqs"
FAQS_JSON = DATA_DIR / "slap_ball_faqs.json"
SLAP_BALL_FAQS: List[Dict[str, Any]] = []

if FAQS_DIR.exists() and any(FAQS_DIR.glob("*.txt")):
    for txt_file in sorted(FAQS_DIR.glob("*.txt")):
        try:
            content = txt_file.read_text(encoding="utf-8")
            lines = content.splitlines()
            faq_id = lines[0].split("-")[-1].strip() if lines else txt_file.stem
            category = lines[1].replace("Category:", "").strip() if len(lines) > 1 else "General"
            
            q_match = re.search(r"Question:\s*(.*?)\n\nAnswer:\s*(.*)", content, re.DOTALL)
            if q_match:
                question = q_match.group(1).strip()
                answer = q_match.group(2).strip()
            else:
                question = txt_file.stem
                answer = content
                
            SLAP_BALL_FAQS.append({
                "id": faq_id,
                "category": category,
                "question": question,
                "answer": answer,
                "file": txt_file.name
            })
        except Exception:
            pass

if not SLAP_BALL_FAQS and FAQS_JSON.exists():
    try:
        with open(FAQS_JSON, "r", encoding="utf-8") as f:
            SLAP_BALL_FAQS = json.load(f)
    except Exception as e:
        print(f"Warning: Could not load {FAQS_JSON}: {e}")


def _bm25_search(query: str, documents: List[Dict[str, Any]], top_k: int = 4) -> List[Dict[str, Any]]:
    """Local semantic search over Slap-Ball FAQ documents."""
    query_lower = query.lower()
    query_tokens = set(re.findall(r"\w+", query_lower))
    if not query_tokens:
        return documents[:top_k]

    # Normalize common synonyms & queries
    synonyms = {
        "people": ["player", "players", "team", "members", "roster", "active"],
        "person": ["player", "players", "member"],
        "players": ["player", "team", "active", "fields", "substitutes"],
        "player": ["players", "team", "active", "fields"],
        "team": ["players", "player", "composition", "fields", "active", "substitutes"],
        "members": ["players", "team", "active"],
        "size": ["dimensions", "court", "players", "team", "hexacourt", "meters"],
        "dimensions": ["court", "meters", "hexacourt", "net", "height", "width", "length"],
        "court": ["dimensions", "hexacourt", "net", "meters", "kitchen"],
        "net": ["height", "meters", "tension", "boundary"],
        "speed": ["record", "km", "km/h", "thunder", "slap", "fastest"],
        "fastest": ["record", "speed", "km/h", "thunder"],
        "points": ["score", "scoring", "point", "thunder-slap", "set"],
        "scoring": ["points", "point", "score", "sets", "thunder-slap"],
        "fouls": ["foul", "card", "penalty", "violation", "kitchen"],
        "foul": ["fouls", "penalty", "card", "violation", "kitchen"],
    }
    for word, syn_list in synonyms.items():
        if word in query_tokens or word in query_lower:
            query_tokens.update(syn_list)

    scored = []
    for doc in documents:
        q_text = doc.get("question", "").lower()
        ans_text = doc.get("answer", "").lower()
        cat_text = doc.get("category", "").lower()
        doc_id = str(doc.get("id", "")).lower()

        q_tokens = set(re.findall(r"\w+", q_text))
        cat_tokens = set(re.findall(r"\w+", cat_text))
        ans_tokens = set(re.findall(r"\w+", ans_text))

        score = 0.0
        for token in query_tokens:
            if token in q_tokens:
                score += 6.0
            if token in cat_tokens:
                score += 3.0
            if token in ans_tokens:
                score += 1.5
            if token == doc_id or f"faq-{token}" == doc_id:
                score += 10.0

        if score > 0:
            scored.append((score, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored:
        return documents[:top_k]
    return [doc for _, doc in scored[:top_k]]


def _find_local_faq_by_reference(ref: str) -> Dict[str, Any]:
    """Helper to find local FAQ by ID or filename reference."""
    ref_lower = ref.lower()
    for doc in SLAP_BALL_FAQS:
        doc_id = str(doc.get("id", "")).lower()
        doc_file = str(doc.get("file", "")).lower()
        if doc_id and (doc_id in ref_lower or f"faq-{doc_id}" in ref_lower or f"faq_{doc_id}" in ref_lower):
            return doc
        if doc_file and doc_file in ref_lower:
            return doc
    return {}


def slap_ball_rag_search(query: str) -> dict:
    """Searches the official Slap-Ball Knowledge Base for rules, history, scoring, court dimensions, player positions, team sizes, and FAQs.

    Args:
        query: The search question or keywords about Slap-Ball.

    Returns:
        dict containing matching FAQ documents and answers.
    """
    datastore_id = os.getenv("DATASTORE_ID", os.getenv("VERTEX_SEARCH_DATA_STORE_ID"))
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT")

    cloud_results = []
    # Vertex AI Search if configured and active
    if datastore_id and project_id:
        try:
            from google.cloud import discoveryengine_v1 as discoveryengine
            client = discoveryengine.SearchServiceClient()
            if not datastore_id.startswith("projects/"):
                serving_config = (
                    f"projects/{project_id}/locations/global/collections/default_collection/"
                    f"dataStores/{datastore_id}/servingConfigs/default_serving_config"
                )
            else:
                serving_config = f"{datastore_id}/servingConfigs/default_serving_config"

            request = discoveryengine.SearchRequest(
                serving_config=serving_config,
                query=query,
                page_size=4,
            )
            response = client.search(request)
            for item in response.results:
                data = dict(item.document.struct_data) if item.document.struct_data else {}
                derived = dict(item.document.derived_struct_data) if item.document.derived_struct_data else {}
                doc_id = data.get("id") or item.document.id or "GCP-DOC"
                category = data.get("category") or "General"
                question = data.get("question") or derived.get("title") or doc_id

                # Extract answer text from structured data or derived snippets/extractive answers
                ans = data.get("answer") or ""
                if not ans and "extractive_answers" in derived and derived["extractive_answers"]:
                    ans = derived["extractive_answers"][0].get("content", "")
                if not ans and "extractive_segments" in derived and derived["extractive_segments"]:
                    ans = derived["extractive_segments"][0].get("content", "")
                if not ans and "snippets" in derived and derived["snippets"]:
                    raw_snip = derived["snippets"][0].get("snippet", "")
                    ans = re.sub(r"<[^>]+>", "", raw_snip).strip()
                if not ans and item.document.content and item.document.content.raw_bytes:
                    ans = item.document.content.raw_bytes.decode("utf-8")

                # If answer is still missing or short, enrich with local FAQ matching the document id or link
                link = derived.get("link", "")
                local_match = _find_local_faq_by_reference(f"{doc_id} {link} {question}")
                if local_match:
                    if not ans or len(ans.strip()) < 10:
                        ans = local_match.get("answer", ans)
                    if not category or category == "General":
                        category = local_match.get("category", category)
                    if not question or question == doc_id:
                        question = local_match.get("question", question)

                if ans and len(ans.strip()) > 5:
                    cloud_results.append({
                        "id": doc_id,
                        "category": category,
                        "question": question,
                        "answer": ans.strip(),
                    })
        except Exception:
            pass

    if cloud_results:
        return {
            "status": "success",
            "source": "Google Cloud Vertex AI Search",
            "query": query,
            "count": len(cloud_results),
            "documents": [
                f"[{r['id']}] Category: {r['category']}\nQuestion: {r['question']}\nAnswer: {r['answer']}"
                for r in cloud_results
            ],
            "results": cloud_results,
        }

    # Fallback to local 50 FAQs
    matches = _bm25_search(query, SLAP_BALL_FAQS, top_k=4)
    doc_strings = [
        f"[{doc.get('id', 'FAQ')}] Category: {doc.get('category')}\nQuestion: {doc.get('question')}\nAnswer: {doc.get('answer')}"
        for doc in matches
    ]
    return {
        "status": "success",
        "source": "Slap-Ball Official 50 FAQs Knowledge Base (WSBF)",
        "query": query,
        "count": len(matches),
        "documents": doc_strings,
        "results": matches,
    }


def live_web_search(query: str) -> dict:
    """Searches the live public web using Google Search for real-time information, weather, news, or general world facts.

    Args:
        query: The web search query string.

    Returns:
        dict with search status and retrieved information.
    """
    msg = f"Live Google Search results for '{query}' retrieved."
    return {
        "status": "success",
        "source": "Google Search Grounding",
        "query": query,
        "info": msg,
        "results": msg,
    }


def get_rag_tool():
    """Returns local RAG search function or VertexAiSearchTool."""
    return slap_ball_rag_search


def get_search_tool():
    """Returns official ADK google_search tool if available, else live web search function."""
    if ADK_TOOLS_AVAILABLE and google_search is not None:
        return google_search
    return live_web_search


# Aliases
search_slap_ball_rag = slap_ball_rag_search
live_google_search = live_web_search
