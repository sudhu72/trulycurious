"""Instagram Graph API publisher (Business/Creator accounts via Facebook)."""
import httpx
from models.database import get_setting, Session

GRAPH_BASE = "https://graph.facebook.com/v19.0"


async def post_to_instagram(session: Session, caption: str, image_url: str) -> dict:
    ig_id = get_setting(session, "instagram_account_id") or ""
    token = get_setting(session, "facebook_page_token") or ""
    if not ig_id or not token:
        return {"success": False, "error": "Instagram credentials not configured"}
    if not image_url:
        return {"success": False, "error": "Instagram requires an image"}

    async with httpx.AsyncClient(timeout=30) as client:
        # Step 1: Create media container
        r = await client.post(
            f"{GRAPH_BASE}/{ig_id}/media",
            params={"access_token": token},
            json={"image_url": image_url, "caption": caption},
        )
        data = r.json()
        if "id" not in data:
            return {"success": False, "error": data.get("error", {}).get("message", str(data))}

        container_id = data["id"]

        # Step 2: Publish container
        r2 = await client.post(
            f"{GRAPH_BASE}/{ig_id}/media_publish",
            params={"access_token": token},
            json={"creation_id": container_id},
        )
        data2 = r2.json()
        if "id" in data2:
            return {"success": True, "id": data2["id"]}
        return {"success": False, "error": data2.get("error", {}).get("message", str(data2))}
