"""LinkedIn API publisher (Organization pages)."""
import httpx
from models.database import get_setting, Session

LI_BASE = "https://api.linkedin.com/v2"


async def post_to_linkedin(session: Session, text: str, image_url: str = "",
                           article_url: str = "") -> dict:
    token = get_setting(session, "linkedin_access_token") or ""
    org_id = get_setting(session, "linkedin_org_id") or ""
    if not token:
        return {"success": False, "error": "LinkedIn token not configured"}

    author = f"urn:li:organization:{org_id}" if org_id else ""
    if not author:
        return {"success": False, "error": "LinkedIn org ID not configured"}

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    share_content: dict = {
        "shareCommentary": {"text": text},
        "shareMediaCategory": "NONE",
    }

    if article_url:
        share_content["shareMediaCategory"] = "ARTICLE"
        share_content["media"] = [
            {
                "status": "READY",
                "originalUrl": article_url,
            }
        ]

    payload = {
        "author": author,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": share_content
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        },
    }

    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(f"{LI_BASE}/ugcPosts", json=payload, headers=headers)
        if r.status_code in (200, 201):
            post_id = r.headers.get("x-restli-id", "")
            return {"success": True, "id": post_id}
        return {"success": False, "error": r.text}
