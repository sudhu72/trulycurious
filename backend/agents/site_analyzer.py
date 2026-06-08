"""Crawls trulycurious.com and builds a mind map data structure."""
import httpx
import uuid
from bs4 import BeautifulSoup
from typing import Optional
from sqlmodel import Session, select
from models.database import MindMapNode

BASE_URL = "https://trulycurious.com"
CRAWL_PAGES = ["/", "/features/", "/people/", "/about-us/"]


async def fetch_page(url: str) -> Optional[str]:
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            r = await client.get(url, headers={"User-Agent": "TrulyCuriousBot/1.0"})
            return r.text if r.status_code == 200 else None
    except Exception:
        return None


def parse_articles(html: str, section: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    articles = []
    for item in soup.select("article, .post-item, .td-module-container"):
        title_el = item.select_one("h2 a, h3 a, .entry-title a")
        if not title_el:
            continue
        excerpt_el = item.select_one(".td-excerpt, .entry-summary, p")
        articles.append({
            "title": title_el.get_text(strip=True),
            "url": title_el.get("href", ""),
            "excerpt": excerpt_el.get_text(strip=True)[:200] if excerpt_el else "",
            "section": section,
        })
    return articles[:12]  # cap per section


def parse_categories(html: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    cats = set()
    # .newsup-categories: Newsup theme category badge on each article card
    # Fallback: any <a> whose href contains /category/ (works across WP themes)
    for a in soup.select("a.newsup-categories, a[href*='/category/']"):
        text = a.get_text(strip=True)
        if text and not text.isdigit() and 2 < len(text) < 30:
            cats.add(text)
    return sorted(cats)[:10]


async def build_mind_map(session: Session) -> dict:
    # Clear existing nodes
    existing = session.exec(select(MindMapNode)).all()
    for n in existing:
        session.delete(n)
    session.commit()

    nodes = []
    edges = []

    def add_node(label: str, node_type: str, parent_id: Optional[str] = None,
                 url: str = "", summary: str = "") -> str:
        node_id = str(uuid.uuid4())[:8]
        db_node = MindMapNode(
            node_id=node_id, label=label, node_type=node_type,
            parent_id=parent_id, url=url, summary=summary
        )
        session.add(db_node)
        nodes.append({"id": node_id, "label": label, "type": node_type,
                      "url": url, "summary": summary})
        if parent_id:
            edges.append({"source": parent_id, "target": node_id})
        return node_id

    root_id = add_node("Truly Curious", "root", url=BASE_URL,
                       summary="Science & curiosity publication humanizing research")

    section_map = {
        "/": "Home",
        "/features/": "Features",
        "/people/": "People",
    }

    for path, section_label in section_map.items():
        html = await fetch_page(BASE_URL + path)
        if not html:
            continue

        sec_id = add_node(section_label, "category", parent_id=root_id,
                          url=BASE_URL + path)

        articles = parse_articles(html, section_label)
        for art in articles:
            add_node(art["title"], "article", parent_id=sec_id,
                     url=art["url"], summary=art["excerpt"])

        if path == "/":
            cats = parse_categories(html)
            if cats:
                cat_id = add_node("Topics", "category", parent_id=root_id)
                for cat in cats:
                    add_node(cat, "topic", parent_id=cat_id)

    # Marketing angles branch
    mkt_id = add_node("Marketing Angles", "category", parent_id=root_id)
    for angle in ["Science Storytelling", "Researcher Profiles",
                  "Edge of Knowledge", "Accessible Discovery",
                  "Unconventional Studies"]:
        add_node(angle, "topic", parent_id=mkt_id)

    session.commit()
    return {"nodes": nodes, "edges": edges}


def get_mind_map(session: Session) -> dict:
    db_nodes = session.exec(select(MindMapNode)).all()
    nodes = [{"id": n.node_id, "label": n.label, "type": n.node_type,
               "url": n.url or "", "summary": n.summary or ""} for n in db_nodes]
    edges = [{"source": n.parent_id, "target": n.node_id}
             for n in db_nodes if n.parent_id]
    return {"nodes": nodes, "edges": edges}
