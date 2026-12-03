"""
Google ADK Multi-Agent System for Slap-Ball RAG and Live Google Search Grounding.
"""

import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from rag_and_search.tools import (
    slap_ball_rag_search,
    live_web_search,
    get_rag_tool,
    get_search_tool,
)

try:
    from google.adk.agents import Agent
    ADK_AVAILABLE = True
except ImportError:
    ADK_AVAILABLE = False
    Agent = None

MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.5-flash")

# Instructions
RAG_AGENT_INSTRUCTION = """You are the official Slap-Ball Rules & Knowledge Specialist.
Your sole responsibility is to answer user questions about the sport of Slap-Ball.

Instructions:
1. Always call `slap_ball_rag_search` with the user query or key search terms (e.g., 'team size', 'player positions', 'court dimensions', 'scoring', etc.).
2. Thoroughly read the retrieved FAQ documents, questions, and answers returned by the tool.
3. Formulate a direct, detailed answer based on the retrieved information, citing the relevant FAQ ID (e.g., [FAQ-008]).
4. When answering questions regarding team sizes, court dimensions, scoring, rules, or player positions, extract and present the facts clearly from the search results.

DELEGATION & HANDOFF:
- You ONLY handle questions regarding Slap-Ball.
- If the user asks a question about external live topics, weather, non-Slap-Ball sports (e.g., Volleyball, Tennis), or general web knowledge, IMMEDIATELY transfer control to `search_agent` or transfer back to `root_agent`. Do NOT attempt to answer external questions.
"""

SEARCH_AGENT_INSTRUCTION = """You are the Live Web & General Knowledge Specialist.
Your job is to search the public web using Google Search to answer questions about external sports,
current events, weather, geography, or real-world facts. Always provide concise, grounded answers with clear source attribution.

DELEGATION & HANDOFF:
- You ONLY handle external web search and general knowledge. You do NOT have access to private Slap-Ball knowledge base.
- If the user asks ANY question about the sport of Slap-Ball (rules, team size, court dimensions, scoring, players, equipment, history, FAQs), you MUST IMMEDIATELY transfer control to `rag_agent` or transfer back to `root_agent`. Do NOT attempt to answer Slap-Ball questions yourself.
"""

ROOT_AGENT_INSTRUCTION = """You are the Root Coordinator Agent for user questions.
You have two specialized sub-agents:
1. `rag_agent`: Specialist for all questions about the sport of Slap-Ball (rules, equipment, teams, players, court dimensions, scoring, fouls).
2. `search_agent`: Specialist for live world data, weather, other sports (e.g., Volleyball, Basketball), and general web search.

Routing guidelines:
- If the question is about Slap-Ball, delegate to `rag_agent`.
- If the question is about live external data, weather, or real-world facts, delegate to `search_agent`.
- If the question asks for a comparison or involves both, consult both agents and synthesize a comprehensive answer.
"""

rag_tool = get_rag_tool()
search_tool = get_search_tool()

if ADK_AVAILABLE and Agent is not None:
    rag_agent = Agent(
        name="rag_agent",
        model=MODEL_NAME,
        description="Official specialist for the sport of Slap-Ball. Answers questions about rules, scoring, history, and FAQs using the RAG Datastore.",
        instruction=RAG_AGENT_INSTRUCTION,
        tools=[rag_tool],
        disallow_transfer_to_parent=False,
        disallow_transfer_to_peers=False,
    )

    search_agent = Agent(
        name="search_agent",
        model=MODEL_NAME,
        description="Searches live public web information, news, weather, and general world knowledge using Google Search.",
        instruction=SEARCH_AGENT_INSTRUCTION,
        tools=[search_tool],
        disallow_transfer_to_parent=False,
        disallow_transfer_to_peers=False,
    )

    root_agent = Agent(
        name="root_agent",
        model=MODEL_NAME,
        description="Root router agent that receives user queries and delegates to either rag_agent or search_agent.",
        instruction=ROOT_AGENT_INSTRUCTION,
        sub_agents=[rag_agent, search_agent],
    )

else:
    class MockAgent:
        def __init__(self, name, model, description, instruction, tools=None, sub_agents=None):
            self.name = name
            self.model = model
            self.description = description
            self.instruction = instruction
            self.tools = tools or []
            self.sub_agents = sub_agents or []

    rag_agent = MockAgent(
        name="rag_agent",
        model=MODEL_NAME,
        description="Official specialist for the sport of Slap-Ball.",
        instruction=RAG_AGENT_INSTRUCTION,
        tools=[rag_tool],
    )

    search_agent = MockAgent(
        name="search_agent",
        model=MODEL_NAME,
        description="Searches live public information using Google Search.",
        instruction=SEARCH_AGENT_INSTRUCTION,
        tools=[search_tool],
    )

    root_agent = MockAgent(
        name="root_agent",
        model=MODEL_NAME,
        description="Root router agent that delegates to rag_agent or search_agent.",
        instruction=ROOT_AGENT_INSTRUCTION,
        sub_agents=[rag_agent, search_agent],
    )

slap_ball_rag_agent = rag_agent
google_search_agent = search_agent
