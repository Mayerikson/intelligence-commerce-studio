from __future__ import annotations

import io
import json
import logging
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from affiliate_automation.content import TemplateContentGenerator
from affiliate_automation.cli import main as cli_main
from affiliate_automation.connectors.json_file import ImportDataError, JSONFileTrendSource
from affiliate_automation.connectors.openpost import (
    OpenPostConfig,
    OpenPostDraftPublisher,
    OpenPostError,
    UnknownWriteOutcome,
)
from affiliate_automation.models import (
    PublicationApproval,
    SearchRequest,
    SignalAssessment,
    SignalEvidence,
    TrendCandidate,
)
from affiliate_automation.observability import JSONFormatter, JSONLAuditSink, MemoryAuditSink
from affiliate_automation.pipeline import AffiliateAutomation
from affiliate_automation.pipeline import DraftCreatedAuditFailure
from affiliate_automation.signals import SignalRule, WeightedSignalProcessor


NOW = "2026-12-11T12:00:00+00:00"


def candidate(*, signals=None, candidate_id="item-1"):
    return TrendCandidate(
        candidate_id=candidate_id,
        title="Organizador de cozinha",
        marketplace="mercadolivre",
        product_url="https://example.test/products/1",
        collected_at=NOW,
        source="authorized-export",
        signals=tuple(signals or ()),
    )


class FakeSource:
    name = "fake-source"

    def __init__(self, items):
        self.items = tuple(items)

    def collect(self, request):
        from affiliate_automation.models import SignalBatch
        return SignalBatch(self.name, NOW, self.items[:request.limit])


class FakePublisher:
    name = "fake-publisher"

    def __init__(self):
        self.called = False

    def create_draft(self, draft, approval):
        self.called = True
        from affiliate_automation.models import DraftReceipt
        return DraftReceipt(self.name, "pub_123", "draft", "req_123")


class TestSignalProcessing(unittest.TestCase):
    def test_partial_coverage_does_not_turn_missing_signal_into_zero(self):
        item = candidate(signals=[
            SignalEvidence("trend_index", 80, "index", "official-report", NOW),
            SignalEvidence("sales", None, "units", "official-report", NOW),
        ])
        processor = WeightedSignalProcessor([
            SignalRule("trend_index", 1, 0, 100, "index"),
            SignalRule("sales", 3, 0, 100, "units"),
        ])
        result = processor.process(item)
        self.assertEqual(result.priority_score, 80.0)
        self.assertEqual(result.coverage, 0.25)
        self.assertEqual(result.observed_rules, 1)
        self.assertEqual(result.total_rules, 2)
        self.assertIn("não é estimativa de vendas", result.caveat)

    def test_all_unknown_signals_are_unranked(self):
        item = candidate(signals=[SignalEvidence("trend_index", None, "index", "provider", NOW)])
        result = WeightedSignalProcessor([SignalRule("trend_index", 1, 0, 100, "index")]).process(item)
        self.assertIsNone(result.priority_score)
        self.assertEqual(result.coverage, 0.0)

    def test_reverse_rule_and_bounds_are_explicit(self):
        item = candidate(signals=[SignalEvidence("rank", 150, "position", "provider", NOW)])
        result = WeightedSignalProcessor([
            SignalRule("rank", 1, 1, 100, "position", higher_is_better=False)
        ]).process(item)
        self.assertEqual(result.priority_score, 0.0)

    def test_mismatched_unit_is_unknown_not_scored(self):
        item = candidate(signals=[SignalEvidence("trend_index", 72, "cents", "provider", NOW)])
        result = WeightedSignalProcessor([
            SignalRule("trend_index", 1, 0, 100, "index_0_100")
        ]).process(item)
        self.assertIsNone(result.priority_score)
        self.assertEqual(result.coverage, 0.0)

    def test_invalid_http_product_url_is_rejected(self):
        with self.assertRaises(ValueError):
            TrendCandidate("x", "title", "market", "http://example.test/x", NOW, "source")


