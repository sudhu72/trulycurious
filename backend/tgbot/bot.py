"""Telegram bot — the primary agent interface for triggering campaigns."""
import asyncio
import json
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)
from sqlmodel import Session
from models.database import engine, get_setting, Campaign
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

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pending approvals: {message_id: campaign_data}
pending: dict[int, dict] = {}


def is_authorized(update: Update) -> bool:
    """Only allow configured Telegram chat IDs."""
    with Session(engine) as session:
        allowed = get_setting(session, "telegram_allowed_chats") or ""
    if not allowed:
        return True  # open if not configured
    allowed_ids = [c.strip() for c in allowed.split(",")]
    return str(update.effective_chat.id) in allowed_ids


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    text = (
        "*Truly Curious Marketing Agent* 🔭\n\n"
        "Commands:\n"
        "/mindmap — Rebuild site mind map\n"
        "/ideas — Generate campaign ideas\n"
        "/post <platform> <topic> — Create social post\n"
        "/newsletter — Generate weekly newsletter\n"
        "/email <article title> — Create email campaign\n"
        "/image <prompt> — Generate image\n"
        "/video <topic> — Generate video script\n"
        "/queue — Show pending campaigns\n"
        "/publish <id> — Publish campaign by ID\n"
        "/help — Show this menu"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_mindmap(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    msg = await update.message.reply_text("⏳ Crawling trulycurious.com and building mind map...")
    with Session(engine) as session:
        data = await build_mind_map(session)
    node_count = len(data["nodes"])
    await msg.edit_text(
        f"✅ Mind map built: *{node_count} nodes*, {len(data['edges'])} connections.\n"
        f"View it in the dashboard at the /mindmap page.",
        parse_mode="Markdown"
    )


async def cmd_ideas(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    msg = await update.message.reply_text("🧠 Generating campaign ideas from mind map...")
    with Session(engine) as session:
        mm = get_mind_map(session)
        ideas = generate_campaign_ideas(session, mm["nodes"])

    text = "*Campaign Ideas:*\n\n"
    for i, idea in enumerate(ideas, 1):
        text += (
            f"*{i}. {idea.get('name', '')}*\n"
            f"   Type: {idea.get('type', '')} | Platform: {idea.get('platform', '')}\n"
            f"   Angle: {idea.get('angle', '')}\n"
            f"   Hook: _{idea.get('hook', '')}_\n\n"
        )
    await msg.edit_text(text, parse_mode="Markdown")


async def cmd_post(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    args = ctx.args or []
    if len(args) < 2:
        await update.message.reply_text("Usage: /post <platform> <topic>\nPlatforms: twitter, instagram, facebook, linkedin")
        return
    platform = args[0].lower()
    topic = " ".join(args[1:])

    msg = await update.message.reply_text(f"✍️ Writing {platform} post about: {topic}...")
    with Session(engine) as session:
        text = generate_social_post(session, topic, platform)
        # Save as draft campaign
        camp = Campaign(
            name=f"{platform.title()} post: {topic[:40]}",
            campaign_type="social_post",
            content_text=text,
            status="draft",
        )
        camp.set_platforms([platform])
        session.add(camp)
        session.commit()
        session.refresh(camp)
        camp_id = camp.id

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Publish Now", callback_data=f"publish:{camp_id}"),
            InlineKeyboardButton("❌ Discard", callback_data=f"discard:{camp_id}"),
        ]
    ])
    sent = await msg.edit_text(
        f"*Draft {platform.title()} Post* (ID: {camp_id})\n\n{text}",
        parse_mode="Markdown",
        reply_markup=keyboard,
    )
    pending[sent.message_id] = {"campaign_id": camp_id, "platform": platform}


async def cmd_newsletter(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    msg = await update.message.reply_text("📰 Generating newsletter...")
    with Session(engine) as session:
        mm = get_mind_map(session)
        articles = [n for n in mm["nodes"] if n.get("type") == "article"][:5]
        nl = generate_newsletter(session, articles)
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
        camp_id = camp.id

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📧 Send Newsletter", callback_data=f"send_nl:{camp_id}"),
            InlineKeyboardButton("❌ Discard", callback_data=f"discard:{camp_id}"),
        ]
    ])
    preview = (
        f"*Newsletter Draft* (ID: {camp_id})\n\n"
        f"*Subject:* {nl.get('subject_line', '')}\n"
        f"*Preview:* {nl.get('preview_text', '')}\n\n"
        f"{nl.get('intro', '')}\n\n_{nl.get('body', '')[:300]}..._"
    )
    await msg.edit_text(preview, parse_mode="Markdown", reply_markup=keyboard)


