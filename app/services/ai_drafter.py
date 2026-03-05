import json

import anthropic

from app.config import settings

SOP_SYSTEM_PROMPT = """You are an SOP writer. Given a process description, create a structured SOP as JSON.

Write at a 5th-grade reading level. Use short sentences (10-15 words max). One action per step.
Start each step with an action verb (Click, Open, Enter, Verify, Check).

Return ONLY valid JSON with this exact structure:
{
  "purpose": "One sentence describing what this process achieves",
  "audience": "Who performs this process",
  "tools": ["Tool 1", "Tool 2"],
  "prerequisites": ["Requirement 1", "Requirement 2"],
  "steps": [
    {
      "title": "Step Title",
      "actions": ["Do this specific action", "Do this next action"],
      "expected_result": "What you should see after this step",
      "warning": null
    }
  ],
  "quality_checks": ["Verification item 1", "Verification item 2"],
  "common_problems": [
    {
      "problem": "Specific problem",
      "cause": "Why it happens",
      "fix": "How to fix it"
    }
  ]
}"""


async def draft_sop(process_description: str, title: str = "") -> dict:
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    user_msg = f"Process to document: {process_description}"
    if title:
        user_msg = f"Title: {title}\n\n{user_msg}"

    message = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        system=SOP_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )

    text = message.content[0].text
    # Strip markdown code fences if present
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0]

    return json.loads(text)
