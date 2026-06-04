from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import secrets
from typing import Any, Optional
from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"


class CaseInput(BaseModel):
    case_name: str = Field(..., min_length=1, description="案件名")
    customer_name: Optional[str] = Field(default=None, description="顧客名 / 会社名")
    industry_or_profile: Optional[str] = Field(default=None, description="業種 / 属性")
    product_or_service: Optional[str] = Field(default=None, description="商材 / サービス")
    appointment_goal: Optional[str] = Field(default=None, description="初回アポイントの目的")
    current_situation: Optional[str] = Field(default=None, description="顧客の現状")
    customer_issues: Optional[str] = Field(default=None, description="顧客の課題")
    previous_touchpoints: Optional[str] = Field(default=None, description="これまでの接点")
    temperature: Optional[str] = Field(default=None, description="先方の温度感")
    competitors: Optional[str] = Field(default=None, description="競合")
    risks: Optional[str] = Field(default=None, description="懸念 / リスク")
    proposal_direction: Optional[str] = Field(default=None, description="こちらが提案したい方向性")
    must_ask: Optional[str] = Field(default=None, description="必ず聞きたいこと")
    notes: Optional[str] = Field(default=None, description="その他メモ")


class FileLinks(BaseModel):
    word_url: Optional[str] = None
    ppt_url: Optional[str] = None


class CaseSummary(BaseModel):
    proposal_axis: str = ""
    main_risks: list[str] = Field(default_factory=list)
    countermeasures: list[str] = Field(default_factory=list)
    must_questions: list[str] = Field(default_factory=list)
    short_text: str = ""


class JobRecord(BaseModel):
    job_id: str
    status: JobStatus
    case_input: CaseInput
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    output_dir: Optional[str] = None
    word_path: Optional[str] = None
    ppt_path: Optional[str] = None
    file_links: FileLinks = Field(default_factory=FileLinks)
    download_token: str = Field(default_factory=lambda: secrets.token_urlsafe(24))
    summary: CaseSummary = Field(default_factory=CaseSummary)
    error: Optional[str] = None
    logs: list[str] = Field(default_factory=list)

    def public_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "case_name": self.case_input.case_name,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "word_url": self.file_links.word_url,
            "ppt_url": self.file_links.ppt_url,
            "summary": self.summary.model_dump(),
            "error": self.error,
        }
