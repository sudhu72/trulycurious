"""Generates images via DALL-E 3 and video scripts via Claude + Runway prompts."""
import httpx
from openai import OpenAI
from models.database import get_setting, Session


def _get_openai(session: Session) -> OpenAI:
    api_key = get_setting(session, "openai_api_key") or ""
    return OpenAI(api_key=api_key)


def generate_image(session: Session, prompt: str, size: str = "1024x1024") -> dict:
    """Returns image URL and revised prompt from DALL-E 3."""
    client = _get_openai(session)
    # Always prepend brand style guide
    styled_prompt = (
        f"Scientific illustration in a modern editorial style, clean and vibrant. "
        f"No text or logos. {prompt}"
    )
    response = client.images.generate(
        model="dall-e-3",
        prompt=styled_prompt,
        size=size,  # type: ignore
        quality="standard",
        n=1,
    )
    img = response.data[0]
    return {
        "url": img.url,
        "revised_prompt": img.revised_prompt or styled_prompt,
    }


def generate_video_script(session: Session, topic: str, duration_seconds: int = 30) -> dict:
    """Generates a short-form video script and Runway prompt for a science topic."""
    import anthropic
    api_key = get_setting(session, "anthropic_api_key") or ""
    client = anthropic.Anthropic(api_key=api_key)

    prompt = f"""Create a {duration_seconds}-second short-form video script about: {topic}

For Truly Curious — science publication. Accessible, wonder-driven tone.

Return JSON with:
- hook (first 3 seconds, single punchy sentence)
- narration (full script, {duration_seconds} seconds at ~130 wpm)
- visual_cues (list of 3-5 brief shot descriptions)
- runway_prompt (text-to-video prompt for Runway ML, describe the opening visual)
- hashtags (list of 5 relevant hashtags)
- platform_notes (best platform: TikTok/Reels/YouTube Shorts)

Output valid JSON only."""

    msg = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}]
    )
    import json
    text = msg.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


async def generate_runway_video(session: Session, runway_prompt: str, image_url: str = "") -> dict:
    """Submits a video generation job to Runway ML API."""
    api_key = get_setting(session, "runway_api_key") or ""
    if not api_key:
        return {"error": "Runway API key not configured", "status": "skipped"}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "X-Runway-Version": "2024-11-06",
    }
    payload = {
        "model": "gen3a_turbo",
        "promptText": runway_prompt,
        "duration": 5,
        "ratio": "1280:768",
    }
    if image_url:
        payload["promptImage"] = image_url

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            "https://api.dev.runwayml.com/v1/image_to_video",
            json=payload,
            headers=headers,
        )
        if r.status_code in (200, 201):
            data = r.json()
            return {"task_id": data.get("id"), "status": "pending"}
        return {"error": r.text, "status": "failed"}
