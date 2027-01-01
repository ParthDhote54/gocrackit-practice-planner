from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

InterviewId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SourceEvidence(Contract):
    kind: Literal["mentor_feedback", "transcript"]
    worksheet: Literal["Feedback", "Fictionalised Transcript"]
    cell: Annotated[str, StringConstraints(pattern=r"^[A-Z]+(?:[2-9]|[1-9][0-9]+)$")]
    line: int | None = Field(default=None, ge=1)
    speaker: Literal["mentor"] = "mentor"
    excerpt: str | None = Field(default=None, min_length=1, max_length=350)

    @model_validator(mode="after")
    def check_locator(self):
        if self.kind == "transcript":
            if self.worksheet != "Fictionalised Transcript" or self.line is None:
                raise ValueError("Transcript evidence requires a source line.")
        elif self.worksheet != "Feedback" or self.line is not None:
            raise ValueError("Written feedback requires a feedback cell.")
        return self


class Competency(Contract):
    label: str
    rating: str | None
    cell: str | None


class Practice(Contract):
    id: str
    version: int = Field(ge=1)
    focus: str
    title: str
    why: str
    minutes: int = Field(ge=1, le=90)
    steps: tuple[str, ...] = Field(min_length=1)
    criteria: tuple[str, ...] = Field(min_length=1)
    evidence: tuple[SourceEvidence, SourceEvidence]

    @model_validator(mode="after")
    def require_both_sources(self):
        if {source.kind for source in self.evidence} != {"mentor_feedback", "transcript"}:
            raise ValueError("Each exercise needs written and transcript evidence.")
        return self


class SessionSummary(Contract):
    id: InterviewId
    label: str


class Session(SessionSummary):
    summary: str | None
    competencies: tuple[Competency, ...]
    practice: Practice | None
    notices: tuple[str, ...] = ()


class Catalog(Contract):
    sessions: tuple[Session, ...]

    @model_validator(mode="after")
    def unique_interviews(self):
        if len({session.id for session in self.sessions}) != len(self.sessions):
            raise ValueError("Interview IDs must be unique.")
        return self
