from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _SchemaModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SalaryRange(_SchemaModel):
    minimum: float | None = None
    maximum: float | None = None
    currency: str | None = None
    pay_period: str | None = None


class InterviewSignals(_SchemaModel):
    explicit_process: list[str] = Field(default_factory=list)
    technical_assessments: list[str] = Field(default_factory=list)
    competency_values_language: list[str] = Field(default_factory=list)


class JobPosting(_SchemaModel):
    job_title: str | None = None
    company: str | None = None
    location: str | None = None
    remote_status: Literal["remote", "hybrid", "onsite"] | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    experience_level: str | None = None
    education_requirements: list[str] = Field(default_factory=list)
    salary_range: SalaryRange | None = None
    key_responsibilities: list[str] = Field(default_factory=list)
    interview_signals: InterviewSignals = Field(default_factory=InterviewSignals)


class SavedPosting(_SchemaModel):
    source_filename: str
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    extraction_version: int = Field(default=1, ge=1)
    posting: JobPosting


class SkillFrequency(_SchemaModel):
    skill: str
    posting_count: int = Field(ge=0)
    total_postings: int = Field(ge=1)


class MarketTrend(_SchemaModel):
    trend: str
    posting_count: int = Field(ge=0)
    total_postings: int = Field(ge=1)


class ResponsibilityFrequency(_SchemaModel):
    responsibility: str
    posting_count: int = Field(ge=0)
    total_postings: int = Field(ge=1)


class ComparableSalary(_SchemaModel):
    currency: str | None = None
    pay_period: str | None = None
    minimum: float | None = None
    median: float | None = None
    maximum: float | None = None
    postings_with_salary: int = Field(ge=0)
    notes: str | None = None


class MarketAnalysis(_SchemaModel):
    total_postings: int = Field(ge=1)
    common_skills: list[SkillFrequency] = Field(default_factory=list)
    experience_trends: list[MarketTrend] = Field(default_factory=list)
    education_trends: list[MarketTrend] = Field(default_factory=list)
    common_responsibilities: list[ResponsibilityFrequency] = Field(
        default_factory=list
    )
    comparable_salary: ComparableSalary | None = None
    emphasized_competencies: list[SkillFrequency] = Field(default_factory=list)
