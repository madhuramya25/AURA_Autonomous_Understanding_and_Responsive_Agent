import asyncio
from typing import Optional
from backend.app.mcp.client import mcp_client

async def run_health_agent(child_name: str, age_months: int, query: str) -> str:
    """Calls the specialized Health Agent on the MCP server."""
    try:
        return await mcp_client.call_tool("health_tool", {
            "child_name": child_name,
            "age_months": age_months,
            "query": query
        })
    except Exception as e:
        return f"[Health Agent Error]: {str(e)}"

async def run_nutrition_agent(child_name: str, age_months: int, query: str, allergies: str = "None") -> str:
    """Calls the specialized Nutrition Agent on the MCP server."""
    try:
        return await mcp_client.call_tool("nutrition_tool", {
            "child_name": child_name,
            "age_months": age_months,
            "query": query,
            "allergies": allergies
        })
    except Exception as e:
        return f"[Nutrition Agent Error]: {str(e)}"

async def run_growth_agent(child_name: str, age_months: int, height_cm: float, weight_kg: float, query: str) -> str:
    """Calls the specialized Growth & Milestone Agent on the MCP server."""
    try:
        return await mcp_client.call_tool("growth_tool", {
            "child_name": child_name,
            "age_months": age_months,
            "height_cm": height_cm,
            "weight_kg": weight_kg,
            "query": query
        })
    except Exception as e:
        return f"[Growth Agent Error]: {str(e)}"

async def run_learning_agent(child_name: str, age_months: int, query: str) -> str:
    """Calls the specialized Learning Agent on the MCP server."""
    try:
        return await mcp_client.call_tool("learning_tool", {
            "child_name": child_name,
            "age_months": age_months,
            "query": query
        })
    except Exception as e:
        return f"[Learning Agent Error]: {str(e)}"

async def run_play_agent(child_name: str, age_months: int, query: str) -> str:
    """Calls the specialized Play & Activity Agent on the MCP server."""
    try:
        return await mcp_client.call_tool("play_tool", {
            "child_name": child_name,
            "age_months": age_months,
            "query": query
        })
    except Exception as e:
        return f"[Play Agent Error]: {str(e)}"

async def run_emotion_agent(child_name: str, age_months: int, query: str) -> str:
    """Calls the specialized Emotional Wellbeing Agent on the MCP server."""
    try:
        return await mcp_client.call_tool("emotion_tool", {
            "child_name": child_name,
            "age_months": age_months,
            "query": query
        })
    except Exception as e:
        return f"[Emotional Wellbeing Agent Error]: {str(e)}"

async def run_safety_agent(child_name: str, age_months: int, query: str) -> str:
    """Calls the specialized Safety Agent on the MCP server."""
    try:
        return await mcp_client.call_tool("safety_tool", {
            "child_name": child_name,
            "age_months": age_months,
            "query": query
        })
    except Exception as e:
        return f"[Safety Agent Error]: {str(e)}"
