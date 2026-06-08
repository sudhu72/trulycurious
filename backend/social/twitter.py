"""Twitter/X API v2 publisher."""
import tweepy
from models.database import get_setting, Session


def get_client(session: Session) -> tweepy.Client:
    return tweepy.Client(
        consumer_key=get_setting(session, "twitter_api_key") or "",
        consumer_secret=get_setting(session, "twitter_api_secret") or "",
        access_token=get_setting(session, "twitter_access_token") or "",
        access_token_secret=get_setting(session, "twitter_access_secret") or "",
    )


def post_tweet(session: Session, text: str, image_url: str = "") -> dict:
    try:
        client = get_client(session)
        # Upload media if provided (requires v1.1 auth for media upload)
        media_ids = None
        if image_url:
            auth = tweepy.OAuth1UserHandler(
                get_setting(session, "twitter_api_key"),
                get_setting(session, "twitter_api_secret"),
                get_setting(session, "twitter_access_token"),
                get_setting(session, "twitter_access_secret"),
            )
            api_v1 = tweepy.API(auth)
            import tempfile, requests, os
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
                f.write(requests.get(image_url, timeout=10).content)
                tmp = f.name
            media = api_v1.media_upload(tmp)
            os.unlink(tmp)
            media_ids = [media.media_id]

        resp = client.create_tweet(text=text, media_ids=media_ids)
        tweet_id = resp.data["id"]
        return {
            "success": True,
            "url": f"https://twitter.com/i/web/status/{tweet_id}",
            "id": tweet_id,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
