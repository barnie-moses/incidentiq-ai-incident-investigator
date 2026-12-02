
from datetime import datetime
from pydantic import BaseModel, Field


class LogEvent(BaseModel):
    timestamp: datetime | None = None
    original_timestamp: str | None = None

    node: str | None = None
    component: str | None = None
    level: str | None = None

    pid: int | None = None
    tid: int | None = None

    message: str
    label: str | None = None

    source_file: str
    line_number: int = Field(gt=0)
    raw_log: str

    dataset: str
    parse_status: str = "parsed"
    extra_fields: dict = Field(default_factory=dict)
