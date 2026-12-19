from pydantic import BaseModel


class Achievement(BaseModel):
    name: str
    description: str | None
    icon_url: str | None
    unlocked: bool
    hidden: bool
    global_percent: float | None
