import os
import sys
import json
import asyncio
from typing import Any
from google.adk.agents import Agent
from google.adk import Workflow, Context
from google.adk.workflow import node
from backend.app.agents.child_agents import (
    run_health_agent,
    run_nutrition_agent,
    run_growth_agent,
    run_learning_agent,
    run_play_agent,
    run_emotion_agent,
    run_safety_agent
)
from backend.app.database import SessionLocal
from backend.app.models import ChatSession, Child, GrowthMetric
from datetime import datetime

# =====================================================================
# MOTHER AGENT (ORCHESTRATOR) PLANNING NODE
# =====================================================================
planner = Agent(
    name="planner",
    model="gemini-2.5-flash",
    output_key="plan_json",   # ADK 2.x: stores LLM text output into ctx.state["plan_json"]
    instruction=(
        "You are AURA's Central Mother Agent Orchestrator. Your role is task decomposition.\n"
        "Analyze the parent's request and determine which specialized child-care agents should be invoked.\n"
        "The specialized agents and their areas are:\n"
        "- health: Symptom analysis, medications, vaccination schedule, general health queries.\n"
        "- nutrition: Meal planning, hydration recommendations, calorie target, allergy checks.\n"
        "- growth: Growth milestones, height/weight analysis, percentile charts.\n"
        "- learning: Cognitive games, educational tasks, reading/writing activities, skill assessment.\n"
        "- play: Active indoor/outdoor playtime ideas, physical exercise, screen time limits.\n"
        "- emotion: Managing temper tantrums, mood swings, positive parenting guidance, behavioral support.\n"
        "- safety: Child-proofing recommendations, safety risk assessment, first aid/emergency procedures.\n\n"
        "Output a single valid JSON object containing keys for each agent ('health', 'nutrition', 'growth', "
        "'learning', 'play', 'emotion', 'safety'). The value for a key must be a clear query string (task) "
        "for that agent if it is relevant to the parent's query, or null if that agent is not required.\n"
        "You MUST output ONLY a valid JSON block without markdown wrappers, explanation, or ```json tags.\n"
        "Example response format:\n"
        "{\n"
        "  \"health\": \"Analyze child's mild fever of 100.5F and check if acetaminophen is okay.\",\n"
        "  \"nutrition\": \"Suggest fluid intake and foods for a feverish child.\",\n"
        "  \"growth\": null,\n"
        "  \"learning\": null,\n"
        "  \"play\": \"Recommend quiet indoor play activities.\",\n"
        "  \"emotion\": null,\n"
        "  \"safety\": null\n"
        "}"
    )
)