class TestImportAndContent(unittest.TestCase):
    def test_json_import_filters_and_preserves_provenance(self):
        payload = {
            "provider": "manual-authorized-export",
            "collected_at": NOW,
            "items": [
                {
                    "candidate_id": "organizer-1",
                    "title": "Organizador de cozinha",
                    "marketplace": "mercadolivre",
                    "product_url": "https://example.test/p/1",
                    "signals": [{
                        "name": "trend_index", "value": 72, "unit": "index",
                        "source": "marketplace-report", "observed_at": NOW,
                        "period": "7d", "scope": "query:organizador",
                        "evidence_url": "https://example.test/evidence/1",
                        "limitation": "ranking de busca, não vendas",
                    }],
                },
                {
                    "candidate_id": "cup-1", "title": "Caneca", "marketplace": "amazon",
                    "product_url": "https://example.test/p/2", "signals": [],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as temp:
            source_path = Path(temp) / "trends.json"
            source_path.write_text(json.dumps(payload), encoding="utf-8")
            result = JSONFileTrendSource(source_path).collect(
                SearchRequest(terms=("cozinha",), marketplaces=("mercadolivre",), limit=10)
            )
        self.assertEqual(len(result.candidates), 1)
        signal = result.candidates[0].signals[0]
        self.assertEqual(signal.period, "7d")
        self.assertEqual(signal.limitation, "ranking de busca, não vendas")

    def test_invalid_import_returns_sanitized_error(self):
        with tempfile.TemporaryDirectory() as temp:
            source_path = Path(temp) / "bad.json"
            source_path.write_text("{not-json", encoding="utf-8")
            with self.assertRaisesRegex(ImportDataError, "arquivo JSON inválido"):
                JSONFileTrendSource(source_path).collect(SearchRequest())

    def test_generated_content_is_draft_and_provenance_bound(self):
        item = candidate(signals=[SignalEvidence(
            "trend_index", 70, "index", "provider", NOW,
            evidence_url="https://example.test/evidence/1",
        )])
        assessment = WeightedSignalProcessor([SignalRule("trend_index", 1, 0, 100, "index")]).process(item)
        draft = TemplateContentGenerator().generate(item, assessment)
        self.assertEqual(draft.status, "draft")
        self.assertTrue(draft.requires_human_review)
        self.assertIn("https://example.test/evidence/1", draft.evidence_refs)
        self.assertIn("afiliado", draft.affiliate_disclosure)
        self.assertEqual(len(draft.content_hash), 64)
        self.assertNotIn("mais vendido", draft.source_text.casefold())


class TestCLI(unittest.TestCase):
    def test_cli_imports_authorized_json_and_writes_draft_and_audit(self):
        payload = {
            "provider": "authorized-export",
            "collected_at": NOW,
            "items": [{
                "candidate_id": "organizer-1",
                "title": "Organizador de cozinha",
                "marketplace": "mercadolivre",
                "product_url": "https://example.test/p/1",
                "signals": [{
                    "name": "trend_index", "value": 72, "unit": "index_0_100",
                    "source": "authorized-report", "observed_at": NOW,
                    "evidence_url": "https://example.test/evidence/1",
                }],
            }],
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "trends.json"
            output = root / "out" / "run.json"
            audit = root / "var" / "audit.jsonl"
            source.write_text(json.dumps(payload), encoding="utf-8")
            result = cli_main([
                "run", "--input", str(source), "--term", "cozinha",
                "--marketplace", "mercadolivre", "--output", str(output),
                "--audit-log", str(audit), "--rule", "trend_index:index_0_100:1:0:100",
            ])
            run = json.loads(output.read_text(encoding="utf-8"))
            audit_events = [json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(result, 0)
        self.assertEqual(len(run["items"]), 1)
        self.assertEqual(run["items"][0]["assessment"]["priority_score"], 72.0)
        self.assertEqual(run["items"][0]["content"]["status"], "draft")
        self.assertTrue(run["items"][0]["content"]["requires_human_review"])
        self.assertEqual(audit_events[-1]["event"], "automation.run.completed")

    def test_cli_validation_error_does_not_claim_audit_exists(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            audit = root / "var" / "audit.jsonl"
            stderr = io.StringIO()
            with patch("sys.stderr", stderr):
                result = cli_main([
                    "run", "--input", str(root / "unused.json"), "--rule", "invalid",
                    "--audit-log", str(audit),
                ])
        self.assertEqual(result, 2)
        self.assertIn("verifique argumentos e permissões", stderr.getvalue())
        self.assertNotIn("consulte o log de auditoria", stderr.getvalue())
        self.assertFalse(audit.exists())


class TestPipelineAndApproval(unittest.TestCase):
    def setUp(self):
        self.audit = MemoryAuditSink()
        self.pipeline = AffiliateAutomation(
            trend_source=FakeSource([candidate()]),
            signal_processor=WeightedSignalProcessor([SignalRule("trend_index", 1, 0, 100, "index")]),
            content_generator=TemplateContentGenerator("openpost:ws_1:accounts:none"),
            audit_sink=self.audit,
        )

    def test_run_creates_local_draft_and_audits_it(self):
        run = self.pipeline.run(SearchRequest())
        self.assertEqual(len(run.items), 1)
        self.assertEqual(run.items[0].content.status, "draft")
        self.assertEqual(self.audit.events[-1]["event"], "automation.run.completed")
        self.assertNotIn("source_text", json.dumps(self.audit.events))

    def test_draft_requires_exact_hash_and_destination_approval(self):
        run = self.pipeline.run(SearchRequest())
        item = run.items[0]
        publisher = FakePublisher()
        mismatch = PublicationApproval(
            content_hash="0" * 64,
            destination=item.content.destination,
            approved_by="operator-123",
            approved_at=NOW,
        )
        with self.assertRaises(PermissionError):
            self.pipeline.create_draft(run_id=run.run_id, item=item, publisher=publisher, approval=mismatch)
        self.assertFalse(publisher.called)

    def test_matching_approval_creates_draft_not_publication(self):
        run = self.pipeline.run(SearchRequest())
        item = run.items[0]
        publisher = FakePublisher()
        approval = PublicationApproval(
            content_hash=item.content.content_hash,
            destination=item.content.destination,
            approved_by="operator-123",
            approved_at=NOW,
        )
        receipt = self.pipeline.create_draft(run_id=run.run_id, item=item, publisher=publisher, approval=approval)
        self.assertTrue(publisher.called)
        self.assertEqual(receipt.status, "draft")
        self.assertEqual(self.audit.events[-1]["event"], "distribution.draft.created")

    def test_post_write_audit_failure_exposes_receipt_and_requires_reconciliation(self):
        class FailingAuditSink(MemoryAuditSink):
            def record(self, **kwargs):
                if kwargs.get("event") == "distribution.draft.created":
                    raise OSError("disk full")
                super().record(**kwargs)

        pipeline = AffiliateAutomation(
            trend_source=FakeSource([candidate()]),
            signal_processor=WeightedSignalProcessor([SignalRule("trend_index", 1, 0, 100, "index")]),
            content_generator=TemplateContentGenerator("openpost:ws_1:accounts:none"),
            audit_sink=FailingAuditSink(),
        )
        run = pipeline.run(SearchRequest())
        item = run.items[0]
        approval = PublicationApproval(
            item.content.content_hash, item.content.destination, "operator-123", NOW
        )
        publisher = FakePublisher()
        with self.assertRaises(DraftCreatedAuditFailure) as caught:
            pipeline.create_draft(
                run_id=run.run_id, item=item, publisher=publisher, approval=approval
            )
        self.assertTrue(publisher.called)
        self.assertEqual(caught.exception.receipt.external_id, "pub_123")


class FakeResponse:
    status = 201
    headers = {"X-Request-ID": "req_abc-123"}

    def __init__(self, data):
        self._data = data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self, amount=-1):
        return self._data[:amount]


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.request = None
        self.timeout = None

    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        if self.error:
            raise self.error
        return self.response


class TestOpenPostAdapter(unittest.TestCase):
    def _draft_and_approval(self):
        item = candidate()
        assessment = SignalAssessment(item.candidate_id, 75.0, 1.0, 1, 1, ())
        draft = TemplateContentGenerator("openpost:ws_1:accounts:acc_1").generate(item, assessment)
        approval = PublicationApproval(draft.content_hash, draft.destination, "operator-123", NOW)
        return draft, approval

    def test_creates_only_draft_with_bearer_idempotency_and_scoped_accounts(self):
        config = OpenPostConfig(
            "https://app.openpo.st", "ws_1", "do-not-log-this-token", ("acc_1",), timeout_seconds=3
        )
        publisher = OpenPostDraftPublisher(config)
        fake = FakeOpener(FakeResponse(b'{"id":"pub_1","status":"draft"}'))
        draft, approval = self._draft_and_approval()
        with patch("affiliate_automation.connectors.openpost.urllib.request.build_opener", return_value=fake):
            receipt = publisher.create_draft(draft, approval)
        self.assertEqual(receipt.status, "draft")
        self.assertEqual(receipt.external_id, "pub_1")
        self.assertEqual(fake.request.get_method(), "POST")
        self.assertTrue(fake.request.full_url.endswith("/api/v1/publications"))
        self.assertEqual(fake.request.get_header("Authorization"), "Bearer do-not-log-this-token")
        self.assertTrue(fake.request.get_header("Idempotency-key").startswith("ics-draft-"))
        payload = json.loads(fake.request.data)
        self.assertEqual(payload["social_account_ids"], ["acc_1"])
        self.assertNotIn("publish-now", fake.request.full_url)

    def test_timeout_or_server_error_is_unknown_outcome_without_retry(self):
        config = OpenPostConfig("https://app.openpo.st", "ws_1", "token", ("acc_1",), timeout_seconds=2)
        publisher = OpenPostDraftPublisher(config)
        fake = FakeOpener(error=HTTPError("https://app.openpo.st/api/v1/publications", 503, "error", {}, io.BytesIO(b"secret")))
        draft, approval = self._draft_and_approval()
        with patch("affiliate_automation.connectors.openpost.urllib.request.build_opener", return_value=fake):
            with self.assertRaises(UnknownWriteOutcome) as caught:
                publisher.create_draft(draft, approval)
        self.assertNotIn("secret", str(caught.exception))

    def test_http_408_is_an_unknown_write_outcome(self):
        config = OpenPostConfig("https://app.openpo.st", "ws_1", "token", ("acc_1",))
        publisher = OpenPostDraftPublisher(config)
        fake = FakeOpener(error=HTTPError("https://app.openpo.st/api/v1/publications", 408, "timeout", {}, io.BytesIO(b"")))
        draft, approval = self._draft_and_approval()
        with patch("affiliate_automation.connectors.openpost.urllib.request.build_opener", return_value=fake):
            with self.assertRaises(UnknownWriteOutcome) as caught:
                publisher.create_draft(draft, approval)
        self.assertEqual(caught.exception.status_code, 408)

    def test_non_draft_remote_state_is_not_reported_as_success(self):
        config = OpenPostConfig("https://app.openpo.st", "ws_1", "token", ("acc_1",))
        publisher = OpenPostDraftPublisher(config)
        fake = FakeOpener(FakeResponse(b'{"id":"pub_1","status":"published"}'))
        draft, approval = self._draft_and_approval()
        with patch("affiliate_automation.connectors.openpost.urllib.request.build_opener", return_value=fake):
            with self.assertRaises(UnknownWriteOutcome) as caught:
                publisher.create_draft(draft, approval)
        self.assertEqual(caught.exception.code, "unexpected_remote_state_reconcile")

    def test_config_rejects_non_https_and_credentials_in_url(self):
        for url in ("http://app.openpo.st", "https://user:pass@app.openpo.st"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                OpenPostConfig(url, "ws_1", "token")

    def test_wrong_approval_destination_is_rejected_before_http(self):
        config = OpenPostConfig("https://app.openpo.st", "ws_1", "token", ("acc_1",))
        publisher = OpenPostDraftPublisher(config)
        draft, _approval = self._draft_and_approval()
        wrong = PublicationApproval(draft.content_hash, "openpost:other", "operator", NOW)
        with self.assertRaises(PermissionError):
            publisher.create_draft(draft, wrong)


class TestSafeAuditLog(unittest.TestCase):
    def test_structured_logger_omits_message_and_redacts_bearer(self):
        record = logging.LogRecord(
            "test", logging.INFO, "test.py", 1, "Authorization: Bearer private-value", (), None
        )
        record.event = "Bearer private-value"
        record.run_id = "run-1"
        record.module_name = "test"
        encoded = JSONFormatter().format(record)
        self.assertNotIn("private-value", encoded)
        self.assertNotIn("Authorization", encoded)
        self.assertIn("[REDACTED]", encoded)

    def test_audit_sink_redacts_token_values_and_omits_secret_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "audit.jsonl"
            if os.name == "nt":
                # Windows owner-only rights require a real protected DACL.
                JSONLAuditSink(path).record(run_id="initial", event="test", status="ok")
            else:
                path.write_text("", encoding="utf-8")
                os.chmod(path, 0o644)
            sink = JSONLAuditSink(path)
            sink.record(
                run_id="run-1", event="integration.test", status="success",
                details={"authorization": "Bearer topsecret", "message": "access_token=topsecret"},
            )
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("topsecret", text)
            self.assertNotIn("authorization", text)
            self.assertIn("[REDACTED]", text)
            if os.name == "nt":
                from test_audit_portability import assert_private
                assert_private(self, path)
            else:
                self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
