from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AuthorEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        description="Author name, or 'Unknown' plus an explanation of what was checked."
    )
    credentials: str = Field(
        description="Author qualifications, affiliations, or a description of what was searched when not found."
    )
    credibility_assessment: str = Field(
        description="Assessment of author credibility and how unknown or uncertain authorship affects the overall assessment."
    )


class PublicationEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        description="Publication or website name, or the domain name if unrecognized."
    )
    reputation: str = Field(
        description="Research findings on the publication's reputation, or what was searched if unknown."
    )
    editorial_process: Literal[
        "peer_reviewed",
        "editor_reviewed",
        "self_published",
        "unknown",
    ] = Field(
        description="The publication's apparent editorial process."
    )


class ContentAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claims_supported_by_evidence: bool = Field(
        description="Whether the main claims are backed by data, citations, or primary sources."
    )
    sources_cited: bool = Field(
        description="Whether the article cites identifiable sources."
    )
    corroborated_by_other_sources: bool = Field(
        description="Whether other credible sources report the same claims."
    )
    contradicted_by_other_sources: bool = Field(
        description="Whether credible sources contradict the claims."
    )
    primary_vs_secondary: Literal[
        "primary_source",
        "secondary_source",
        "tertiary_source",
    ] = Field(
        description="Whether the source is primary, secondary, or tertiary."
    )
    funding_or_sponsorship: str = Field(
        description="Evidence of who funds the publication or research, including whether funding could not be determined."
    )
    date_published: str = Field(
        description="The publication date and whether the content is current for the claims being made."
    )


class CredibilityEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_url: str = Field(
        description="The URL of the source being evaluated."
    )
    source_type: Literal[
        "peer_reviewed_journal",
        "news_organization",
        "government_agency",
        "nonprofit_organization",
        "corporate_blog",
        "personal_blog",
        "social_media",
        "wiki",
        "unknown",
    ] = Field(
        description="The recognized category of the source."
    )
    author: AuthorEvaluation = Field(
        description="Evidence-based evaluation of the author."
    )
    publication: PublicationEvaluation = Field(
        description="Evidence-based evaluation of the publication."
    )
    content_analysis: ContentAnalysis = Field(
        description="Evidence, corroboration, contradiction, and source-quality analysis."
    )
    transparency_score: int = Field(
        ge=1,
        le=5,
        description="A 1-5 rating of transparency regarding authorship, methods, and funding."
    )
    overall_credibility: Literal["high", "medium", "low", "very_low"] = Field(
        description="The overall credibility rating supported by the investigation."
    )
    reasoning: str = Field(
        description="Overall credibility reasoning citing specific evidence from the research."
    )
