from pydantic import BaseModel, Field
from typing import Literal, List, Optional

class CategorySettings(BaseModel):
    enabled: bool = True
    threshold: float = 0.75
    action: Literal["none","warn","mute","ban","delete"] = "warn"

class ModerationSettings(BaseModel):
    spam: CategorySettings = CategorySettings()
    ads: CategorySettings = CategorySettings()
    jobs: CategorySettings = CategorySettings()
    trade: CategorySettings = CategorySettings()
    links: CategorySettings = CategorySettings(enabled=True, action="mute")
    forwards: CategorySettings = CategorySettings(enabled=True, action="delete")
    profanity: CategorySettings = CategorySettings(enabled=True, action="warn")

class CaptchaSettings(BaseModel):
    mode: Literal["off","buttons","math"] = "buttons"
    timeout_sec: int = 120

class WarnLevel(BaseModel):
    level: int
    action: Literal["warn","mute","ban"]
    duration: Optional[int] = None

class WarnSystem(BaseModel):
    decay_days: int = 30
    levels: List[WarnLevel] = Field(default_factory=list)

class RatingSettings(BaseModel):
    enabled: bool = True
    penalty: int = 1
    bonus: int = 1

class VoteBanSettings(BaseModel):
    enabled: bool = True
    threshold_pct: int = 60
    min_votes: int = 5
    duration_sec: int = 86400
    timeout_sec: int = 600

class ChatSettings(BaseModel):
    moderation: ModerationSettings = ModerationSettings()
    captcha: CaptchaSettings = CaptchaSettings()
    warn_system: WarnSystem = WarnSystem()
    rating: RatingSettings = RatingSettings()
    vote_ban: VoteBanSettings = VoteBanSettings()
    subscriptions: dict = {"require_sub": False}