# =====================================================================
# MOTHER AGENT ROUTING NODE (DYNAMIC MULTI-AGENT INVOCATION LAYER)
# Wrapped as a FunctionNode using the @node decorator from ADK 2.x
# =====================================================================
@node
async def router_node(node_input: Any, ctx: Context) -> str:
    """
    Parses the JSON plan from the planner node (stored in ctx.state["plan_json"]),
    extracts child profiles, and runs the specialized MCP child agents concurrently.
    """
    # 1. Read the JSON plan from session state (written by planner's output_key)
    raw_plan = ctx.state.get("plan_json", "") or ""
    try:
        cleaned_input = raw_plan.strip()
        # Strip markdown code fences if present
        if cleaned_input.startswith("```json"):
            cleaned_input = cleaned_input[7:]
        if cleaned_input.startswith("```"):
            cleaned_input = cleaned_input[3:]
        if cleaned_input.endswith("```"):
            cleaned_input = cleaned_input[:-3]
        plan = json.loads(cleaned_input.strip())
    except Exception as e:
        print(f"[Orchestrator] Error parsing planner JSON output: {str(e)}. Raw: {raw_plan}", file=sys.stderr)
        # Fallback: extract the raw message from node_input content
        fallback_text = ""
        if hasattr(node_input, "parts"):
            fallback_text = " ".join(p.text for p in node_input.parts if hasattr(p, "text") and p.text)
        plan = {"health": fallback_text or "General child health query"}

    # 2. Retrieve child profile from DB using session ID
    db = SessionLocal()
    child_name = "Sophia"
    age_months = 36
    allergies = "None"
    height_cm = 95.0
    weight_kg = 14.5

    try:
        session_id = ctx.session.id
        db_session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if db_session and db_session.child:
            child = db_session.child
            child_name = child.name

            # Calculate child age in months
            dob = child.date_of_birth
            today = datetime.utcnow().date()
            age_months = (today.year - dob.year) * 12 + today.month - dob.month
            allergies = child.allergy_profile or "None"

            # Load latest height/weight
            latest_growth = (
                db.query(GrowthMetric)
                .filter(GrowthMetric.child_id == child.id)
                .order_by(GrowthMetric.recorded_date.desc())
                .first()
            )
            if latest_growth:
                height_cm = latest_growth.height_cm
                weight_kg = latest_growth.weight_kg
    except Exception as e:
        print(f"[Orchestrator] Database session extraction error: {str(e)}", file=sys.stderr)
    finally:
        db.close()

    tasks = []
    invoked_agents = []

    # Map keys to actual async agent tasks
    if plan.get("health"):
        tasks.append(run_health_agent(child_name, age_months, plan["health"]))
        invoked_agents.append("health")
    if plan.get("nutrition"):
        tasks.append(run_nutrition_agent(child_name, age_months, plan["nutrition"], allergies))
        invoked_agents.append("nutrition")
    if plan.get("growth"):
        tasks.append(run_growth_agent(child_name, age_months, height_cm, weight_kg, plan["growth"]))
        invoked_agents.append("growth")
    if plan.get("learning"):
        tasks.append(run_learning_agent(child_name, age_months, plan["learning"]))
        invoked_agents.append("learning")
    if plan.get("play"):
        tasks.append(run_play_agent(child_name, age_months, plan["play"]))
        invoked_agents.append("play")
    if plan.get("emotion"):
        tasks.append(run_emotion_agent(child_name, age_months, plan["emotion"]))
        invoked_agents.append("emotion")
    if plan.get("safety"):
        tasks.append(run_safety_agent(child_name, age_months, plan["safety"]))
        invoked_agents.append("safety")

    if not tasks:
        return "=== GENERAL SYSTEM NOTICE ===\nNo specialized child agents were selected. The Mother Agent will respond directly."

    # Execute all invoked child agents in parallel using MCP Tools
    responses = await asyncio.gather(*tasks, return_exceptions=True)

    # Compile the outputs from all agents
    compiled_outputs = ""
    for agent_name, response in zip(invoked_agents, responses):
        if isinstance(response, Exception):
            compiled_outputs += f"=== {agent_name.upper()} AGENT ERROR ===\n{str(response)}\n\n"
        else:
            compiled_outputs += f"=== {agent_name.upper()} AGENT RESPONSE ===\n{response}\n\n"

    # Store invoked agents list in ADK session state for A2UI visualization
    # ctx.state supports dict-like mutation
    ctx.state["invoked_agents"] = invoked_agents

    return compiled_outputs


# =====================================================================
# MOTHER AGENT RESPONSE CONSOLIDATION NODE
# =====================================================================
consolidator = Agent(
    name="consolidator",
    model="gemini-2.5-flash",
    instruction=(
        "You are AURA's Central Mother Agent Orchestrator. Your role is response synthesis.\n"
        "You will receive a set of specialized child-care agent responses, along with the parent's "
        "original query.\n"
        "Synthesize all specialized outputs into a single, beautifully organized, structured response.\n"
        "Include relevant sections based on the active child care agents (e.g. Health advice, Nutrition, play ideas).\n"
        "Rules:\n"
        "1. Write in a warm, empathetic, and professional tone suitable for parents.\n"
        "2. Format utilizing clean Markdown with appropriate emojis and lists.\n"
        "3. Highlight critical health or safety warnings with bullet points or callout boxes.\n"
        "4. Avoid raw text duplicates; combine redundant recommendations into a cohesive plan."
    )
)

# =====================================================================
# CENTRAL WORKFLOW GRAPH REGISTRATION
# =====================================================================
workflow = Workflow(
    name="aura_orchestrator",
    edges=[
        ("START", planner),
        (planner, router_node),
        (router_node, consolidator)
    ]
)
