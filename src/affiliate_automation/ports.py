"""Contratos de integração para manter o núcleo independente de provedores."""
from __future__ import annotations

from typing import Protocol, Sequence

from .models import (
    ContentDraft,
    DraftReceipt,
    PublicationApproval,
    SearchRequest,
    SignalAssessment,
    SignalBatch,
    TrendCandidate,
)


class TrendSource(Protocol):
    name: str

    def collect(self, request: SearchRequest) -> SignalBatch: ...


class SignalProcessor(Protocol):
    name: str

    def process(self, candidate: TrendCandidate) -> SignalAssessment: ...


class ContentGenerator(Protocol):
    name: str

    def generate(self, candidate: TrendCandidate, assessment: SignalAssessment) -> ContentDraft: ...


class DraftPublisher(Protocol):
    name: str

    def create_draft(
        self, draft: ContentDraft, approval: PublicationApproval
    ) -> DraftReceipt: ...


class AuditSink(Protocol):
    def record(
        self,
        *,
        run_id: str,
        event: str,
        status: str,
        actor: str = "system",
        object_id: str | None = None,
        provider: str | None = None,
        details: dict[str, object] | None = None,
    ) -> None: ...
