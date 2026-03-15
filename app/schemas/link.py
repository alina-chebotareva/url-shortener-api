from datetime import datetime

from pydantic import BaseModel, AnyUrl


class LinkCreate(BaseModel):
    original_url: AnyUrl
    custom_alias: str | None = None
    expires_at: datetime | None = None


class LinkUpdate(BaseModel):
    original_url: AnyUrl