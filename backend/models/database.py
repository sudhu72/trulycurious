import os
from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field, create_engine, Session
import json

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./trulycurious.db")
engine = create_engine(DATABASE_URL, echo=False)


class APISettings(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    key: str = Field(unique=True, index=True)
    value: str = ""
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class MindMapNode(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    node_id: str = Field(index=True)
    label: str
    node_type: str  # root, category, article, topic
    parent_id: Optional[str] = None
    url: Optional[str] = None
    summary: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Campaign(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    campaign_type: str  # newsletter, social_post, email
    status: str = "draft"  # draft, approved, published
    content_text: Optional[str] = None
    image_url: Optional[str] = None
    video_url: Optional[str] = None
    platforms: str = "[]"  # JSON list of platforms
    scheduled_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    telegram_message_id: Optional[int] = None

    def get_platforms(self) -> list:
        return json.loads(self.platforms)

    def set_platforms(self, platforms: list):
        self.platforms = json.dumps(platforms)


class PublishLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    campaign_id: int = Field(foreign_key="campaign.id")
    platform: str
    status: str  # success, failed
    response: Optional[str] = None
    published_at: datetime = Field(default_factory=datetime.utcnow)


def create_db():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


def get_setting(session: Session, key: str) -> Optional[str]:
    setting = session.query(APISettings).filter(APISettings.key == key).first()
    return setting.value if setting else None


def set_setting(session: Session, key: str, value: str):
    setting = session.query(APISettings).filter(APISettings.key == key).first()
    if setting:
        setting.value = value
        setting.updated_at = datetime.utcnow()
    else:
        setting = APISettings(key=key, value=value)
        session.add(setting)
    session.commit()
