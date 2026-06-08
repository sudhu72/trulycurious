"""FastAPI backend — REST API + Telegram bot runner."""
import asyncio
import json
import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlmodel import Session, select

from models.database import (
    create_db, engine, get_session, get_setting, set_setting,
    Campaign, PublishLog, APISettings
)
from agents.site_analyzer import build_mind_map, get_mind_map
from agents.content_generator import (
    generate_social_post, generate_newsletter,
    generate_email_campaign, generate_campaign_ideas
)
from agents.image_generator import generate_image, generate_video_script
from social.twitter import post_tweet
from social.facebook import post_to_page
from social.instagram import post_to_instagram
from social.linkedin import post_to_linkedin
from mailer.sendgrid_sender import send_newsletter

# Telegram bot instance
_bot_task: Optional[asyncio.Task] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db()
    yield
    if _bot_task and not _bot_task.done():
        _bot_task.cancel()


app = FastAPI(title="Truly Curious Marketing API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://localhost:\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Settings ─────────────────────────────────────────────────────────────────

SETTING_KEYS = [
    "anthropic_api_key", "openai_api_key", "runway_api_key",
    "telegram_bot_token", "telegram_allowed_chats",
    "twitter_api_key", "twitter_api_secret",
    "twitter_access_token", "twitter_access_secret",
    "facebook_page_id", "facebook_page_token",
    "instagram_account_id",
    "linkedin_access_token", "linkedin_org_id",
    "sendgrid_api_key", "sendgrid_from_email", "sendgrid_test_email",
]


@app.get("/api/settings")
def get_all_settings(session: Session = Depends(get_session)):
    result = {}
    for key in SETTING_KEYS:
        val = get_setting(session, key) or ""
        # Mask secrets
        if "key" in key or "token" in key or "secret" in key:
            result[key] = "••••••••" if val else ""
        else:
            result[key] = val
    return result


class SettingsUpdate(BaseModel):
    settings: dict[str, str]


@app.post("/api/settings")
def update_settings(body: SettingsUpdate, session: Session = Depends(get_session)):
    for key, value in body.settings.items():
        if key in SETTING_KEYS and value != "••••••••":
            set_setting(session, key, value)
    return {"success": True}


# ─── Mind Map ──────────────────────────────────────────────────────────────────

@app.post("/api/mindmap/build")
async def api_build_mindmap(session: Session = Depends(get_session)):
    data = await build_mind_map(session)
    return data


@app.get("/api/mindmap")
def api_get_mindmap(session: Session = Depends(get_session)):
    return get_mind_map(session)


# ─── Content Generation ────────────────────────────────────────────────────────

class SocialPostRequest(BaseModel):
    platform: str
    topic: str
    article_title: str = ""
    article_summary: str = ""


@app.post("/api/generate/social-post")
def api_social_post(body: SocialPostRequest, session: Session = Depends(get_session)):
    text = generate_social_post(
        session, body.topic, body.platform,
        body.article_title, body.article_summary
    )
    camp = Campaign(
        name=f"{body.platform.title()} post: {body.topic[:40]}",
        campaign_type="social_post",
        content_text=text,
        status="draft",
    )
    camp.set_platforms([body.platform])
    session.add(camp)
    session.commit()
    session.refresh(camp)
    return {"id": camp.id, "text": text, "platform": body.platform}


class NewsletterRequest(BaseModel):
    edition_theme: str = ""


@app.post("/api/generate/newsletter")
def api_newsletter(body: NewsletterRequest, session: Session = Depends(get_session)):
    mm = get_mind_map(session)
    articles = [n for n in mm["nodes"] if n.get("type") == "article"][:5]
    nl = generate_newsletter(session, articles, body.edition_theme)
    camp = Campaign(
        name=f"Newsletter: {nl.get('subject_line', '')[:50]}",
        campaign_type="newsletter",
        content_text=json.dumps(nl),
        status="draft",
    )
    camp.set_platforms(["email"])
    session.add(camp)
    session.commit()
    session.refresh(camp)
    return {"id": camp.id, "newsletter": nl}


class EmailCampaignRequest(BaseModel):
    article_title: str
    article_summary: str = ""
    article_url: str = ""


@app.post("/api/generate/email-campaign")
def api_email_campaign(body: EmailCampaignRequest, session: Session = Depends(get_session)):
    ec = generate_email_campaign(
        session, body.article_title, body.article_summary, body.article_url
    )
    camp = Campaign(
        name=f"Email: {ec.get('subject_line', '')[:50]}",
        campaign_type="email",
        content_text=json.dumps(ec),
        status="draft",
    )
    camp.set_platforms(["email"])
    session.add(camp)
    session.commit()
    session.refresh(camp)
    return {"id": camp.id, "campaign": ec}


class ImageRequest(BaseModel):
    prompt: str
    size: str = "1024x1024"


@app.post("/api/generate/image")
def api_generate_image(body: ImageRequest, session: Session = Depends(get_session)):
    result = generate_image(session, body.prompt, body.size)
    return result


class VideoScriptRequest(BaseModel):
    topic: str
    duration_seconds: int = 30


@app.post("/api/generate/video-script")
def api_video_script(body: VideoScriptRequest, session: Session = Depends(get_session)):
    result = generate_video_script(session, body.topic, body.duration_seconds)
    return result


@app.post("/api/generate/campaign-ideas")
def api_campaign_ideas(session: Session = Depends(get_session)):
    mm = get_mind_map(session)
    ideas = generate_campaign_ideas(session, mm["nodes"])
    return {"ideas": ideas}


# ─── Campaigns ─────────────────────────────────────────────────────────────────

@app.get("/api/campaigns")
def list_campaigns(status: Optional[str] = None, session: Session = Depends(get_session)):
    query = select(Campaign).order_by(Campaign.created_at.desc())  # type: ignore
    if status:
        query = query.where(Campaign.status == status)
    camps = session.exec(query.limit(50)).all()
    return [
        {
            "id": c.id, "name": c.name, "type": c.campaign_type,
            "status": c.status, "platforms": c.get_platforms(),
            "created_at": c.created_at.isoformat(),
            "published_at": c.published_at.isoformat() if c.published_at else None,
        }
        for c in camps
    ]


@app.get("/api/campaigns/{camp_id}")
def get_campaign(camp_id: int, session: Session = Depends(get_session)):
    camp = session.get(Campaign, camp_id)
    if not camp:
        raise HTTPException(404, "Campaign not found")
    content = camp.content_text or ""
    try:
        parsed = json.loads(content)
    except Exception:
        parsed = content
    return {
        "id": camp.id, "name": camp.name, "type": camp.campaign_type,
        "status": camp.status, "platforms": camp.get_platforms(),
        "content": parsed, "image_url": camp.image_url,
        "created_at": camp.created_at.isoformat(),
    }


class CampaignImageUpdate(BaseModel):
    image_url: str


@app.patch("/api/campaigns/{camp_id}/image")
def update_campaign_image(camp_id: int, body: CampaignImageUpdate,
                          session: Session = Depends(get_session)):
    camp = session.get(Campaign, camp_id)
    if not camp:
        raise HTTPException(404, "Campaign not found")
    camp.image_url = body.image_url
    session.commit()
    return {"success": True}


# ─── Publishing ────────────────────────────────────────────────────────────────

@app.post("/api/campaigns/{camp_id}/publish")
async def publish_campaign(camp_id: int, session: Session = Depends(get_session)):
    camp = session.get(Campaign, camp_id)
    if not camp:
        raise HTTPException(404, "Campaign not found")

    platforms = camp.get_platforms()
    text = camp.content_text or ""
    results = {}

    for platform in platforms:
        if platform == "twitter":
            r = post_tweet(session, text, camp.image_url or "")
        elif platform == "facebook":
            r = await post_to_page(session, text, camp.image_url or "")
        elif platform == "instagram":
            r = await post_to_instagram(session, text, camp.image_url or "")
        elif platform == "linkedin":
            r = await post_to_linkedin(session, text, image_url=camp.image_url or "")
        elif platform in ("email", "newsletter"):
            try:
                nl_data = json.loads(text)
            except Exception:
                nl_data = {"subject_line": camp.name, "body": text}
            r = await send_newsletter(session, nl_data)
        else:
            r = {"success": False, "error": f"Unknown platform: {platform}"}

        results[platform] = r
        log = PublishLog(
            campaign_id=camp_id, platform=platform,
            status="success" if r.get("success") else "failed",
            response=json.dumps(r),
        )
        session.add(log)

    from datetime import datetime
    camp.status = "published"
    camp.published_at = datetime.utcnow()
    session.commit()
    return {"success": True, "results": results}


# ─── Telegram Bot Management ──────────────────────────────────────────────────

@app.post("/api/telegram/start")
async def start_telegram_bot(session: Session = Depends(get_session)):
    global _bot_task
    token = get_setting(session, "telegram_bot_token") or ""
    if not token:
        raise HTTPException(400, "Telegram bot token not configured in settings")

    from tgbot.bot import create_bot

    if _bot_task and not _bot_task.done():
        return {"status": "already_running"}

    async def run_bot():
        bot_app = create_bot(token)
        await bot_app.initialize()
        await bot_app.start()
        await bot_app.updater.start_polling()
        # Run until cancelled
        try:
            await asyncio.sleep(float("inf"))
        except asyncio.CancelledError:
            pass
        finally:
            await bot_app.updater.stop()
            await bot_app.stop()
            await bot_app.shutdown()

    _bot_task = asyncio.create_task(run_bot())
    return {"status": "started"}


@app.post("/api/telegram/stop")
async def stop_telegram_bot():
    global _bot_task
    if _bot_task and not _bot_task.done():
        _bot_task.cancel()
        return {"status": "stopped"}
    return {"status": "not_running"}


@app.get("/api/telegram/status")
async def telegram_bot_status():
    if _bot_task and not _bot_task.done():
        return {"status": "running"}
    return {"status": "stopped"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
