from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _SchemaModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WorkExperience(_SchemaModel):
    job_title: str
    employer: str | None = None
    dates: str | None = None
    location: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)


class Education(_SchemaModel):
    qualification: str
    institution: str | None = None
    dates: str | None = None
    details: list[str] = Field(default_factory=list)


class CertificationTraining(_SchemaModel):
    name: str
    provider: str | None = None
    date: str | None = None
    status: str | None = None


class Project(_SchemaModel):
    name: str
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)


class ResumeProfile(_SchemaModel):
    full_name: str | None = None
    professional_summary: str | None = None
    skills: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    work_experience: list[WorkExperience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    certifications_training: list[CertificationTraining] = Field(
        default_factory=list
    )
    projects: list[Project] = Field(default_factory=list)
    accomplishments: list[str] = Field(default_factory=list)


class ProbeStrength(_SchemaModel):
    qualification: str
    resume_experience: str
    resume_evidence: list[str] = Field(default_factory=list)
    market_evidence: list[str] = Field(default_factory=list)
    story_prompt: str


class Probe(_SchemaModel):
    topic: str
    category: Literal["Missing skill", "Vague claim", "Unsupported skill"]
    likely_interview_question: str
    resume_evidence: list[str] = Field(default_factory=list)
    market_evidence: list[str] = Field(default_factory=list)
    preparation_strategy: str
    triage_level: Literal["Talking point", "Needs work first"]


class UniqueValue(_SchemaModel):
    experience: str
    differentiator: str
    resume_evidence: list[str] = Field(default_factory=list)


class ProbeMap(_SchemaModel):
    strengths: list[ProbeStrength] = Field(default_factory=list)
    probes: list[Probe] = Field(default_factory=list)
    unique_value: list[UniqueValue] = Field(default_factory=list)
