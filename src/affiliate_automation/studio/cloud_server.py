"""Authenticated, owner-scoped cloud API. TLS must terminate at managed ingress.

Every data route requires a verified OIDC bearer token, a dedicated scope,
and the configured single-owner subject. Campaign intake preserves source
records and never promotes unresolved affiliate links into the product catalog.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .cloud_auth import OIDCVerifier, OwnerOIDCClientConfig
from .runtime_factory import RuntimeConfigurationError
from .composition import build_studio_runtime
from .voice_governance import VoiceRegistry
from .product_evidence_ledger import ProductEvidenceLedger
from .product_evidence_gate import evaluate_source_readiness


class CloudHandler(BaseHTTPRequestHandler):
    server_version = "ICSCloud/1"

    def log_message(self, fmt, *args):
        # Avoid logging tokens, query strings, identities or request payloads.
        return

    def _send(self, status: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Vary", "Authorization")
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, status: int, content: bytes, content_type: str):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self' https:; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self' https:")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        parsed = urlsplit(self.path)
        if parsed.path == "/app":
            # OAuth/OIDC authorization-code callbacks return to this same
            # document with code/state (or error) query parameters.
            try:
                content = (Path(__file__).with_name("web") / "owner.html").read_bytes()
                return self._send_static(200, content, "text/html; charset=utf-8")
            except OSError:
                return self._send(404, {"error": "owner_workspace_unavailable"})
        assets = {"/assets/owner.css": ("owner.css", "text/css; charset=utf-8"),
                  "/assets/owner.js": ("owner.js", "application/javascript; charset=utf-8")}
        if parsed.path in assets and not parsed.query:
            filename, content_type = assets[parsed.path]
            try:
                content = (Path(__file__).with_name("web") / filename).read_bytes()
                return self._send_static(200, content, content_type)
            except OSError:
                return self._send(404, {"error": "asset_not_found"})
        if parsed.path == "/app-config" and not parsed.query:
            try:
                client_config = OwnerOIDCClientConfig.from_environment()
            except RuntimeConfigurationError:
                return self._send(503, {"error": "owner_oidc_client_not_configured"})
            return self._send(200, client_config.public_payload())
        if self.path == "/health":
            return self._send(200, {"status": "ok"})
        if self.path == "/readyz":
            store = getattr(getattr(self.server.runtime, "studio", None), "store", None)
            if getattr(store, "backend", None) != "postgresql":
                return self._send(503, {"status": "not_ready"})
            try:
                store.ping()
            except Exception:
                return self._send(503, {"status": "not_ready"})
            return self._send(200, {"status": "ready"})
        export_prefix = "/api/campaigns/"
        export_suffix = "/export"
        if self.path.startswith(export_prefix) and self.path.endswith(export_suffix):
            campaign_id = self.path[len(export_prefix):-len(export_suffix)]
            if not campaign_id or "/" in campaign_id or len(campaign_id) > 80:
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:campaigns:export" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                archive = self.server.runtime.studio.export(campaign_id)
                return self._send(200, {
                    "campaign_id": campaign_id,
                    "filename": campaign_id + "-approved-package.zip",
                    "content_type": "application/zip",
                    "sha256": hashlib.sha256(archive).hexdigest(),
                    "content_base64": base64.b64encode(archive).decode("ascii"),
                    "publication": "NOT_PUBLISHED",
                })
            except (ValueError, KeyError):
                return self._send(409, {"error": "campaign_not_exportable"})
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if self.path == "/api/dashboard":
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:dashboard:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                rows = self.server.runtime.studio.store.list("result")
                metric_keys = ("clicks", "orders_attributed", "orders_approved", "cancelled",
                               "commission_pending_cents", "commission_approved_cents",
                               "commission_paid_cents")
                totals = {key: 0 for key in metric_keys}
                unknown_counts = {key: 0 for key in metric_keys}
                by_marketplace = {}
                unknown_by_marketplace = {}
                for row in rows:
                    market = row["marketplace"]
                    metrics = row["metrics"]
                    bucket = by_marketplace.setdefault(market, {key: 0 for key in metric_keys})
                    unknown_bucket = unknown_by_marketplace.setdefault(
                        market, {key: 0 for key in metric_keys}
                    )
                    for key in metric_keys:
                        value = metrics.get(key)
                        if value is None:
                            unknown_counts[key] += 1
                            unknown_bucket[key] += 1
                        else:
                            totals[key] += value
                            bucket[key] += value
                # Missing report fields remain UNKNOWN; they are never silently summed as zero.
                for key in metric_keys:
                    if not rows or unknown_counts[key]:
                        totals[key] = None
                    for market, bucket in by_marketplace.items():
                        if unknown_by_marketplace[market][key]:
                            bucket[key] = None
                settlements = self.server.runtime.studio.store.list("commission_settlement")
                settlement_statuses = ("PENDING", "APPROVED", "PAID", "CANCELLED", "REVERSED")
                reconciled = {key: 0 for key in settlement_statuses}
                reconciliation_counts = {key: 0 for key in settlement_statuses}
                for settlement in settlements:
                    status = settlement["status"]
                    reconciled[status] += settlement["amount_cents"]
                    reconciliation_counts[status] += 1
                for status in settlement_statuses:
                    if reconciliation_counts[status] == 0:
                        reconciled[status] = None
                return self._send(200, {
                    "period": "all_imported_reports",
                    "attribution": "reported_only",
                    "reconciliation": {
                        "source": "operator_evidence",
                        "independently_verified": False,
                        "currency": "BRL",
                        "amounts_cents_by_status": reconciled,
                        "observations_by_status": reconciliation_counts,
                        "records": len(settlements),
                    },
                    "independently_verified": False,
                    "totals": totals,
                    "data_status": "REPORTED" if rows else "NO_REPORTS",
                    "unknown_counts": unknown_counts,
                    "by_marketplace": by_marketplace,
                    "unknown_counts_by_marketplace": unknown_by_marketplace,
                    "rows": len(rows),
                    "financial_unit": "BRL_cents",
                    "publication": "DISABLED",
                })
            except Exception:
                return self._send(500, {"error": "internal_error"})
        parsed = urlsplit(self.path)
        if parsed.path == "/api/audit":
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:audit:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                query = parse_qs(parsed.query, strict_parsing=True)
                if set(query) - {"limit", "before_seq"} or any(len(v) != 1 for v in query.values()):
                    return self._send(400, {"error": "invalid_audit_query"})
                try:
                    limit = int(query.get("limit", ["50"])[0])
                    before_seq = int(query["before_seq"][0]) if "before_seq" in query else None
                except ValueError:
                    return self._send(400, {"error": "invalid_audit_query"})
                if not 1 <= limit <= 100 or (before_seq is not None and before_seq < 1):
                    return self._send(400, {"error": "invalid_audit_query"})
                page = self.server.runtime.studio.store.events(limit=limit, before_seq=before_seq)
                has_more = len(page) > limit
                events = page[:limit]
                return self._send(200, {
                    "events": events,
                    "count": len(events),
                    "has_more": has_more,
                    "next_before_seq": events[-1]["seq"] if has_more and events else None,
                })
            except Exception:
                return self._send(500, {"error": "internal_error"})
        evidence_parts = parsed.path.split("/")
        if len(evidence_parts) == 5 and evidence_parts[1:3] == ["api", "product-evidence-intake"] and evidence_parts[4] == "readiness" and not parsed.query:
            source_id = evidence_parts[3]
            if not re.fullmatch(r"(?:ML0[1-4]|AMZ0[1-2])", source_id):
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:product-intelligence:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                ledger = ProductEvidenceLedger(
                    self.server.runtime.studio.store,
                    Path(__file__).with_name("data") / "PRODUCT-EVIDENCE-INTAKE-001.json",
                )
                # Return a consistent readiness snapshot: serialize this read
                # with submissions, human reviews and Product Intelligence writes.
                with self.server.runtime.studio.store.atomic():
                    self.server.runtime.studio.store.lock_evidence_source(source_id)
                    observations = ledger.list_for_source(source_id)
                    readiness = evaluate_source_readiness(
                        observations, expected_source_id=source_id
                    )
                return self._send(200, {
                    "source_id": source_id,
                    "readiness": readiness,
                    "catalog_promotion": False,
                    "approval_granted": False,
                    "source_of_truth": "immutable_owner_reviewed_evidence",
                })
            except KeyError:
                return self._send(404, {"error": "not_found"})
            except RuntimeError:
                return self._send(503, {"error": "product_evidence_intake_unavailable"})
            except Exception:
                return self._send(500, {"error": "product_evidence_readiness_unavailable"})
        if len(evidence_parts) == 5 and evidence_parts[1:3] == ["api", "product-evidence-intake"] and evidence_parts[4] == "evidence" and not parsed.query:
            source_id = evidence_parts[3]
            if not re.fullmatch(r"(?:ML0[1-4]|AMZ0[1-2])", source_id):
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:product-intelligence:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                ledger = ProductEvidenceLedger(
                    self.server.runtime.studio.store,
                    Path(__file__).with_name("data") / "PRODUCT-EVIDENCE-INTAKE-001.json",
                )
                # Keep the observation list on the same consistent snapshot
                # contract as readiness while writes/reviews may be concurrent.
                with self.server.runtime.studio.store.atomic():
                    self.server.runtime.studio.store.lock_evidence_source(source_id)
                    observations = ledger.list_for_source(source_id)
                return self._send(200, {
                    "source_id": source_id,
                    "observations": observations,
                    "count": len(observations),
                    "decision": "EVIDENCE_SUBMITTED_NOT_VERIFIED",
                    "catalog_promotion": False,
                })
            except KeyError:
                return self._send(404, {"error": "not_found"})
            except RuntimeError:
                return self._send(503, {"error": "product_evidence_intake_unavailable"})
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if parsed.path == "/api/product-evidence-intake" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:product-intelligence:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                intake_path = Path(__file__).with_name("data") / "PRODUCT-EVIDENCE-INTAKE-001.json"
                intake = json.loads(intake_path.read_text(encoding="utf-8"))
                return self._send(200, intake)
            except FileNotFoundError:
                return self._send(503, {"error": "product_evidence_intake_unavailable"})
            except (OSError, json.JSONDecodeError):
                return self._send(500, {"error": "internal_error"})
        if parsed.path == "/api/campaign-sources" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:campaigns:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                store = self.server.runtime.studio.store
                manifests = store.list("campaign_import")
                sources = store.list("campaign_product_source")
                schedules = store.list("campaign_schedule_source")
                return self._send(200, {
                    "campaigns": manifests,
                    "product_sources": sources,
                    "schedule_sources": schedules,
                    "catalog_promotions": sum(1 for item in sources if item.get("catalog_product_id")),
                    "identity_unresolved": sum(1 for item in sources if item.get("identity_status") != "VERIFIED"),
                    "source_of_truth": "imported_workbook_records",
                })
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if parsed.path == "/api/products/template":
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:products:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            query = parse_qs(parsed.query)
            template_format = query.get("format", [""])[0]
            try:
                if template_format == "csv" and set(query) == {"format"}:
                    from .csv_import import template_csv
                    filename, content = "ics-products-v1.csv", template_csv()
                elif template_format == "xlsx" and set(query) == {"format"}:
                    from .xlsx_import import template_xlsx
                    filename, content = "ics-products-v1.xlsx", template_xlsx()
                else:
                    return self._send(400, {"error": "invalid_template_format"})
                return self._send(200, {
                    "filename": filename,
                    "content_base64": base64.b64encode(content).decode("ascii"),
                })
            except Exception:
                return self._send(500, {"error": "template_unavailable"})

        if parsed.path == "/api/profitability/evidence-options" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if not {"ics:profitability:read", "ics:research:run"}.issubset(principal.scopes):
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                return self._send(200, {"options": self.server.runtime.studio.conditional_evidence_options()})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        if parsed.path == "/api/marketplace-candidates" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:marketplaces:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                return self._send(200, {"candidates": self.server.runtime.studio.marketplace_candidate_list()})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        if parsed.path == "/api/research/requests" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:research:run" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                rows = self.server.runtime.studio.research_list({"limit": 30})
                return self._send(200, {"requests": rows, "source_of_truth": "versioned_research_store"})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        research_detail = parsed.path.startswith("/api/research/") and parsed.path != "/api/research/requests" and not parsed.query
        if research_detail:
            request_id = parsed.path[len("/api/research/"):]
            if not request_id or "/" in request_id or len(request_id) > 80:
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:research:run" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                result = self.server.runtime.studio.research_detail({"request_id": request_id})
                return self._send(200, {"research": result, "source_of_truth": "versioned_research_store"})
            except ValueError:
                return self._send(404, {"error": "research_not_found"})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        if parsed.path in ("/api/voices", "/api/voice-assignments") and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            required_scope = "ics:voices:read"
            if required_scope not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                registry = VoiceRegistry(self.server.runtime.studio.store)
                if parsed.path == "/api/voice-assignments":
                    items = registry.assignments()
                    return self._send(200, {"items": items, "count": len(items),
                                            "source_of_truth": "versioned_voice_assignment",
                                            "generation": "DISABLED"})
                items = registry.list()
                return self._send(200, {"items": items, "count": len(items),
                                        "source_of_truth": "versioned_voice_registry",
                                        "generation": "DISABLED"})
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if parsed.path.startswith("/api/voices/") and not parsed.query:
            profile_id = parsed.path[len("/api/voices/"):]
            if not profile_id or "/" in profile_id or len(profile_id) > 80:
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:voices:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                profile = VoiceRegistry(self.server.runtime.studio.store).checked(profile_id)
                return self._send(200, {"profile": profile, "generation": "DISABLED"})
            except ValueError:
                return self._send(404, {"error": "voice_profile_not_found"})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        collection_scopes = {
            "/api/content": ("content", "ics:content:read"),
            "/api/content-packages": ("content_package", "ics:content:read"),
            "/api/campaigns": ("campaign", "ics:campaigns:read"),
            "/api/results": ("result", "ics:results:read"),
            "/api/reconciliation": ("commission_settlement", "ics:reconciliation:read"),
            "/api/publications": ("publication", "ics:publications:read"),
            "/api/openpost/drafts": ("openpost_draft", "ics:publications:read"),
        }
        if parsed.path in collection_scopes and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            kind, required_scope = collection_scopes[parsed.path]
            if required_scope not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                items = self.server.runtime.studio.store.list(kind)
                return self._send(200, {
                    "items": items,
                    "count": len(items),
                    "source_of_truth": "versioned_studio_store",
                    "publication": "DISABLED" if kind in ("content", "campaign") else None,
                })
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if parsed.path == "/api/profitability" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:profitability:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                rows = self.server.runtime.studio.store.list("profitability_analysis")
                return self._send(200, {"items": rows, "count": len(rows), "basis": "owner_scenario_estimates"})
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if parsed.path == "/api/product-intelligence/comparison" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:product-intelligence:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                groups = self.server.runtime.studio.product_intelligence_comparison()
                return self._send(200, {
                    "items": groups, "count": len(groups),
                    "source_of_truth": "versioned_catalog_offers",
                    "comparison_policy": "same_product_identity_only_no_profitability_inference",
                })
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if parsed.path == "/api/product-intelligence/readiness" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:product-intelligence:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                rows = self.server.runtime.studio.product_intelligence_readiness()
                return self._send(200, {
                    "items": rows, "count": len(rows),
                    "source_of_truth": "versioned_products_offers_and_assessments",
                    "decision_policy": "readiness_only_no_automatic_score_or_approval",
                })
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if parsed.path == "/api/product-intelligence" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:product-intelligence:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                rows = self.server.runtime.studio.product_intelligence_list()
                return self._send(200, {
                    "items": rows,
                    "count": len(rows),
                    "source_of_truth": "versioned_product_intelligence_assessments",
                })
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if parsed.path in ("/api/products", "/api/offers") and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            resource = "products" if parsed.path == "/api/products" else "offers"
            if f"ics:{resource}:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                rows = self.server.runtime.studio.store.list(resource[:-1] if resource == "offers" else "product")
                return self._send(200, {"items": rows, "count": len(rows),
                                        "source_of_truth": "studio_catalog"})
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if parsed.path == "/api/llm/overview" and not parsed.query:
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                from datetime import date, datetime, timezone
                from ..llm.free_tier import FreeTierPlan
                from ..llm.runtime import OpenAICompatible
                runtime = self.server.runtime
                settings = runtime.studio.settings
                usage = runtime.ledger.provider_usage("ics")
                providers = []
                configured_fingerprints = []
                provider_names = [raw.get("provider") for raw in settings.free_tier_plans]
                duplicate_providers = {
                    name for name in provider_names
                    if provider_names.count(name) > 1
                }
                configured_models = {
                    raw.get("model") for raw in settings.free_tier_plans
                    if isinstance(raw.get("model"), str)
                }
                configured_model = getattr(settings, "model", "")
                model_configuration_valid = (
                    isinstance(configured_model, str)
                    and bool(configured_model)
                    and configured_model in configured_models
                )
                inference_authorized = (
                    getattr(settings, "inference_external_authorized", False) is True
                )
                for raw in settings.free_tier_plans:
                    key_env = raw.get("api_key_env") or (
                        "ICS_OPENROUTER_KEY" if raw.get("provider") == "openrouter" else ""
                    )
                    if isinstance(key_env, str) and re.fullmatch(
                        r"ICS_OPENROUTER(?:_[A-Z0-9_]{1,40})?_KEY", key_env
                    ):
                        credential = os.getenv(key_env, "").strip()
                        if credential:
                            configured_fingerprints.append(
                                hashlib.sha256(credential.encode()).hexdigest()
                            )
                duplicate_fingerprints = {
                    fingerprint for fingerprint in configured_fingerprints
                    if configured_fingerprints.count(fingerprint) > 1
                }
                for raw in settings.free_tier_plans:
                    provider = str(raw.get("provider", "UNKNOWN"))
                    # Missing reconciliation data is unknown, never an implicit zero.
                    consumed = usage.get(provider, {"calls": None, "tokens_est": None})
                    internal_calls = internal_tokens = None
                    age = None
                    # Report the first operational gate before constructing optional
                    # provider adapters. A missing credential or an unavailable
                    # adapter must never mask authorization or unknown quota usage.
                    if not settings.external_enabled:
                        status = "DISABLED"
                    elif not inference_authorized:
                        status = "AUTHORIZATION_REQUIRED"
                    elif provider in duplicate_providers or not model_configuration_valid:
                        status = "INVALID_CONFIGURATION"
                    elif (type(consumed.get("calls")) is not int
                          or consumed.get("tokens_est") is None
                          or type(consumed.get("tokens_est")) is not int):
                        status = "USAGE_UNKNOWN"
                    else:
                        status = "INVALID_CONFIGURATION"
                    try:
                        plan = FreeTierPlan(
                            provider=raw["provider"], model=raw["model"],
                            billing_mode=raw["billing_mode"],
                            verified_on=date.fromisoformat(raw["verified_on"]),
                            evidence_url=raw["evidence_url"],
                            evidence_kind=raw["evidence_kind"],
                            account_region=raw["account_region"],
                            eligibility_verified=raw["eligibility_verified"],
                            max_daily_calls=raw["max_daily_calls"],
                            max_daily_tokens=raw["max_daily_tokens"],
                            reserve_percent=raw.get("reserve_percent", 20),
                            priority=raw.get("priority", 100),
                            paid_fallbacks=raw.get("paid_fallbacks", False),
                        )
                        internal_calls = plan.internal_call_ceiling()
                        internal_tokens = plan.internal_token_ceiling()
                        age = (datetime.now(timezone.utc).date() - plan.verified_on).days
                        adapter_checks_allowed = (
                            status == "INVALID_CONFIGURATION"
                            and settings.external_enabled
                            and inference_authorized
                            and provider not in duplicate_providers
                            and model_configuration_valid
                            and type(consumed.get("calls")) is int
                            and type(consumed.get("tokens_est")) is int
                        )
                        if adapter_checks_allowed:
                            key_env = raw.get(
                                "api_key_env",
                                "ICS_OPENROUTER_KEY" if provider == "openrouter" else "",
                            )
                            credential = os.getenv(key_env, "").strip() if isinstance(key_env, str) else ""
                            fingerprint = hashlib.sha256(credential.encode()).hexdigest() if credential else None
                            if (not isinstance(key_env, str) or not re.fullmatch(
                                r"ICS_OPENROUTER(?:_[A-Z0-9_]{1,40})?_KEY", key_env
                            ) or (fingerprint and fingerprint in duplicate_fingerprints)):
                                raise ValueError("invalid_provider_credential_binding")
                            base_url = raw.get(
                                "base_url",
                                "https://openrouter.ai/api/v1" if provider == "openrouter" else "",
                            )
                            adapter = OpenAICompatible(
                                model=plan.model, api_key=os.getenv(key_env, ""),
                                enabled=settings.external_enabled, base_url=base_url,
                                project="ics", provider_name=provider,
                            )
                            if age < 0 or age > settings.free_tier_max_age_days:
                                status = "STALE_EVIDENCE"
                            elif not adapter.available:
                                status = "CREDENTIAL_MISSING"
                            elif (consumed["calls"] >= internal_calls
                                  or consumed["tokens_est"] >= internal_tokens):
                                status = "QUOTA_EXHAUSTED"
                            else:
                                status = "READY"
                    except Exception:
                        if status not in ("DISABLED", "AUTHORIZATION_REQUIRED", "USAGE_UNKNOWN"):
                            status = "INVALID_CONFIGURATION"
                        age = None
                    providers.append({
                        "provider": provider,
                        "model": raw.get("model"),
                        "status": status,
                        "verified_on": raw.get("verified_on"),
                        "evidence_url": raw.get("evidence_url"),
                        "evidence_kind": raw.get("evidence_kind"),
                        "account_region": raw.get("account_region"),
                        "eligibility_verified": raw.get("eligibility_verified") is True,
                        "max_daily_calls": raw.get("max_daily_calls"),
                        "internal_call_ceiling": internal_calls,
                        "calls_used": consumed.get("calls"),
                        "remaining_calls": (
                            max(0, internal_calls - consumed["calls"])
                            if internal_calls is not None
                            and type(consumed.get("calls")) is int else None
                        ),
                        "max_daily_tokens": raw.get("max_daily_tokens"),
                        "internal_token_ceiling": internal_tokens,
                        "tokens_est_used": consumed.get("tokens_est"),
                        "remaining_tokens": (
                            max(0, internal_tokens - consumed.get("tokens_est", 0))
                            if internal_tokens is not None and type(consumed.get("tokens_est")) is int
                            else None
                        ),
                    })
                tasks = runtime.studio.store.list("llm_deferred_task")
                tasks.sort(key=lambda item: (item.get("created_at", ""), item.get("id", "")), reverse=True)
                tasks = tasks[:50]
                return self._send(200, {
                    "providers": providers,
                    "provider_count": len(providers),
                    "deferred_tasks": tasks,
                    "deferred_count": sum(1 for item in tasks if item.get("status") == "DEFERRED"),
                    "source_of_truth": "verified_free_tier_configuration_and_durable_ledgers",
                    "prompt_storage": "NOT_STORED",
                    "paid_fallback": "DISABLED",
                    "quota_window_hours": 24,
                    "evidence_verification": "OWNER_ATTESTED_NOT_INDEPENDENTLY_VERIFIED",
                })
            except Exception:
                return self._send(500, {"error": "llm_overview_unavailable"})

        if parsed.path == "/api/market-signals":
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:market-intelligence:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            try:
                query = parse_qs(parsed.query, strict_parsing=True) if parsed.query else {}
                if set(query) - {"signal_kind", "limit"} or any(len(v) != 1 for v in query.values()):
                    return self._send(400, {"error": "invalid_market_signal_query"})
                kind = query.get("signal_kind", [None])[0]
                limit = int(query.get("limit", ["100"])[0])
                result = self.server.runtime.studio.market_signal_list({"signal_kind": kind, "limit": limit})
                return self._send(200, {
                    "source_of_truth": "versioned_market_signal_store",
                    "collection_performed": False,
                    "commercial_approval_performed": False,
                    **result,
                })
            except (ValueError, TypeError):
                return self._send(400, {"error": "invalid_market_signal_query"})
            except Exception:
                return self._send(500, {"error": "market_signals_unavailable"})

        if self.path != "/api/state":
            return self._send(404, {"error": "not_found"})
        try:
            principal = self.server.verifier.verify(self.headers.get("Authorization"))
        except Exception:
            return self._send(401, {"error": "unauthorized"})
        if "ics:read" not in principal.scopes:
            return self._send(403, {"error": "insufficient_scope"})
        owner_subject = self.server.owner_subject
        if not owner_subject or principal.subject != owner_subject:
            return self._send(403, {"error": "owner_access_required"})
        try:
            state = self.server.runtime.studio.state()
            return self._send(200, {"principal": principal.subject, "state": state})
        except Exception:
            return self._send(500, {"error": "internal_error"})

    def do_POST(self):
        if self.path == "/api/products/demand-review":
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if not {"ics:products:read", "ics:research:run"} <= set(principal.scopes):
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._send(415, {"error": "application_json_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._send(400, {"error": "invalid_content_length"})
            if length < 2 or length > 8192:
                return self._send(413 if length > 65536 else 400, {"error": "invalid_body_size"})
            try:
                payload = json.loads(self.rfile.read(length))
                result = self.server.runtime.studio.offer_demand_review(payload)
                return self._send(200, {"review": result})
            except (ValueError, KeyError, TypeError):
                return self._send(400, {"error": "invalid_request"})
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if self.path == "/api/profitability/conditional":
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:profitability:read" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._send(415, {"error": "application_json_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._send(400, {"error": "invalid_content_length"})
            if length < 2 or length > 65536:
                return self._send(413 if length > 65536 else 400, {"error": "invalid_body_size"})
            try:
                payload = json.loads(self.rfile.read(length))
                result = self.server.runtime.studio.conditional_profitability(payload)
                return self._send(200, {"analysis": result})
            except (ValueError, KeyError, TypeError):
                return self._send(400, {"error": "invalid_request"})
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if self.path == "/api/marketplace-candidates":
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:marketplaces:write" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._send(415, {"error": "application_json_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._send(400, {"error": "invalid_content_length"})
            if length < 2 or length > 4096:
                return self._send(413 if length > 4096 else 400, {"error": "invalid_body_size"})
            try:
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict) or payload.pop("confirm", None) is not True:
                    return self._send(400, {"error": "explicit_confirmation_required"})
                result = self.server.runtime.studio.marketplace_candidate_register(payload)
                return self._send(201, {"candidate": result, "activation": "NOT_GRANTED"})
            except (ValueError, KeyError, TypeError):
                return self._send(400, {"error": "invalid_marketplace_candidate"})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        evidence_path = urlsplit(self.path)
        evidence_parts = evidence_path.path.split("/")
        if (
            len(evidence_parts) == 7
            and evidence_parts[1:3] == ["api", "product-evidence-intake"]
            and evidence_parts[4] == "evidence"
            and evidence_parts[6] == "review"
        ):
            source_id, evidence_id = evidence_parts[3], evidence_parts[5]
            if evidence_path.query or not re.fullmatch(r"(?:ML0[1-4]|AMZ0[1-2])", source_id):
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:product-intelligence:approve" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._send(415, {"error": "application_json_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._send(400, {"error": "invalid_content_length"})
            if length < 2 or length > 4096:
                return self._send(413 if length > 4096 else 400, {"error": "invalid_body_size"})
            try:
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    return self._send(400, {"error": "json_object_required"})
                ledger = ProductEvidenceLedger(
                    self.server.runtime.studio.store,
                    Path(__file__).with_name("data") / "PRODUCT-EVIDENCE-INTAKE-001.json",
                )
                review, idempotent = ledger.review(
                    source_id, evidence_id, payload, actor_subject=principal.subject
                )
                return self._send(200 if idempotent else 201, {
                    "review": review,
                    "idempotent": idempotent,
                    "verification": review["decision"],
                    "catalog_promotion": False,
                })
            except json.JSONDecodeError:
                return self._send(400, {"error": "invalid_json"})
            except KeyError:
                return self._send(404, {"error": "not_found"})
            except ValueError as exc:
                error = str(exc)
                status = 409 if error in (
                    "evidence_revision_conflict", "stale_evidence_cannot_be_verified",
                    "future_evidence_cannot_be_verified",
                    "conflicting_evidence_cannot_be_verified", "evidence_review_immutable",
                ) else 400
                return self._send(status, {"error": error if re.fullmatch(r"[a-z_]{1,64}", error) else "invalid_evidence_review"})
            except RuntimeError:
                return self._send(503, {"error": "product_evidence_intake_unavailable"})
            except Exception:
                return self._send(500, {"error": "internal_error"})
        if len(evidence_parts) == 5 and evidence_parts[1:3] == ["api", "product-evidence-intake"] and evidence_parts[4] == "evidence":
            source_id = evidence_parts[3]
            if evidence_path.query or not re.fullmatch(r"(?:ML0[1-4]|AMZ0[1-2])", source_id):
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:product-intelligence:write" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._send(415, {"error": "application_json_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._send(400, {"error": "invalid_content_length"})
            if length < 2 or length > 8192:
                return self._send(413 if length > 8192 else 400, {"error": "invalid_body_size"})
            idempotency_key = self.headers.get("Idempotency-Key", "")
            expected_sha = self.headers.get("If-Match", "").strip().strip('"')
            try:
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    return self._send(400, {"error": "json_object_required"})
                ledger = ProductEvidenceLedger(
                    self.server.runtime.studio.store,
                    Path(__file__).with_name("data") / "PRODUCT-EVIDENCE-INTAKE-001.json",
                )
                record, idempotent = ledger.submit(
                    source_id, payload,
                    idempotency_key=idempotency_key,
                    actor_subject=principal.subject,
                    expected_intake_sha256=expected_sha,
                )
                return self._send(200 if idempotent else 201, {
                    "evidence": record,
                    "idempotent": idempotent,
                    "verification": "SUBMITTED_UNVERIFIED",
                    "catalog_promotion": False,
                })
            except json.JSONDecodeError:
                return self._send(400, {"error": "invalid_json"})
            except KeyError:
                return self._send(404, {"error": "not_found"})
            except ValueError as exc:
                error = str(exc)
                status = 409 if error in ("intake_version_conflict", "idempotency_key_conflict") else 400
                return self._send(status, {"error": error if re.fullmatch(r"[a-z_]{1,64}", error) else "invalid_evidence"})
            except RuntimeError:
                return self._send(503, {"error": "product_evidence_intake_unavailable"})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        voice_parts = self.path.split("/")
        if self.path == "/api/voices" or (
            len(voice_parts) == 5 and voice_parts[1:3] == ["api", "voices"]
            and voice_parts[3] and voice_parts[4] in (
                "evaluation", "rights", "model-provenance", "data-processing",
                "approve", "activate", "revoke"
            )
        ) or self.path == "/api/voice-assignments":
            action = "register" if self.path == "/api/voices" else (
                "assign" if self.path == "/api/voice-assignments" else voice_parts[4]
            )
            profile_id = voice_parts[3] if action not in ("register", "assign") else None
            required_scope = {
                "register": "ics:voices:write", "evaluation": "ics:voices:evaluate",
                "rights": "ics:voices:write", "model-provenance": "ics:voices:write",
                "data-processing": "ics:voices:write", "approve": "ics:voices:approve",
                "activate": "ics:voices:activate", "revoke": "ics:voices:approve",
                "assign": "ics:voices:activate",
            }[action]
            if profile_id and (not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", profile_id)):
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if required_scope not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._send(415, {"error": "application_json_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._send(400, {"error": "invalid_content_length"})
            if length < 2 or length > 32768:
                return self._send(413 if length > 32768 else 400, {"error": "invalid_body_size"})
            try:
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    return self._send(400, {"error": "json_object_required"})
                registry = VoiceRegistry(self.server.runtime.studio.store)
                if action == "register":
                    result = registry.register(payload)
                elif action == "evaluation":
                    result = registry.record_evaluation(profile_id, payload)
                elif action == "rights":
                    if set(payload) != {"evidence_ref", "reviewer", "confirmed"}:
                        return self._send(400, {"error": "invalid_voice_rights"})
                    result = registry.record_rights(profile_id, **payload)
                elif action == "model-provenance":
                    expected = {"model_sha256", "config_sha256", "source_ref", "license_evidence_ref", "reviewer", "commercial_use_confirmed"}
                    if set(payload) != expected:
                        return self._send(400, {"error": "invalid_voice_model_provenance"})
                    result = registry.record_model_provenance(profile_id, **payload)
                elif action == "data-processing":
                    if set(payload) != {"service_tier", "accepted_by", "accepted"}:
                        return self._send(400, {"error": "invalid_voice_data_processing"})
                    result = registry.acknowledge_data_processing(profile_id, **payload)
                elif action == "approve":
                    if payload != {"confirm": True}:
                        return self._send(400, {"error": "explicit_voice_approval_required"})
                    result = registry.approve(profile_id, owner_authorized=True)
                elif action == "activate":
                    if payload != {"confirm": True}:
                        return self._send(400, {"error": "explicit_voice_activation_required"})
                    result = registry.activate(profile_id, owner_authorized=True)
                elif action == "revoke":
                    if set(payload) != {"reason", "confirm"} or payload.get("confirm") is not True:
                        return self._send(400, {"error": "explicit_voice_revocation_required"})
                    result = registry.revoke(profile_id, owner_authorized=True, reason=payload["reason"])
                else:
                    if set(payload) != {"role", "profile_id", "confirm"}:
                        return self._send(400, {"error": "invalid_voice_assignment"})
                    result = registry.assign(payload["role"], payload["profile_id"],
                                              owner_authorized=True, confirm=payload["confirm"])
                return self._send(201 if action == "register" else 200, {
                    "profile" if action != "assign" else "assignment": result,
                    "generation": "DISABLED", "provider_dispatch": "NOT_PERFORMED",
                    "publication": "DISABLED",
                })
            except ValueError as exc:
                error = str(exc)
                status = 404 if error in ("voice_profile_not_found", "Registro não encontrado") else 409 if "already_exists" in error else 400
                return self._send(status, {"error": error[:120]})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        allowed_paths = ("/api/products", "/api/products/import", "/api/offers", "/api/profitability", "/api/research", "/api/research/requests", "/api/content", "/api/content-packages", "/api/campaigns", "/api/results", "/api/reconciliation", "/api/publications", "/api/openpost/drafts", "/api/campaign-import", "/api/product-intelligence", "/api/market-feeds/import")
        research_parts = self.path.split("/")
        research_action = None
        research_request_id = None
        if self.path == "/api/research/requests":
            research_action = "request"
        elif len(research_parts) == 4 and research_parts[1:3] == ["api", "research"] and research_parts[3] and "/" not in research_parts[3]:
            research_action = "detail"
            research_request_id = research_parts[3]
        elif len(research_parts) == 5 and research_parts[1:3] == ["api", "research"] and research_parts[3] and research_parts[4] in ("run", "material", "review", "reject", "promote"):
            research_action = research_parts[4]
            research_request_id = research_parts[3]
        campaign_approval = self.path.startswith("/api/campaigns/") and self.path.endswith("/approve")
        product_approval = self.path.startswith("/api/products/") and self.path.endswith("/approve")
        evidence_candidate = (len(self.path.split("/")) == 5 and self.path.split("/")[1:3] == ["api", "product-evidence-intake"] and self.path.split("/")[3] and self.path.split("/")[4] == "candidate")
        pi_approval = self.path.startswith("/api/product-intelligence/") and self.path.endswith("/approve")
        openpost_retry = (self.path.startswith("/api/openpost/drafts/") and self.path.endswith("/retry"))
        market_feed_import = self.path == "/api/market-feeds/import"
        if product_approval:
            product_id = self.path[len("/api/products/"):-len("/approve")]
            if not product_id or "/" in product_id or len(product_id) > 80:
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:products:approve" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._send(415, {"error": "application_json_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._send(400, {"error": "invalid_content_length"})
            if length < 2 or length > 32768:
                return self._send(413 if length > 32768 else 400, {"error": "invalid_body_size"})
            try:
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    return self._send(400, {"error": "json_object_required"})
                payload["id"] = product_id
                result = self.server.runtime.studio.approve_product(payload)
                return self._send(200, {"product": result, "approval": "owner_evidence_bound"})
            except (ValueError, KeyError, TypeError):
                return self._send(400, {"error": "invalid_product_approval"})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        if pi_approval:
            assessment_id = self.path[len("/api/product-intelligence/"):-len("/approve")]
            if not assessment_id or "/" in assessment_id or len(assessment_id) > 80:
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:product-intelligence:approve" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._send(415, {"error": "application_json_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._send(400, {"error": "invalid_content_length"})
            if length < 2 or length > 32768:
                return self._send(413 if length > 32768 else 400, {"error": "invalid_body_size"})
            try:
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    return self._send(400, {"error": "json_object_required"})
                payload["id"] = assessment_id
                result = self.server.runtime.studio.approve_product_intelligence(payload)
                return self._send(200, {"assessment": result})
            except (ValueError, KeyError, TypeError):
                return self._send(400, {"error": "invalid_request"})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        content_approval = self.path.startswith("/api/content/") and self.path.endswith("/approve")
        package_approval = self.path.startswith("/api/content-packages/") and self.path.endswith("/approve")
        source_verify = self.path.startswith("/api/campaign-sources/") and self.path.endswith("/verify")
        source_candidate = self.path.startswith("/api/campaign-sources/") and self.path.endswith("/candidate")
        if self.path not in allowed_paths and research_action not in ("request", "run", "material", "review", "reject", "promote") and not campaign_approval and not product_approval and not evidence_candidate and not content_approval and not package_approval and not source_verify and not source_candidate and not openpost_retry and not market_feed_import:
            return self._send(404, {"error": "not_found"})
        try:
            principal = self.server.verifier.verify(self.headers.get("Authorization"))
        except Exception:
            return self._send(401, {"error": "unauthorized"})
        if research_action in ("request", "run", "material", "review", "reject", "promote"):
            required_scope = "ics:research:run"
        elif campaign_approval:
            required_scope = "ics:campaigns:approve"
        elif product_approval:
            required_scope = "ics:products:approve"
        elif evidence_candidate:
            required_scope = "ics:products:write"
        elif content_approval or package_approval:
            required_scope = "ics:content:approve"
        elif source_verify:
            required_scope = "ics:campaigns:verify"
        elif source_candidate:
            required_scope = "ics:products:write"
        elif market_feed_import:
            required_scope = "ics:market-intelligence:import"
        elif openpost_retry or self.path == "/api/openpost/drafts":
            required_scope = "ics:publications:write"
        else:
            required_scope = {
                "/api/products": "ics:products:write",
                "/api/products/import": "ics:products:write",
                "/api/offers": "ics:offers:write",
                "/api/profitability": "ics:profitability:write",
                "/api/research": "ics:research:run",
                "/api/content": "ics:content:generate",
                "/api/content-packages": "ics:content:generate",
                "/api/campaigns": "ics:campaigns:write",
                "/api/results": "ics:results:import",
                "/api/reconciliation": "ics:reconciliation:write",
                "/api/publications": "ics:publications:write",
                "/api/campaign-import": "ics:campaigns:import",
                "/api/product-intelligence": "ics:product-intelligence:write",
            }[self.path]
        if required_scope not in principal.scopes:
            return self._send(403, {"error": "insufficient_scope"})
        if not self.server.owner_subject or principal.subject != self.server.owner_subject:
            return self._send(403, {"error": "owner_access_required"})
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            return self._send(415, {"error": "application_json_required"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._send(400, {"error": "invalid_content_length"})
        max_body = 1_400_000 if market_feed_import else (2_800_000 if self.path in ("/api/campaign-import", "/api/products/import") or research_action == "material" else 32768)
        if length < 2 or length > max_body:
            return self._send(413 if length > max_body else 400, {"error": "invalid_body_size"})
        try:
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                return self._send(400, {"error": "json_object_required"})
            if evidence_candidate:
                source_id = self.path.split("/")[3]
                if not re.fullmatch(r"(?:ML0[1-4]|AMZ0[1-2])", source_id):
                    return self._send(404, {"error": "not_found"})
                if set(payload) != {"name", "category", "audience", "confirm"}:
                    return self._send(400, {"error": "invalid_evidence_candidate_schema"})
                result = self.server.runtime.studio.create_product_from_evidence_source({
                    "source_id": source_id,
                    "name": payload.get("name"),
                    "category": payload.get("category"),
                    "audience": payload.get("audience"),
                    "confirm": payload.get("confirm"),
                })
                return self._send(201, {
                    "candidate": result,
                    "approval": "NOT_GRANTED",
                    "catalog_promotion": False,
                })
            if market_feed_import:
                allowed_fields = {"feeds", "feed_url", "content_base64", "observed_at", "confirm"}
                if set(payload) != allowed_fields or payload.get("confirm") is not True:
                    return self._send(400, {"error": "explicit_market_feed_confirmation_required"})
                encoded = payload.get("content_base64")
                if not isinstance(encoded, str):
                    return self._send(400, {"error": "invalid_market_feed_payload"})
                try:
                    raw_feed = base64.b64decode(encoded, validate=True)
                except (ValueError, TypeError):
                    return self._send(400, {"error": "invalid_market_feed_payload"})
                if not raw_feed or len(raw_feed) > 1_000_000:
                    return self._send(413, {"error": "market_feed_payload_size_limit"})
                result = self.server.runtime.studio.market_feed_import({
                    "feeds": payload.get("feeds"),
                    "feed_url": payload.get("feed_url"),
                    "payload": raw_feed,
                    "observed_at": payload.get("observed_at"),
                    "owner_authorized": True,
                })
                return self._send(200 if result.get("inserted_count") == 0 else 201, {
                    "market_feed_import": result,
                    "approval": "UNVERIFIED",
                    "product_promotion": "NOT_PERFORMED",
                    "network_request_performed": False,
                })
            if research_action == "request":
                result = self.server.runtime.studio.research_brief(payload)
                return self._send(201, {"research": result})
            if research_action == "run":
                payload["request_id"] = research_request_id
                result = self.server.runtime.studio.research_run(payload)
                return self._send(200, {"research": result})
            if research_action == "material":
                payload["request_id"] = research_request_id
                result = self.server.runtime.studio.research_material(payload)
                return self._send(201, {"research": result, "mode": "AUTHORIZED_IMPORT"})
            if research_action == "review":
                result = self.server.runtime.studio.research_review(payload)
                return self._send(200, {"research": result})
            if research_action == "reject":
                result = self.server.runtime.studio.research_reject(payload)
                return self._send(200, {"research": result})
            if research_action == "promote":
                payload["approved"] = payload.get("approved") is True
                result = self.server.runtime.studio.research_promote(payload)
                return self._send(201, {"promotion": result, "approval": "OWNER_APPROVED"})
            if self.path == "/api/products/import":
                filename = payload.get("filename")
                encoded = payload.get("content_base64")
                confirm = payload.get("confirm", False)
                if (not isinstance(filename, str) or len(filename) > 255
                        or filename != filename.strip() or "/" in filename or "\\" in filename
                        or not isinstance(encoded, str) or type(confirm) is not bool):
                    return self._send(400, {"error": "invalid_product_import"})
                try:
                    raw_file = base64.b64decode(encoded, validate=True)
                except (ValueError, TypeError):
                    return self._send(400, {"error": "invalid_product_import"})
                if not raw_file or len(raw_file) > 2_000_000:
                    return self._send(413, {"error": "invalid_product_import_size"})
                try:
                    if filename.lower().endswith(".csv"):
                        from .csv_import import parse_products_csv
                        rows = parse_products_csv(raw_file)
                    elif filename.lower().endswith(".xlsx"):
                        from .xlsx_import import parse_products_xlsx
                        rows = parse_products_xlsx(raw_file)
                    else:
                        return self._send(400, {"error": "unsupported_product_import_format"})
                    preview = [{
                        "id": row["id"], "name": row["name"], "category": row["category"],
                        "audience": row["audience"], "evidence_count": len(row.get("evidence") or []),
                        "status": "candidate",
                    } for row in rows]
                    if not confirm:
                        return self._send(200, {
                            "persisted": False, "requires_confirmation": True,
                            "filename": filename, "count": len(rows), "items": preview,
                        })
                    result = self.server.runtime.studio.import_products({"rows": rows})
                    return self._send(201, {
                        "persisted": True, "approval": "NOT_APPROVED",
                        "imported": result["imported"], "products": preview,
                    })
                except (ValueError, KeyError, TypeError) as exc:
                    return self._send(400, {"error": "invalid_product_import", "detail": str(exc)})
                except Exception:
                    return self._send(500, {"error": "product_import_failed"})
            if source_verify or source_candidate:
                suffix = "/verify" if source_verify else "/candidate"
                source_id = self.path[len("/api/campaign-sources/"):-len(suffix)]
                if not source_id or "/" in source_id or len(source_id) > 80:
                    return self._send(404, {"error": "not_found"})
                payload["source_record_id"] = source_id
                if source_verify:
                    result = self.server.runtime.studio.verify_campaign_product_source(payload)
                    return self._send(200, {"campaign_source": result, "catalog_product_created": False})
                result = self.server.runtime.studio.create_candidate_from_campaign_source(payload)
                return self._send(201, {"candidate": result, "approved": False})
            if self.path == "/api/campaign-import":
                filename = payload.get("filename")
                encoded = payload.get("content_base64")
                if filename != "ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx" or not isinstance(encoded, str):
                    return self._send(400, {"error": "invalid_campaign_workbook"})
                try:
                    workbook = base64.b64decode(encoded, validate=True)
                except (ValueError, TypeError):
                    return self._send(400, {"error": "invalid_campaign_workbook"})
                if not workbook or len(workbook) > 2_000_000:
                    return self._send(413, {"error": "invalid_campaign_workbook_size"})
                result = self.server.runtime.studio.import_campaign_workbook(workbook)
                return self._send(200 if result.get("idempotent") else 201, {
                    "campaign_import": result,
                    "catalog_promotions": 0,
                    "identity_resolution": "MANUAL_EVIDENCE_REQUIRED",
                })
            if self.path == "/api/product-intelligence":
                result = self.server.runtime.studio.product_intelligence_assess(payload)
                return self._send(201, {
                    "assessment": result,
                    "decision": result.get("assessment", {}).get("decision"),
                    "publication": "DISABLED",
                })
            if self.path == "/api/products":
                if payload.get("status", "candidate") == "approved":
                    return self._send(403, {"error": "explicit_product_approval_required"})
                result = self.server.runtime.studio.product(payload)
                return self._send(201, {"product": result})
            if self.path == "/api/offers":
                result = self.server.runtime.studio.offer(payload)
                return self._send(201, {"offer": result})
            if self.path == "/api/profitability":
                result = self.server.runtime.studio.profitability(payload)
                return self._send(201, {"analysis": result, "basis": "owner_scenario_estimates"})
            if self.path == "/api/research":
                result = self.server.runtime.studio.research(payload)
                return self._send(201, {"research": result})
            if self.path == "/api/content":
                result = self.server.runtime.studio.generate(payload)
                return self._send(201, {"content": result, "publication": "DISABLED"})
            if self.path == "/api/content-packages":
                result = self.server.runtime.studio.generate_content_package(payload)
                return self._send(201, {"content_package": result, "publication": "DISABLED"})
            if self.path == "/api/results":
                result = self.server.runtime.studio.results(payload)
                return self._send(200, {"results": result, "attribution": "reported_only"})
            if self.path == "/api/reconciliation":
                result = self.server.runtime.studio.reconcile_commission(payload)
                return self._send(201, {"reconciliation": result, "verification": "operator_evidence_only"})
            if self.path == "/api/publications":
                result = self.server.runtime.studio.publication(payload)
                return self._send(201, {"publication_record": result, "publication": "HUMAN_REPORTED"})
            if self.path == "/api/openpost/drafts":
                result = self.server.runtime.studio.create_openpost_draft(payload)
                return self._send(201, {"draft": result, "publication": "DRAFT_ONLY", "publish_invoked": False})
            if openpost_retry:
                draft_id = self.path[len("/api/openpost/drafts/"):-len("/retry")]
                if not draft_id or "/" in draft_id or len(draft_id) > 80:
                    return self._send(404, {"error": "not_found"})
                result = self.server.runtime.studio.retry_openpost_draft(draft_id, payload)
                return self._send(200, {"draft": result, "publication": "DRAFT_ONLY", "publish_invoked": False})
            if campaign_approval:
                campaign_id = self.path[len("/api/campaigns/"):-len("/approve")]
                if not campaign_id or "/" in campaign_id or len(campaign_id) > 80:
                    return self._send(404, {"error": "not_found"})
                payload["id"] = campaign_id
                result = self.server.runtime.studio.approve_campaign(payload)
                return self._send(200, {"campaign": result, "publication": "DISABLED"})
            if content_approval:
                content_id = self.path[len("/api/content/"):-len("/approve")]
                if not content_id or "/" in content_id or len(content_id) > 80:
                    return self._send(404, {"error": "not_found"})
                payload["id"] = content_id
                result = self.server.runtime.studio.approve_content(payload)
                return self._send(200, {"content": result, "publication": "DISABLED"})
            if package_approval:
                package_id = self.path[len("/api/content-packages/"):-len("/approve")]
                if not package_id or "/" in package_id or len(package_id) > 80:
                    return self._send(404, {"error": "not_found"})
                payload["id"] = package_id
                result = self.server.runtime.studio.approve_content_package(payload)
                return self._send(200, {"content_package": result, "publication": "DISABLED"})
            result = self.server.runtime.studio.campaign(payload)
            return self._send(201, {"campaign": result, "publication": "DISABLED"})
        except (ValueError, KeyError, TypeError):
            return self._send(400, {"error": "invalid_request"})
        except Exception:
            return self._send(500, {"error": "internal_error"})

    def do_PUT(self):
        content_prefix = "/api/content/"
        if self.path.startswith(content_prefix) and not self.path.endswith("/approve"):
            content_id = self.path[len(content_prefix):]
            if not content_id or "/" in content_id or len(content_id) > 80:
                return self._send(404, {"error": "not_found"})
            try:
                principal = self.server.verifier.verify(self.headers.get("Authorization"))
            except Exception:
                return self._send(401, {"error": "unauthorized"})
            if "ics:content:write" not in principal.scopes:
                return self._send(403, {"error": "insufficient_scope"})
            if not self.server.owner_subject or principal.subject != self.server.owner_subject:
                return self._send(403, {"error": "owner_access_required"})
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                return self._send(415, {"error": "application_json_required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._send(400, {"error": "invalid_content_length"})
            if length < 2 or length > 32768:
                return self._send(413 if length > 32768 else 400, {"error": "invalid_body_size"})
            try:
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    return self._send(400, {"error": "json_object_required"})
                current = self.server.runtime.studio.store.get("content", content_id)
                approval_state = "INVALIDATED" if current.get("approval") else "NOT_APPROVED"
                payload["id"] = content_id
                result = self.server.runtime.studio.edit_content(payload)
                return self._send(200, {
                    "content": result,
                    "approval": approval_state,
                    "publication": "DISABLED",
                })
            except (ValueError, KeyError, TypeError):
                return self._send(400, {"error": "invalid_content_edit"})
            except Exception:
                return self._send(500, {"error": "internal_error"})

        prefix = "/api/offers/"
        if not self.path.startswith(prefix) or not self.path.endswith("/link"):
            return self._send(404, {"error": "not_found"})
        offer_id = self.path[len(prefix):-len("/link")]
        if not offer_id or "/" in offer_id or len(offer_id) > 80:
            return self._send(404, {"error": "not_found"})
        try:
            principal = self.server.verifier.verify(self.headers.get("Authorization"))
        except Exception:
            return self._send(401, {"error": "unauthorized"})
        if "ics:offers:write" not in principal.scopes:
            return self._send(403, {"error": "insufficient_scope"})
        if not self.server.owner_subject or principal.subject != self.server.owner_subject:
            return self._send(403, {"error": "owner_access_required"})
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            return self._send(415, {"error": "application_json_required"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._send(400, {"error": "invalid_content_length"})
        if length < 2 or length > 32768:
            return self._send(413 if length > 32768 else 400, {"error": "invalid_body_size"})
        try:
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                return self._send(400, {"error": "json_object_required"})
            payload["offer_id"] = offer_id
            result = self.server.runtime.studio.link(payload)
            return self._send(200, {"offer": result})
        except (ValueError, KeyError, TypeError):
            return self._send(400, {"error": "invalid_offer_link"})
        except Exception:
            return self._send(500, {"error": "internal_error"})

    def do_DELETE(self):
        return self._send(405, {"error": "method_not_allowed"})


def create_server(runtime, verifier, host: str, port: int):
    if host not in ("127.0.0.1", "0.0.0.0"):
        raise ValueError("unsupported_cloud_bind_address")
    http = ThreadingHTTPServer((host, port), CloudHandler)
    http.runtime = runtime
    http.verifier = verifier
    http.owner_subject = os.environ.get("ICS_CLOUD_OWNER_SUBJECT", "").strip()
    http.daemon_threads = True
    return http


def main(argv=None):
    parser = argparse.ArgumentParser(description="ICS authenticated cloud read API")
    parser.add_argument("--host", default=os.environ.get("ICS_CLOUD_BIND", ""))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")))
    args = parser.parse_args(argv)
    if os.environ.get("ICS_RUNTIME_MODE", "").strip().lower() != "cloud":
        parser.error("ICS_RUNTIME_MODE=cloud is required")
    if not args.host:
        parser.error("ICS_CLOUD_BIND must be explicitly set by the hosting environment")
    try:
        # Validate API token verification first, then the complete browser
        # client contract; both checks happen before opening PostgreSQL.
        verifier = OIDCVerifier.from_environment()
        OwnerOIDCClientConfig.from_environment()
    except RuntimeConfigurationError as exc:
        parser.error(str(exc))
    if not os.environ.get("ICS_CLOUD_OWNER_SUBJECT", "").strip():
        parser.error("ICS_CLOUD_OWNER_SUBJECT must be configured; multi-user mode is not enabled")
    runtime = build_studio_runtime(oidc_verifier=verifier)
    http = create_server(runtime, verifier, args.host, args.port)
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        http.server_close()
        runtime.close()


if __name__ == "__main__":
    main()
