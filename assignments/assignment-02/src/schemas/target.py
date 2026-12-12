from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _SchemaModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ResearchSource(_SchemaModel):
    url: str
    publisher: str
    source_type: Literal[
        "Official company source",
        "Third-party source",
        "Unclear",
    ]
    published_date: str | None = None


class ResearchFinding(_SchemaModel):
    topic: Literal[
        "Company business",
        "Recent news",
        "Company culture",
        "Interview process",
    ]
    summary: str
    sources: list[ResearchSource] = Field(default_factory=list)
    uncertainty: str


class TargetResearchReport(_SchemaModel):
    status: Literal["complete", "partial", "unavailable"]
    findings: list[ResearchFinding] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)
    message: str | None = None
