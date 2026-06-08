# Truly Curious — Agentic Marketing Platform

An AI-powered marketing automation platform for [trulycurious.com](https://trulycurious.com) — a science publication that humanises research and showcases the non-linear process of discovery.

The platform crawls the site, builds an interactive mind map and neural map of its content, generates marketing campaigns using Claude and DALL-E, and lets you publish to social networks directly from a Telegram chat.

---

## Features

### Content Intelligence
- **Mind Map** — interactive React Flow canvas showing the site's content hierarchy: sections, articles, topics, and marketing angles
- **Neural Map** — force-directed graph with glowing nodes and animated synaptic particles; clusters emerge organically from content connectivity

### AI Content Generation
- **Social posts** for Twitter/X, Instagram, Facebook, LinkedIn — platform-aware tone and length
- **Weekly newsletters** — subject line, preview text, intro, body, CTA, sign-off
- **Email campaigns** — per-article promotional emails with DALL-E image prompts
- **Image generation** — DALL-E 3 with editorial science-illustration style
- **Video scripts** — short-form scripts (15 / 30 / 60 s) with Runway ML prompts and shot cues

### Telegram Bot
Trigger any agent from a Telegram chat. Generated content is previewed inline with **Publish / Discard** buttons.

| Command | Action |
|---|---|
| `/mindmap` | Crawl trulycurious.com and rebuild the map |
| `/ideas` | AI campaign ideas derived from the mind map |
| `/post <platform> <topic>` | Draft a social post |
| `/newsletter` | Generate a weekly newsletter |
| `/email <article title>` | Create an email campaign |
| `/image <description>` | Generate a DALL-E 3 image |
| `/video <topic>` | Generate a short-form video script |
| `/queue` | List pending draft campaigns |
| `/publish <id>` | Publish a campaign to all its platforms |

### Social Publishing
One-click publishing to **Twitter/X**, **Facebook**, **Instagram**, and **LinkedIn** via their respective APIs. Email newsletters sent via **SendGrid**.

### Settings UI
All API keys managed through the web UI — stored in the local SQLite database, never in source code.

---

## Architecture

```
trulycurious/
├── backend/                     FastAPI application
│   ├── main.py                  REST API + Telegram bot lifecycle
│   ├── agents/
│   │   ├── site_analyzer.py     Crawls trulycurious.com → SQLite mind map
│   │   ├── content_generator.py Claude: posts, newsletters, campaigns, ideas
│   │   └── image_generator.py   DALL-E 3 images + Runway ML video scripts
│   ├── tgbot/bot.py             Telegram bot (python-telegram-bot)
│   ├── social/                  Twitter, Facebook, Instagram, LinkedIn
│   ├── mailer/                  SendGrid HTML newsletter
│   ├── models/database.py       SQLModel / SQLite schema
│   └── Dockerfile               python:3.12-slim-bookworm
│
├── frontend/                    React + TypeScript + Vite
│   ├── src/pages/
│   │   ├── Dashboard.tsx        Stats + AI campaign idea generator
│   │   ├── MindMap.tsx          React Flow interactive canvas
│   │   ├── NeuralMap.tsx        Force-directed graph (react-force-graph-2d)
│   │   ├── Campaigns.tsx        Generate, preview, and publish content
│   │   ├── Telegram.tsx         Bot start/stop + command reference
│   │   └── Settings.tsx         API key management
│   ├── nginx.conf               SPA routing + /api/* reverse proxy
│   └── Dockerfile               node:20-alpine build → nginx:1.27-alpine
│
├── docker-compose.yml           Full stack with volume for DB persistence
└── start.sh                     Local development launcher
```

**AI stack:** Claude (Anthropic) · DALL-E 3 (OpenAI) · Runway ML  
**Social APIs:** Twitter v2 · Facebook Graph v19 · Instagram Graph · LinkedIn UGC  
**Email:** SendGrid  
**Database:** SQLite (persisted in a Docker volume)

---

## Quick Start

### Docker (recommended)

```bash
git clone https://github.com/sudhu72/trulycurious.git
cd trulycurious
docker compose up -d
```

| Service | URL |
|---|---|
| Web app | http://localhost |
| Backend API | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |

Open **Settings** and add your API keys. The database — and all settings — persist in a named Docker volume across restarts.

### Local development

```bash
git clone https://github.com/sudhu72/trulycurious.git
cd trulycurious
./start.sh
```

`start.sh` creates a Python virtualenv, installs all dependencies, and starts both the backend (port 8000) and Vite dev server (port 5173) with hot reload.

---

## API Keys Required

Obtain keys from each provider and paste them into the **Settings** page.

| Key | Provider | Used for |
|---|---|---|
| Anthropic API key | [console.anthropic.com](https://console.anthropic.com) | All text generation |
| OpenAI API key | [platform.openai.com](https://platform.openai.com) | DALL-E 3 image generation |
| Runway API key | [app.runwayml.com](https://app.runwayml.com) | Video generation (optional) |
| Telegram bot token | [@BotFather](https://t.me/BotFather) | Telegram bot |
| Twitter API key / secret / access token / secret | [developer.twitter.com](https://developer.twitter.com) | Tweet publishing |
| Facebook Page ID + Page token | [developers.facebook.com](https://developers.facebook.com) | Facebook posts |
| Instagram account ID | Facebook Graph API | Instagram posts (requires Facebook token) |
| LinkedIn access token + org ID | [linkedin.com/developers](https://www.linkedin.com/developers) | LinkedIn posts |
| SendGrid API key + from email | [sendgrid.com](https://sendgrid.com) | Newsletter delivery |

---

## Telegram Bot Setup

1. Message **@BotFather** on Telegram → `/newbot` → copy the token
2. Paste the token into **Settings → Telegram Bot Token**
3. Go to the **Telegram Bot** page in the app and click **Start Bot**
4. Open your bot on Telegram and send `/start`

To restrict the bot to specific users, paste comma-separated chat IDs into **Settings → Allowed Chat IDs**. Leave blank to allow anyone who knows the bot.

---

## Development

### Backend only

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend only

```bash
cd frontend
npm install
npm run dev      # Vite proxies /api/* to localhost:8000
```

### Rebuild Docker images after code changes

```bash
docker compose up -d --build
```

---

## Environment

The only environment variable the backend reads is `DATABASE_URL`:

```
DATABASE_URL=sqlite:////app/data/trulycurious.db   # Docker default
DATABASE_URL=sqlite:///./trulycurious.db            # Local default
```

All other configuration (API keys) lives in the database and is managed through the Settings UI.

---

## About Truly Curious

[trulycurious.com](https://trulycurious.com) promotes critical thinking and curiosity by humanising scientific research and showcasing the non-linear process of discovery. It follows the SPJ Code of Ethics, sources from high-impact expert-vetted journals, and confirms quotes directly with researchers.
