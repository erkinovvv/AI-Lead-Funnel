from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, computed_field, field_validator


class LeadStatus(StrEnum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    CLOSED = "closed"


class LeadInput(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    contact: str = Field(min_length=3, max_length=120)
    request: str = Field(min_length=10, max_length=2000)
    budget: str = Field(min_length=1, max_length=80)

    @field_validator("name", "contact", "request", "budget")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class LeadQualification(BaseModel):
    score: int = Field(ge=1, le=10)
    segment: Literal["hot", "warm", "cold"]
    summary: str = Field(min_length=5, max_length=1200)
    next_action: str = Field(min_length=3, max_length=500)


class LeadCreate(BaseModel):
    lead: LeadInput
    qualification: LeadQualification


class LeadRecord(BaseModel):
    id: int
    created_at: datetime
    status: LeadStatus
    lead: LeadInput
    qualification: LeadQualification

    @computed_field
    @property
    def lead_id(self) -> int:
        return self.id

    @computed_field
    @property
    def name(self) -> str:
        return self.lead.name

    @computed_field
    @property
    def contact(self) -> str:
        return self.lead.contact

    @computed_field
    @property
    def request(self) -> str:
        return self.lead.request

    @computed_field
    @property
    def budget(self) -> str:
        return self.lead.budget

    @computed_field
    @property
    def score(self) -> int:
        return self.qualification.score

    @computed_field
    @property
    def segment(self) -> str:
        return self.qualification.segment

    @computed_field
    @property
    def summary(self) -> str:
        return self.qualification.summary

    @computed_field
    @property
    def next_action(self) -> str:
        return self.qualification.next_action


class StatusUpdate(BaseModel):
    status: LeadStatus
