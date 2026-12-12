"""Orquestração finita do núcleo, sem publicação autônoma."""
from __future__ import annotations

from datetime import datetime, timezone
from time import monotonic
from uuid import uuid4

from .models import (
    AutomationRun,
    DraftReceipt,
    GeneratedItem,
    PublicationApproval,
    SearchRequest,
    utc_now_iso,
)
from .observability import log_event
from .ports import AuditSink, ContentGenerator, DraftPublisher, SignalProcessor, TrendSource


class DraftCreatedAuditFailure(RuntimeError):
    """O provider confirmou o rascunho, mas não foi possível gravar a auditoria."""

    def __init__(self, receipt: DraftReceipt) -> None:
        self.receipt = receipt
        super().__init__(
            "rascunho criado no provider, mas auditoria falhou; não reenvie sem reconciliar o recibo"
        )


class AffiliateAutomation:
    def __init__(
        self,
        *,
        trend_source: TrendSource,
        signal_processor: SignalProcessor,
        content_generator: ContentGenerator,
        audit_sink: AuditSink,
        max_items: int = 50,
    ) -> None:
        if not 1 <= max_items <= 50:
            raise ValueError("max_items deve ficar entre 1 e 50")
        self.trend_source = trend_source
        self.signal_processor = signal_processor
        self.content_generator = content_generator
        self.audit_sink = audit_sink
        self.max_items = max_items

    def run(self, request: SearchRequest) -> AutomationRun:
        run_id = uuid4().hex
        started_at = utc_now_iso()
        started_clock = monotonic()
        self.audit_sink.record(
            run_id=run_id,
            event="automation.run.started",
            status="started",
            provider=self.trend_source.name,
        )
        log_event("automation.run.started", run_id=run_id, module_name="pipeline")
        try:
            batch = self.trend_source.collect(request)
            if len(batch.candidates) > min(request.limit, self.max_items):
                raise ValueError("fonte excedeu o limite de itens configurado")
            self.audit_sink.record(
                run_id=run_id,
                event="trends.collected",
                status="success",
                provider=batch.source,
                details={"candidate_count": len(batch.candidates)},
            )
            generated: list[GeneratedItem] = []
            for candidate in batch.candidates:
                assessment = self.signal_processor.process(candidate)
                content = self.content_generator.generate(candidate, assessment)
                generated.append(GeneratedItem(candidate, assessment, content))
                self.audit_sink.record(
                    run_id=run_id,
                    event="content.generated",
                    status="draft",
                    object_id=content.content_id,
                    provider=self.content_generator.name,
                    details={
                        "candidate_id": candidate.candidate_id,
                        "content_hash": content.content_hash,
                        "evidence_count": len(content.evidence_refs),
                    },
                )
            completed_at = utc_now_iso()
            elapsed = int((monotonic() - started_clock) * 1000)
            self.audit_sink.record(
                run_id=run_id,
                event="automation.run.completed",
                status="success",
                details={"candidate_count": len(generated), "duration_ms": elapsed},
            )
            log_event(
                "automation.run.completed",
                run_id=run_id,
                module_name="pipeline",
                duration_ms=elapsed,
            )
            return AutomationRun(
                run_id=run_id,
                source=batch.source,
                collected_at=batch.collected_at,
                items=tuple(generated),
                started_at=started_at,
                completed_at=completed_at,
            )
        except Exception as exc:
            elapsed = int((monotonic() - started_clock) * 1000)
            safe_code = type(exc).__name__[:64]
            self.audit_sink.record(
                run_id=run_id,
                event="automation.run.failed",
                status="failed",
                provider=self.trend_source.name,
                details={"error_type": safe_code, "duration_ms": elapsed},
            )
            log_event(
                "automation.run.failed",
                run_id=run_id,
                module_name="pipeline",
                status="failed",
                duration_ms=elapsed,
            )
            raise

    def create_draft(
        self,
        *,
        run_id: str,
        item: GeneratedItem,
        publisher: DraftPublisher,
        approval: PublicationApproval,
    ) -> DraftReceipt:
        if not approval.authorizes(item.content):
            self.audit_sink.record(
                run_id=run_id,
                event="distribution.draft.blocked",
                status="blocked",
                actor=approval.approved_by,
                object_id=item.content.content_id,
                provider=publisher.name,
                details={"reason": "approval_mismatch"},
            )
            raise PermissionError("aprovação não corresponde à versão e ao destino do conteúdo")

        self.audit_sink.record(
            run_id=run_id,
            event="distribution.draft.requested",
            status="pending",
            actor=approval.approved_by,
            object_id=item.content.content_id,
            provider=publisher.name,
            details={
                "content_hash": item.content.content_hash,
                "destination": item.content.destination,
                "approved_at": approval.approved_at,
            },
        )
        try:
            receipt = publisher.create_draft(item.content, approval)
        except Exception as exc:
            self.audit_sink.record(
                run_id=run_id,
                event="distribution.draft.failed",
                status="unknown_outcome" if type(exc).__name__ == "UnknownWriteOutcome" else "failed",
                actor=approval.approved_by,
                object_id=item.content.content_id,
                provider=publisher.name,
                details={"error_type": type(exc).__name__[:64]},
            )
            raise
        try:
            self.audit_sink.record(
                run_id=run_id,
                event="distribution.draft.created",
                status=receipt.status,
                actor=approval.approved_by,
                object_id=item.content.content_id,
                provider=receipt.provider,
                details={"external_id": receipt.external_id, "request_id": receipt.request_id},
            )
        except Exception:
            raise DraftCreatedAuditFailure(receipt) from None
        return receipt
