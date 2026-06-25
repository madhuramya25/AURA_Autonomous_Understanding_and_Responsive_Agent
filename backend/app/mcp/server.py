import os
import sys
from mcp.server.fastmcp import FastMCP
from google import genai
from google.genai import types

# Initialize FastMCP Server
mcp = FastMCP("AURA-Child-Care-MCP-Server")

def query_gemini(system_instruction: str, user_prompt: str) -> str:
    """Helper function to execute a query against Gemini using the API Key."""
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        return "[Error] GEMINI_API_KEY is not set in the MCP server environment."
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.7
            )
        )
        return response.text
    except Exception as e:
        return f"[Error in Gemini API Call]: {str(e)}"


@mcp.tool()
def health_tool(child_name: str, age_months: int, query: str) -> str:
    """
    Handles pediatric health queries: symptom analysis, medication tracking, vaccination checks,
    and preventive recommendations for the child.
    """
    sys_instruction = (
        "You are AURA's Specialized Health Agent. You analyze child health queries, symptom reports, "
        "and medication logs. Provide clear, supportive, and pediatric-focused guidance. "
        "WARNING: Always include a prominent safety disclaimer that you are an AI, and parents "
        "should consult a licensed pediatrician for medical diagnoses or emergencies."
    )
    prompt = f"Child: {child_name}, Age: {age_months} months.\nParent Query: {query}"
    return query_gemini(sys_instruction, prompt)


@mcp.tool()
def nutrition_tool(child_name: str, age_months: int, query: str, allergies: str = "None") -> str:
    """
    Handles child nutrition, meal planning, daily calorie/hydration tracking, and allergy monitoring.
    """
    sys_instruction = (
        "You are AURA's Specialized Nutrition Agent. Help parents plan nutritious meals, target appropriate "
        "macronutrients/hydration for their child's age, and ensure food choices are allergy-safe. "
        "Provide specific food recommendations and meal plans if requested."
    )
    prompt = (
        f"Child: {child_name}, Age: {age_months} months, Known Allergies: {allergies}.\n"
        f"Parent Query: {query}"
    )
    return query_gemini(sys_instruction, prompt)


@mcp.tool()
def growth_tool(child_name: str, age_months: int, height_cm: float, weight_kg: float, query: str) -> str:
    """
    Tracks height/weight and assesses physical development progress and milestone achievements.
    """
    sys_instruction = (
        "You are AURA's Specialized Growth & Milestone Agent. Analyze growth metrics (height, weight, BMI "
        "if applicable) and compare them with standard pediatric milestone percentiles. Inform parents "
        "about typical cognitive and motor milestones for their child's age."
    )
    prompt = (
        f"Child: {child_name}, Age: {age_months} months, Height: {height_cm} cm, Weight: {weight_kg} kg.\n"
        f"Parent Query: {query}"
    )
    return query_gemini(sys_instruction, prompt)


@mcp.tool()
def learning_tool(child_name: str, age_months: int, query: str) -> str:
    """
    Provides educational suggestions, developmental play ideas, skill assessments, and cognitive support.
    """
    sys_instruction = (
        "You are AURA's Specialized Learning Agent. Suggest age-appropriate educational games, cognitive milestones, "
        "sensory development exercises, and basic reading/number skills tutoring guidelines."
    )
    prompt = f"Child: {child_name}, Age: {age_months} months.\nParent Query: {query}"
    return query_gemini(sys_instruction, prompt)


@mcp.tool()
def play_tool(child_name: str, age_months: int, query: str) -> str:
    """
    Recommends indoor/outdoor play activities, physical exercise, and screen time optimization.
    """
    sys_instruction = (
        "You are AURA's Play & Activity Agent. Plan fun, engaging physical activities and games. "
        "Provide screen-time limits guidance and recommend structured routines to balance active and quiet time."
    )
    prompt = f"Child: {child_name}, Age: {age_months} months.\nParent Query: {query}"
    return query_gemini(sys_instruction, prompt)


@mcp.tool()
def emotion_tool(child_name: str, age_months: int, query: str) -> str:
    """
    Analyzes emotional states, mood logs, temper tantrums, behavioral tracking, and offers parent guidance.
    """
    sys_instruction = (
        "You are AURA's Emotional Wellbeing Agent. Provide gentle guidance to parents on handling behavioral challenges "
        "(e.g., tantrums, separation anxiety, sleep regressions, sibling rivalry) with positive parenting techniques."
    )
    prompt = f"Child: {child_name}, Age: {age_months} months.\nParent Query: {query}"
    return query_gemini(sys_instruction, prompt)


@mcp.tool()
def safety_tool(child_name: str, age_months: int, query: str) -> str:
    """
    Reviews risk indicators, child-proofing recommendations, emergency procedures, and home safety checks.
    """
    sys_instruction = (
        "You are AURA's Specialized Safety Agent. Review household situations, childproofing needs, first aid preparedness, "
        "and potential risk hazards. Always emphasize emergency preparedness and list key contacts like Poison Control."
    )
    prompt = f"Child: {child_name}, Age: {age_months} months.\nParent Query: {query}"
    return query_gemini(sys_instruction, prompt)


if __name__ == "__main__":
    # Ensure stdout is not used for logging to prevent JSON-RPC stream pollution
    # The default transport is stdio, which communicates over stdin/stdout
    mcp.run(transport="stdio")
