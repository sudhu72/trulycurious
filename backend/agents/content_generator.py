"""Generates text content (newsletters, social posts, email campaigns) via Claude."""
import anthropic
from models.database import get_setting, Session

SITE_CONTEXT = """
Truly Curious (trulycurious.com) is a science publication that humanizes research and
showcases the non-linear process of discovery. It targets intellectually curious general
readers (from high school to professional level), focuses on unconventional studies at
the edge of human knowledge, and follows SPJ ethics. Tone: accessible, witty, wonder-driven.
"""

PLATFORM_GUIDES = {
    "twitter": "Max 280 chars. Hook in first 5 words. Use 1-2 hashtags. Conversational.",
    "instagram": "Engaging caption 150-300 chars. 5-10 hashtags. Emoji-friendly. Story-first.",
    "facebook": "150-300 words. Conversational and shareable. Ask a question at the end.",
    "linkedin": "Professional yet curious. 200-400 words. Insight-driven. No fluff.",
    "newsletter": "Subject line + 400-600 word body. Personal, curious tone. One clear CTA.",
    "email": "Subject + preheader + 300-500 word body. One article focus. Clear CTA button text.",
}


def _get_client(session: Session) -> anthropic.Anthropic:
    api_key = get_setting(session, "anthropic_api_key") or ""
    return anthropic.Anthropic(api_key=api_key)


def generate_social_post(session: Session, topic: str, platform: str,
                         article_title: str = "", article_summary: str = "") -> str:
    client = _get_client(session)
    guide = PLATFORM_GUIDES.get(platform, "Keep it engaging and on-brand.")
    article_ctx = f"\nArticle: {article_title}\nSummary: {article_summary}" if article_title else ""
    prompt = f"""{SITE_CONTEXT}
Platform guidelines: {guide}{article_ctx}

Topic/angle: {topic}

Write a {platform} post for Truly Curious. Output only the post text, no labels."""

    msg = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}]
    )
    return msg.content[0].text.strip()


def generate_newsletter(session: Session, recent_articles: list[dict],
                        edition_theme: str = "") -> dict:
    client = _get_client(session)
    articles_text = "\n".join(
        f"- {a['title']}: {a.get('summary', '')}" for a in recent_articles[:5]
    )
    theme_ctx = f"Edition theme: {edition_theme}" if edition_theme else ""
    prompt = f"""{SITE_CONTEXT}
{theme_ctx}

Recent articles:
{articles_text}

Create a weekly newsletter. Return JSON with keys:
- subject_line (compelling, <60 chars)
- preview_text (<90 chars teaser)
- intro (2-3 sentence personal opener)
- body (400-600 words, highlight 2-3 articles with brief commentary, curiosity hooks)
- cta_text (call-to-action button label)
- cta_url (use https://trulycurious.com)
- sign_off (warm closing, 1 sentence)

Output valid JSON only."""

    msg = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}]
    )
    import json
    text = msg.content[0].text.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


def generate_email_campaign(session: Session, article_title: str,
                            article_summary: str, article_url: str) -> dict:
    client = _get_client(session)
    prompt = f"""{SITE_CONTEXT}

Article: {article_title}
Summary: {article_summary}
URL: {article_url}

Create a promotional email campaign for this article. Return JSON with keys:
- subject_line (<60 chars, curiosity-driven)
- preview_text (<90 chars)
- headline (bold opener, 1 line)
- body (300-400 words, accessible science storytelling)
- cta_text (button label)
- image_prompt (DALL-E prompt to generate a relevant illustration)

Output valid JSON only."""

    msg = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}]
    )
    import json
    text = msg.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


def generate_campaign_ideas(session: Session, mind_map_nodes: list[dict]) -> list[dict]:
    """Given mind map nodes, suggest campaign ideas."""
    client = _get_client(session)
    topics = [n["label"] for n in mind_map_nodes if n.get("type") in ("article", "topic")][:15]
    prompt = f"""{SITE_CONTEXT}

Content topics available: {', '.join(topics)}

Generate 5 distinct marketing campaign ideas for Truly Curious. Each should target a
different audience segment or platform. Return JSON array of objects with keys:
- name, type (newsletter|social|email), platform, angle, estimated_reach, hook

Output valid JSON array only."""

    msg = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )
    import json
    text = msg.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())
