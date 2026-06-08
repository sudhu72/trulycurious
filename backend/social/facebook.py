"""Facebook Graph API publisher (Page posts)."""
import httpx
from models.database import get_setting, Session

GRAPH_BASE = "https://graph.facebook.com/v19.0"


async def post_to_page(session: Session, text: str, image_url: str = "",
                       link: str = "") -> dict:
    page_id = get_setting(session, "facebook_page_id") or ""
    token = get_setting(session, "facebook_page_token") or ""
    if not page_id or not token:
        return {"success": False, "error": "Facebook credentials not configured"}

    async with httpx.AsyncClient(timeout=20) as client:
        if image_url:
            # Post with photo
            r = await client.post(
                f"{GRAPH_BASE}/{page_id}/photos",
                params={"access_token": token},
                json={"url": image_url, "caption": text},
            )
        elif link:
            r = await client.post(
                f"{GRAPH_BASE}/{page_id}/feed",
                params={"access_token": token},
                json={"message": text, "link": link},
            )
        else:
            r = await client.post(
                f"{GRAPH_BASE}/{page_id}/feed",
                params={"access_token": token},
                json={"message": text},
            )

        data = r.json()
        if "id" in data:
            post_id = data["id"]
            return {
                "success": True,
                "id": post_id,
                "url": f"https://facebook.com/{post_id}",
            }
        return {"success": False, "error": data.get("error", {}).get("message", str(data))}