async def cmd_email(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    args = ctx.args or []
    if not args:
        await update.message.reply_text("Usage: /email <article title>")
        return
    title = " ".join(args)
    msg = await update.message.reply_text(f"📧 Creating email campaign for: {title}...")

    with Session(engine) as session:
        mm = get_mind_map(session)
        article = next(
            (n for n in mm["nodes"] if title.lower() in n.get("label", "").lower()),
            {"label": title, "summary": "", "url": "https://trulycurious.com"}
        )
        ec = generate_email_campaign(
            session, article["label"], article.get("summary", ""), article.get("url", "")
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
        camp_id = camp.id

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📤 Send Campaign", callback_data=f"send_email:{camp_id}"),
            InlineKeyboardButton("❌ Discard", callback_data=f"discard:{camp_id}"),
        ]
    ])
    preview = (
        f"*Email Campaign Draft* (ID: {camp_id})\n\n"
        f"*Subject:* {ec.get('subject_line', '')}\n"
        f"*Headline:* {ec.get('headline', '')}\n\n"
        f"_{ec.get('body', '')[:300]}..._"
    )
    await msg.edit_text(preview, parse_mode="Markdown", reply_markup=keyboard)


async def cmd_image(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    args = ctx.args or []
    if not args:
        await update.message.reply_text("Usage: /image <description>")
        return
    prompt = " ".join(args)
    msg = await update.message.reply_text(f"🎨 Generating image: {prompt}...")
    with Session(engine) as session:
        result = generate_image(session, prompt)
    if "error" in result:
        await msg.edit_text(f"❌ Error: {result['error']}")
        return
    await update.message.reply_photo(
        photo=result["url"],
        caption=f"✅ Generated image\n\nPrompt: _{result.get('revised_prompt', prompt)[:200]}_",
        parse_mode="Markdown"
    )
    await msg.delete()


async def cmd_video(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    args = ctx.args or []
    if not args:
        await update.message.reply_text("Usage: /video <topic>")
        return
    topic = " ".join(args)
    msg = await update.message.reply_text(f"🎬 Generating video script for: {topic}...")
    with Session(engine) as session:
        script = generate_video_script(session, topic)
    text = (
        f"*Video Script: {topic}*\n\n"
        f"*Hook:* {script.get('hook', '')}\n\n"
        f"*Script:*\n{script.get('narration', '')}\n\n"
        f"*Runway Prompt:*\n`{script.get('runway_prompt', '')}`\n\n"
        f"*Platform:* {script.get('platform_notes', '')}\n"
        f"*Tags:* {' '.join(script.get('hashtags', []))}"
    )
    await msg.edit_text(text, parse_mode="Markdown")


async def cmd_queue(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    with Session(engine) as session:
        from sqlmodel import select
        campaigns = session.exec(
            select(Campaign).where(Campaign.status == "draft").order_by(Campaign.created_at.desc()).limit(10)  # type: ignore
        ).all()

    if not campaigns:
        await update.message.reply_text("No pending campaigns in queue.")
        return

    text = "*Pending Campaigns:*\n\n"
    for c in campaigns:
        text += f"*ID {c.id}* — {c.name}\nType: {c.campaign_type} | Platforms: {', '.join(c.get_platforms())}\n\n"
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_publish(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    args = ctx.args or []
    if not args or not args[0].isdigit():
        await update.message.reply_text("Usage: /publish <campaign_id>")
        return
    camp_id = int(args[0])
    await _do_publish(update, camp_id)


async def _do_publish(update: Update, camp_id: int):
    msg = await update.message.reply_text(f"🚀 Publishing campaign {camp_id}...")
    results = []
    with Session(engine) as session:
        from sqlmodel import select
        camp = session.get(Campaign, camp_id)
        if not camp:
            await msg.edit_text(f"❌ Campaign {camp_id} not found.")
            return

        platforms = camp.get_platforms()
        text = camp.content_text or ""

        for platform in platforms:
            if platform == "twitter":
                r = post_tweet(session, text, camp.image_url or "")
            elif platform == "facebook":
                r = await post_to_page(session, text, camp.image_url or "")
            elif platform == "instagram":
                r = await post_to_instagram(session, text, camp.image_url or "")
            elif platform == "linkedin":
                r = await post_to_linkedin(session, text, image_url=camp.image_url or "")
            elif platform == "email":
                try:
                    nl_data = json.loads(text)
                except Exception:
                    nl_data = {"subject_line": camp.name, "body": text}
                r = await send_newsletter(session, nl_data)
            else:
                r = {"success": False, "error": f"Unknown platform: {platform}"}

            results.append(f"*{platform}:* {'✅' if r.get('success') else '❌'} {r.get('url', r.get('error', ''))}")

            from models.database import PublishLog
            log = PublishLog(
                campaign_id=camp_id, platform=platform,
                status="success" if r.get("success") else "failed",
                response=json.dumps(r)
            )
            session.add(log)

        from datetime import datetime
        camp.status = "published"
        camp.published_at = datetime.utcnow()
        session.commit()

    result_text = "\n".join(results)
    await msg.edit_text(
        f"*Campaign {camp_id} Published*\n\n{result_text}",
        parse_mode="Markdown"
    )


async def callback_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data or ""

    if data.startswith("publish:"):
        camp_id = int(data.split(":")[1])
        await query.edit_message_reply_markup(reply_markup=None)
        # Fake update for _do_publish
        class FakeMsg:
            async def reply_text(self, *a, **kw):
                return await query.message.reply_text(*a, **kw)
        class FakeUpdate:
            message = FakeMsg()
        await _do_publish(FakeUpdate(), camp_id)  # type: ignore

    elif data.startswith("send_nl:") or data.startswith("send_email:"):
        camp_id = int(data.split(":")[1])
        await query.edit_message_reply_markup(reply_markup=None)
        with Session(engine) as session:
            camp = session.get(Campaign, camp_id)
            if camp:
                try:
                    nl_data = json.loads(camp.content_text or "{}")
                except Exception:
                    nl_data = {"subject_line": camp.name, "body": camp.content_text or ""}
                r = await send_newsletter(session, nl_data)
                from datetime import datetime
                camp.status = "published"
                camp.published_at = datetime.utcnow()
                session.commit()
        status = "✅ Sent!" if r.get("success") else f"❌ {r.get('error')}"
        await query.message.reply_text(f"Newsletter {camp_id}: {status}")

    elif data.startswith("discard:"):
        camp_id = int(data.split(":")[1])
        with Session(engine) as session:
            camp = session.get(Campaign, camp_id)
            if camp:
                camp.status = "discarded"
                session.commit()
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text(f"🗑️ Campaign {camp_id} discarded.")


def create_bot(token: str) -> Application:
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_start))
    app.add_handler(CommandHandler("mindmap", cmd_mindmap))
    app.add_handler(CommandHandler("ideas", cmd_ideas))
    app.add_handler(CommandHandler("post", cmd_post))
    app.add_handler(CommandHandler("newsletter", cmd_newsletter))
    app.add_handler(CommandHandler("email", cmd_email))
    app.add_handler(CommandHandler("image", cmd_image))
    app.add_handler(CommandHandler("video", cmd_video))
    app.add_handler(CommandHandler("queue", cmd_queue))
    app.add_handler(CommandHandler("publish", cmd_publish))
    app.add_handler(CallbackQueryHandler(callback_handler))
    return app
