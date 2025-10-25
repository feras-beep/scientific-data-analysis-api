"""
Claude AI Integration Router
Proxies requests to Claude API to avoid CORS issues in browser
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import anthropic
from anthropic import Anthropic

from ..config import settings
from ..utils.auth import verify_api_key

router = APIRouter(prefix="/api/claude", tags=["claude"])


class Message(BaseModel):
    role: str
    content: str


class ClaudeRequest(BaseModel):
    message: str
    context: Optional[Dict[str, Any]] = None
    conversation_history: Optional[List[Message]] = None
    max_tokens: int = 1024


class ClaudeResponse(BaseModel):
    message: str
    usage: Dict[str, int]
    model: str


@router.post("/ask", response_model=ClaudeResponse)
async def ask_claude(
    request: ClaudeRequest,
    api_key: str = Depends(verify_api_key),
):
    """
    Proxy Claude API request to avoid CORS issues

    The Claude API key is stored in the backend .env file for security
    """

    # Get Claude API key from environment
    claude_api_key = settings.claude_api_key
    if not claude_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Claude API key not configured on server. Please set CLAUDE_API_KEY in .env file."
        )

    # Build system prompt with context
    system_prompt = build_system_prompt(request.context or {})

    # Build message history
    messages = []
    if request.conversation_history:
        messages = [{"role": msg.role, "content": msg.content} for msg in request.conversation_history]
    messages.append({"role": "user", "content": request.message})

    try:
        # Call Claude API
        client = Anthropic(api_key=claude_api_key)
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=request.max_tokens,
            system=system_prompt,
            messages=messages
        )

        # Extract response text
        response_text = response.content[0].text

        return ClaudeResponse(
            message=response_text,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens
            },
            model=response.model
        )

    except anthropic.APIError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Claude API error: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error calling Claude API: {str(e)}"
        )


def build_system_prompt(context: Dict[str, Any]) -> str:
    """Build context-aware system prompt for Claude"""

    prompt = """You are a helpful statistical consultant assistant integrated into a scientific data analysis platform.

Your role:
- Answer questions about statistical methods, p-values, effect sizes, assumptions, etc.
- Help users understand when to use different statistical tests
- Explain statistical concepts in clear, accessible language
- Provide guidance on study design and analysis planning
- Interpret statistical results

Current context:
"""

    if context.get("currentProject"):
        project = context["currentProject"]
        prompt += f"""
Project: {project.get('title', 'Untitled')}
Research Question: {project.get('research_question', 'Not specified')}
Study Design: {project.get('study_design', 'Not specified')}
"""

    if context.get("currentDataset"):
        dataset = context["currentDataset"]
        prompt += f"""
Dataset: {dataset.get('filename', 'Unknown')}
Rows: {dataset.get('n_rows', 'Unknown')}
Columns: {dataset.get('n_columns', 'Unknown')}
"""

    if context.get("lastAnalysis"):
        analysis = context["lastAnalysis"]
        prompt += f"""
Last Analysis:
- Type: {analysis.get('analysis_type', 'Unknown')}
- Summary: {analysis.get('summary', 'No summary')}
"""

    prompt += """

Guidelines:
- Be concise but thorough
- Use examples when helpful
- Cite statistical assumptions when relevant
- Recommend appropriate analyses based on data types and research questions
"""

    return prompt
