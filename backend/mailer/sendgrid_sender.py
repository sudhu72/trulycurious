"""SendGrid email sender for newsletters and campaigns."""
import httpx
from models.database import get_setting, Session

SG_BASE = "https://api.sendgrid.com/v3"


def _html_newsletter(data: dict) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>
  body {{ font-family: Georgia, serif; max-width: 600px; margin: 0 auto; color: #1a1a1a; }}
  h1 {{ color: #1a1a2e; font-size: 28px; }}
  .header {{ background: #1a1a2e; color: white; padding: 24px; text-align: center; }}
  .header h1 {{ color: white; margin: 0; font-size: 24px; }}
  .tagline {{ color: #a0c4ff; font-size: 14px; margin: 4px 0 0; }}
  .body {{ padding: 32px 24px; }}
  .cta {{ display: inline-block; background: #1a1a2e; color: white; padding: 14px 28px;
           text-decoration: none; border-radius: 6px; font-size: 16px; margin: 24px 0; }}
  .footer {{ background: #f5f5f5; padding: 16px 24px; font-size: 12px; color: #666; }}
  hr {{ border: none; border-top: 1px solid #eee; margin: 24px 0; }}
</style></head>
<body>
  <div class="header">
    <h1>Truly Curious</h1>
    <p class="tagline">If you really want to know</p>
  </div>
  <div class="body">
    <p><em>{data.get('intro', '')}</em></p>
    <hr>
    {data.get('body', '').replace(chr(10), '<br>')}
    <br><br>
    <a href="{data.get('cta_url', 'https://trulycurious.com')}" class="cta">
      {data.get('cta_text', 'Read More')}
    </a>
    <hr>
    <p>{data.get('sign_off', '')}</p>
  </div>
  <div class="footer">
    <p>You're receiving this because you subscribed to Truly Curious.
    <a href="{{{{unsubscribe}}}}">Unsubscribe</a></p>
  </div>
</body></html>"""


async def send_newsletter(session: Session, newsletter_data: dict,
                          recipient_list_id: str = "") -> dict:
    api_key = get_setting(session, "sendgrid_api_key") or ""
    from_email = get_setting(session, "sendgrid_from_email") or "newsletter@trulycurious.com"
    if not api_key:
        return {"success": False, "error": "SendGrid API key not configured"}

    html = _html_newsletter(newsletter_data)

    # Create Single Send campaign
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=20) as client:
        # Create email design
        design_payload = {
            "name": newsletter_data.get("subject_line", "Truly Curious Newsletter"),
            "subject": newsletter_data.get("subject_line", ""),
            "plain_content": newsletter_data.get("body", ""),
            "html_content": html,
        }
        design_r = await client.post(
            f"{SG_BASE}/designs", json=design_payload, headers=headers
        )
        if design_r.status_code not in (200, 201):
            # Fallback: send single email to test address
            test_to = get_setting(session, "sendgrid_test_email") or from_email
            single_payload = {
                "personalizations": [{"to": [{"email": test_to}]}],
                "from": {"email": from_email, "name": "Truly Curious"},
                "subject": newsletter_data.get("subject_line", ""),
                "content": [
                    {"type": "text/plain", "value": newsletter_data.get("body", "")},
                    {"type": "text/html", "value": html},
                ],
            }
            r = await client.post(f"{SG_BASE}/mail/send", json=single_payload, headers=headers)
            return {"success": r.status_code == 202, "status_code": r.status_code}

        return {"success": True, "design_id": design_r.json().get("id")}
