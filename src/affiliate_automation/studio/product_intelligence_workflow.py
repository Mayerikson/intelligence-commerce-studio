"""Versioned Product Intelligence assessments over persisted Studio products and offers.

All commercial assertions and rubric weights are owner-supplied. Missing or unproven
inputs remain explicit and cannot be inferred from the legacy commercial score.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit

from ..product_intelligence import (
    CriterionObservation,
    Eligibility,
    ProductCandidate,
    ProductEvidence,
    ProductScorer,
    ScoreCriterion,
)
from .store import digest, now


_RISK_FACTORS = {
    "seller_identity": "SELLER_IDENTITY_EVIDENCE_UNKNOWN",
    "fulfillment_shipping": "FULFILLMENT_SHIPPING_EVIDENCE_UNKNOWN",
    "return_policy": "RETURN_POLICY_EVIDENCE_UNKNOWN",
    "product_quality": "PRODUCT_QUALITY_EVIDENCE_UNKNOWN",
    "marketplace_fees": "MARKETPLACE_FEES_EVIDENCE_UNKNOWN",
}


def _risk_review(data: dict, known_ids: set[str]) -> dict:
    """Capture evidence coverage without inventing a numeric risk score."""
    raw = data.get("risk_review")
    if raw is None:
        raw = {}
    if not isinstance(raw, dict) or set(raw) - set(_RISK_FACTORS):
        raise ValueError("risk_review contém fatores inválidos")
    result = {}
    for factor in _RISK_FACTORS:
        item = raw.get(factor, {})
        if not isinstance(item, dict):
            raise ValueError(f"risk_review.{factor} deve ser um objeto")
        if set(item) - {"status", "evidence_ids", "note"}:
            raise ValueError(f"risk_review.{factor} contém campos inválidos")
        status = item.get("status", "unknown")
        if status not in ("documented", "unknown", "not_applicable"):
            raise ValueError(f"risk_review.{factor}.status inválido")
        refs = _refs(
            item.get("evidence_ids", []),
            f"risk_review.{factor}.evidence_ids",
            known_ids,
            required=status == "documented",
        )
        note = item.get("note", "")
        if not isinstance(note, str) or len(note) > 1000:
            raise ValueError(f"risk_review.{factor}.note inválido")
        if status in ("documented", "not_applicable") and not note.strip():
            raise ValueError(f"risk_review.{factor}.note é obrigatório")
        if status != "documented" and refs:
            raise ValueError(f"risk_review.{factor} só pode vincular evidência quando documentado")
        result[factor] = {
            "status": status,
            "evidence_ids": list(refs),
            "note": note.strip(),
        }
    return result


def _risk_review_gaps(risk_review: dict) -> list[str]:
    return [
        gap_code for factor, gap_code in _RISK_FACTORS.items()
        if (risk_review.get(factor) or {}).get("status", "unknown") == "unknown"
    ]


def _audience_fit(data: dict, known_ids: set[str]) -> dict:
    """Capture audience hypotheses only when the operator links source evidence."""
    raw = data.get("audience_fit")
    if raw is None:
        raw = {}
    if not isinstance(raw, dict) or set(raw) - {
        "status", "target_segment", "main_customer_problem", "purchase_context",
        "demo_concept", "differentiation", "evidence_ids", "note",
    }:
        raise ValueError("audience_fit contém campos inválidos")
    status = raw.get("status", "unknown")
    if status not in ("documented", "unknown"):
        raise ValueError("audience_fit.status inválido")
    fields = {}
    for name, limit in (
        ("target_segment", 300), ("main_customer_problem", 500),
        ("purchase_context", 500), ("demo_concept", 500),
        ("differentiation", 500), ("note", 1000),
    ):
        value = raw.get(name, "")
        if not isinstance(value, str) or len(value) > limit:
            raise ValueError(f"audience_fit.{name} inválido")
        fields[name] = value.strip()
    refs = _refs(
        raw.get("evidence_ids", []), "audience_fit.evidence_ids",
        known_ids, required=status == "documented",
    )
    if status == "documented":
        if not fields["target_segment"] or not fields["main_customer_problem"] or not fields["note"]:
            raise ValueError("audience_fit documentado exige segmento, problema e nota")
    elif refs or any(fields.values()):
        raise ValueError("audience_fit UNKNOWN não pode conter hipóteses ou evidências")
    return {"status": status, **fields, "evidence_ids": list(refs)}


def _decimal(value, field: str, *, optional: bool = False) -> Decimal | None:
    if value is None and optional:
        return None
    if type(value) not in (str, int, float, Decimal):
        raise ValueError(f"{field} deve ser número decimal explícito")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field} inválido") from None
    if not result.is_finite():
        raise ValueError(f"{field} deve ser finito")
    return result


def _refs(value, field: str, known: set[str], *, required: bool) -> tuple[str, ...]:
    if not isinstance(value, list) or len(value) > 30:
        raise ValueError(f"{field} deve ser uma lista de referências de evidência")
    if required and not value:
        raise ValueError(f"{field} exige ao menos uma evidência")
    if any(not isinstance(item, str) or item not in known for item in value):
        raise ValueError(f"{field} contém referência de evidência inexistente")
    if len(value) != len(set(value)):
        raise ValueError(f"{field} contém referências duplicadas")
    return tuple(value)


def _evidence_records(product: dict, offer: dict) -> tuple[ProductEvidence, ...]:
    records = []
    for scope, entity in (("product", product), ("offer", offer)):
        for index, item in enumerate(entity.get("evidence") or [], start=1):
            url = item.get("url")
            try:
                parsed = urlsplit(url) if isinstance(url, str) else None
                # Access .port to reject malformed ports and bracketed-host syntax.
                _ = parsed.port if parsed is not None else None
                valid_url = (
                    parsed is not None
                    and parsed.scheme.lower() == "https"
                    and bool(parsed.hostname)
                    and parsed.username is None
                    and parsed.password is None
                    and not parsed.fragment
                )
            except ValueError:
                valid_url = False
            if not valid_url:
                raise ValueError(
                    f"Evidência {scope} {index} não possui URL HTTPS válida"
                )
            source_evidence_id = item.get("evidence_id")
            evidence_id = (
                source_evidence_id
                if isinstance(source_evidence_id, str) and source_evidence_id
                else f"{scope[:1].upper()}-{entity['id']}-{index}"
            )
            records.append(ProductEvidence(
                evidence_id=evidence_id,
                field_name=item.get("field_name", "unclassified"),
                source=parsed.hostname.lower(),
                source_url=url,
                observed_at=item["observed_at"],
                excerpt_or_value=item["fact"],
                limitation=item["limitation"],
            ))
    return tuple(records)


def assess_product_intelligence(studio, data: dict) -> dict:
    """Serialize PI assessment with evidence submission/review for its source."""
    if not isinstance(data, dict):
        raise ValueError("Avaliação deve ser um objeto")
    product_id = data.get("product_id")
    if not isinstance(product_id, str) or not product_id:
        raise ValueError("product_id e offer_id são obrigatórios")
    with studio.store.atomic():
        product = studio.store.get("product", product_id)
        source_id = product.get("commercial_evidence_source_id")
        if source_id:
            studio.store.lock_evidence_source(source_id)
        return _assess_product_intelligence_unlocked(studio, data)


def _assess_product_intelligence_unlocked(studio, data: dict) -> dict:
    """Score an explicit owner-supplied PI rubric and persist its versioned snapshot."""
    if not isinstance(data, dict):
        raise ValueError("Avaliação deve ser um objeto")
    product_id = data.get("product_id")
    offer_id = data.get("offer_id")
    if not isinstance(product_id, str) or not product_id or not isinstance(offer_id, str) or not offer_id:
        raise ValueError("product_id e offer_id são obrigatórios")

    product = studio.store.get("product", product_id)
    offer = studio.store.get("offer", offer_id)
    source_id = product.get("commercial_evidence_source_id")
    if source_id:
        # A prior approval is not a perpetual freshness guarantee. Re-evaluate
        # the source-bound nine-field ledger at every commercial assessment.
        from .product_evidence_ledger import ProductEvidenceLedger
        from .product_evidence_gate import evaluate_source_readiness
        ledger = ProductEvidenceLedger(
            studio.store,
            Path(__file__).with_name("data") / "PRODUCT-EVIDENCE-INTAKE-001.json",
        )
        readiness = evaluate_source_readiness(
            ledger.list_for_source(source_id), expected_source_id=source_id
        )
        if readiness["status"] != "EVIDENCE_COMPLETE":
            raise ValueError(
                "Product Intelligence bloqueado: evidências comerciais incompletas ou vencidas ("
                + "; ".join(readiness["blockers"][:18]) + ")"
            )
    if product.get("status") == "rejected":
        raise ValueError("Produto rejeitado não pode receber shortlist Product Intelligence")
    if offer.get("product_id") != product_id:
        raise ValueError("A oferta não pertence ao produto informado")
    if type(data.get("product_version")) is not int or data["product_version"] != product["version"]:
        raise ValueError("Produto mudou; atualize antes de avaliar")
    if type(data.get("offer_version")) is not int or data["offer_version"] != offer["version"]:
        raise ValueError("Oferta mudou; atualize antes de avaliar")

    evidence = _evidence_records(product, offer)
    evidence_by_id = {item.evidence_id: item for item in evidence}
    known_ids = set(evidence_by_id)

    eligibility_value = data.get("eligibility")
    try:
        eligibility = Eligibility(eligibility_value)
    except (TypeError, ValueError):
        raise ValueError("eligibility deve ser eligible, ineligible ou unknown") from None

    commission = _decimal(offer.get("commission_percent"), "commission_percent", optional=True)
    commission_source = data.get("commission_source")
    commission_refs = _refs(
        data.get("commission_evidence_ids", []), "commission_evidence_ids",
        known_ids, required=commission is not None,
    )
    if commission is not None and (not isinstance(commission_source, str) or not commission_source.strip()):
        raise ValueError("commission_source é obrigatório quando há comissão")
    if commission is None and commission_source is not None:
        raise ValueError("Não informe fonte de comissão quando a comissão é UNKNOWN")

    eligibility_refs = _refs(
        data.get("eligibility_evidence_ids", []), "eligibility_evidence_ids",
        known_ids, required=eligibility is not Eligibility.UNKNOWN,
    )
    media_rights = data.get("media_rights_notes")
    if media_rights is not None and (not isinstance(media_rights, str) or not media_rights.strip()):
        raise ValueError("media_rights_notes inválido")
    media_refs = _refs(
        data.get("media_rights_evidence_ids", []), "media_rights_evidence_ids",
        known_ids, required=media_rights is not None,
    )
    risk_review = _risk_review(data, known_ids)
    risk_gaps = _risk_review_gaps(risk_review)
    audience_fit = _audience_fit(data, known_ids)

    price = _decimal(offer.get("price"), "price_brl", optional=True)
    price_at = data.get("price_observed_at")
    price_refs = _refs(
        data.get("price_evidence_ids", []), "price_evidence_ids",
        known_ids, required=price is not None,
    )
    if price is not None:
        if not isinstance(price_at, str) or not price_at.strip():
            raise ValueError("price_observed_at deve ser informado explicitamente")
        if not any(evidence_by_id[ref].observed_at == price_at for ref in price_refs):
            raise ValueError("price_observed_at deve corresponder à evidência de preço selecionada")
    elif price_at is not None or price_refs:
        raise ValueError("Não informe observação de preço quando o preço é UNKNOWN")

    rating = _decimal(offer.get("rating"), "rating", optional=True)
    review_at = data.get("review_observed_at")
    review_refs = _refs(
        data.get("review_evidence_ids", []), "review_evidence_ids",
        known_ids, required=rating is not None,
    )
    if rating is not None:
        if not isinstance(review_at, str) or not review_at.strip():
            raise ValueError("review_observed_at deve ser informado explicitamente")
        if not any(evidence_by_id[ref].observed_at == review_at for ref in review_refs):
            raise ValueError("review_observed_at deve corresponder à evidência de avaliação selecionada")
    elif review_at is not None or review_refs:
        raise ValueError("Não informe observação de avaliação quando rating é UNKNOWN")

    candidate = ProductCandidate(
        product_id=product_id,
        product_name=product["name"],
        marketplace=offer["marketplace"],
        listing_url=offer["url"],
        seller=offer.get("seller"),
        price_brl=price,
        price_observed_at=price_at,
        rating=rating,
        review_count=offer.get("review_count"),
        review_observed_at=review_at,
        commission_percent=commission,
        commission_source=commission_source,
        eligibility=eligibility,
        media_rights_notes=media_rights,
        risk_notes=tuple(
            f"{factor}: {item['note']}" for factor, item in risk_review.items()
            if item["note"]
        ),
        main_customer_problem=audience_fit["main_customer_problem"] or None,
        demo_concept=audience_fit["demo_concept"] or None,
        differentiation=audience_fit["differentiation"] or None,
        evidence=evidence,
    )

    criteria_data = data.get("criteria")
    if not isinstance(criteria_data, list) or not 1 <= len(criteria_data) <= 10:
        raise ValueError("Informe de 1 a 10 critérios explícitos")
    criteria = []
    observations = []
    for item in criteria_data:
        if not isinstance(item, dict):
            raise ValueError("Cada critério deve ser um objeto")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Nome do critério obrigatório")
        weight = _decimal(item.get("weight"), f"weight:{name}")
        score = _decimal(item.get("score"), f"score:{name}", optional=True)
        refs = _refs(item.get("evidence_ids", []), f"evidence_ids:{name}",
                     known_ids, required=score is not None)
        rationale = item.get("rationale", "")
        if not isinstance(rationale, str) or len(rationale) > 1000:
            raise ValueError(f"rationale:{name} inválido")
        criteria.append(ScoreCriterion(name.strip(), weight))
        observations.append(CriterionObservation(name.strip(), score, refs, rationale))

    threshold = _decimal(data.get("shortlist_threshold"), "shortlist_threshold")
    scorer = ProductScorer(tuple(criteria), shortlist_threshold=threshold)
    result = scorer.assess(candidate, tuple(observations))
    blocking_gates = list(result.blocking_gates)
    decision = result.decision.value
    if offer.get("available") is not True:
        blocking_gates.append(
            "OFFER_NOT_AVAILABLE" if offer.get("available") is False
            else "OFFER_AVAILABILITY_UNKNOWN"
        )
        if decision == "shortlist":
            decision = "hold"

    payload = {
        "product_id": product_id,
        "product_version": product["version"],
        "offer_id": offer_id,
        "offer_version": offer["version"],
        "rubric_version": "owner-supplied-product-intelligence-v1",
        "policy": {
            "criteria": [{"name": item.name, "weight": str(item.weight)} for item in criteria],
            "shortlist_threshold": str(threshold),
        },
        "inputs": {
            "eligibility": eligibility.value,
            "eligibility_evidence_ids": list(eligibility_refs),
            "commission_source": commission_source,
            "commission_evidence_ids": list(commission_refs),
            "media_rights_notes": media_rights,
            "media_rights_evidence_ids": list(media_refs),
            "price_observed_at": price_at,
            "price_evidence_ids": list(price_refs),
            "review_observed_at": review_at,
            "review_evidence_ids": list(review_refs),
            "risk_review": risk_review,
            "risk_review_status": "COMPLETE" if not risk_gaps else "INCOMPLETE",
            "audience_fit": audience_fit,
        },
        "assessment": {
            "score": str(result.score) if result.score is not None else None,
            "coverage": str(result.coverage),
            "missing_criteria": list(result.missing_criteria),
            "blocking_gates": sorted(set(blocking_gates)),
            "decision": decision,
            "observations": [{
                "criterion_name": item.criterion_name,
                "score": str(item.score) if item.score is not None else None,
                "evidence_ids": list(item.evidence_ids),
                "rationale": item.rationale,
            } for item in result.observations],
        },
        "evidence": [{
            "evidence_id": item.evidence_id,
            "field_name": item.field_name,
            "source": item.source,
            "source_url": item.source_url,
            "observed_at": item.observed_at,
            "excerpt_or_value": item.excerpt_or_value,
            "limitation": item.limitation,
        } for item in evidence],
        "requires_owner_approval": True,
        "created_at": now(),
    }
    assessment_id = "PI-" + digest({key: value for key, value in payload.items() if key != "created_at"})[:20]
    try:
        return studio.store.get("product_intelligence_assessment", assessment_id)
    except ValueError:
        return studio.store.put("product_intelligence_assessment", assessment_id, payload)


def approve_product_intelligence(studio, data: dict) -> dict:
    """Approve PI inside one Store transaction, including live evidence revalidation."""
    with studio.store.atomic():
        return _approve_product_intelligence_unlocked(studio, data)


def _approve_product_intelligence_unlocked(studio, data: dict) -> dict:
    """Record an explicit owner approval bound to the current PI assessment snapshot."""
    if not isinstance(data, dict):
        raise ValueError("Aprovação deve ser um objeto")
    assessment_id = data.get("id")
    if not isinstance(assessment_id, str) or not assessment_id:
        raise ValueError("ID da avaliação é obrigatório")
    if len(assessment_id) > 80 or any(not (char.isalnum() or char in "_-") for char in assessment_id):
        raise ValueError("ID da avaliação inválido")
    record = studio.store.get("product_intelligence_assessment", assessment_id)
    if type(data.get("version")) is not int or data["version"] != record["version"]:
        raise ValueError("Avaliação mudou; atualize antes de aprovar")
    if record.get("requires_owner_approval") is not True:
        raise ValueError("Avaliação não exige ou não permite aprovação manual")
    if record.get("approval"):
        raise ValueError("Avaliação Product Intelligence já foi aprovada")
    product = studio.store.get("product", record["product_id"])
    offer = studio.store.get("offer", record["offer_id"])
    source_id = product.get("commercial_evidence_source_id")
    if source_id:
        # Hold the same source lock used by ledger submission/review until the
        # approval transaction commits; this closes the cross-record TOCTOU race.
        studio.store.lock_evidence_source(source_id)
        # Recheck the live ledger at the final owner decision, not only when
        # the assessment was created. A stale assessment cannot authorize approval.
        from .product_evidence_ledger import ProductEvidenceLedger
        from .product_evidence_gate import evaluate_source_readiness
        ledger = ProductEvidenceLedger(
            studio.store,
            Path(__file__).with_name("data") / "PRODUCT-EVIDENCE-INTAKE-001.json",
        )
        readiness = evaluate_source_readiness(
            ledger.list_for_source(source_id), expected_source_id=source_id
        )
        if readiness["status"] != "EVIDENCE_COMPLETE":
            raise ValueError(
                "Aprovação Product Intelligence bloqueada: evidências comerciais incompletas ou vencidas ("
                + "; ".join(readiness["blockers"][:18]) + ")"
            )
    if (product["version"] != record["product_version"]
            or offer["version"] != record["offer_version"]):
        raise ValueError("Produto ou oferta mudou; reavalie antes de aprovar")
    if product.get("status") != "approved":
        raise ValueError("Aprovação humana do produto é obrigatória")
    if (offer.get("available") is not True or not offer.get("affiliate_url")
            or not offer.get("link_validation")):
        raise ValueError("Oferta e link precisam estar validados antes da aprovação")
    assessment = record.get("assessment") or {}
    if assessment.get("decision") != "shortlist" or assessment.get("blocking_gates"):
        raise ValueError("Somente shortlist sem bloqueios pode ser aprovada")
    checks = (
        "evidence_checked", "eligibility_checked", "commission_checked",
        "media_rights_checked", "scoring_checked", "unknowns_acknowledged",
    )
    if not all(data.get(key) is True for key in checks):
        raise ValueError("Todos os itens da revisão humana são obrigatórios")
    note = data.get("owner_note")
    if not isinstance(note, str) or not note.strip() or len(note) > 2000:
        raise ValueError("Nota de aprovação do proprietário é obrigatória")
    record["owner_approved"] = True
    snapshot = {key: value for key, value in record.items()
                if key not in ("id", "version", "approval")}
    record["approval"] = {
        "assessment_hash": digest(snapshot),
        "approved_at": now(),
        "approved_by": "owner",
        "owner_note": note.strip(),
        "checks": {key: True for key in checks},
    }
    return studio.store.put(
        "product_intelligence_assessment", assessment_id, record, record["version"]
    )



def product_intelligence_readiness(studio) -> list[dict]:
    """Summarize per-offer evidence, assessment and approval gaps without guessing."""
    from .product_evidence_gate import evaluate_source_readiness
    from .product_evidence_ledger import ProductEvidenceLedger

    products = studio.store.list("product")
    offers = studio.store.list("offer")
    assessments = list_product_intelligence_assessments(studio)
    by_offer = {}
    for row in assessments:
        by_offer.setdefault(row["offer_id"], []).append(row)

    rows = []
    for product in products:
        source_id = product.get("commercial_evidence_source_id")
        source_blockers = []
        if source_id:
            ledger = ProductEvidenceLedger(
                studio.store,
                Path(__file__).with_name("data") / "PRODUCT-EVIDENCE-INTAKE-001.json",
            )
            with studio.store.atomic():
                studio.store.lock_evidence_source(source_id)
                source_readiness = evaluate_source_readiness(
                    ledger.list_for_source(source_id),
                    expected_source_id=source_id,
                )
            if source_readiness["status"] != "EVIDENCE_COMPLETE":
                source_blockers = [
                    "COMMERCIAL_EVIDENCE:" + blocker
                    for blocker in source_readiness["blockers"]
                ]
        product_offers = [offer for offer in offers if offer.get("product_id") == product["id"]]
        for offer in product_offers:
            offer_assessments = by_offer.get(offer["id"], [])
            latest = offer_assessments[0] if offer_assessments else None
            product_evidence = list(product.get("evidence") or [])
            offer_evidence = list(offer.get("evidence") or [])
            evidence = product_evidence + offer_evidence
            gaps = list(source_blockers)

            if not product.get("category"):
                gaps.append("PRODUCT_CATEGORY_UNKNOWN")
            if not product.get("audience"):
                gaps.append("PRODUCT_AUDIENCE_UNKNOWN")
            if not product_evidence:
                gaps.append("PRODUCT_EVIDENCE_MISSING")
            if not offer_evidence:
                gaps.append("OFFER_EVIDENCE_MISSING")
            if offer.get("price") is None:
                gaps.append("PRICE_UNKNOWN")
            if offer.get("commission_percent") is None:
                gaps.append("COMMISSION_UNKNOWN")
            if offer.get("available") is not True:
                gaps.append("AVAILABILITY_UNKNOWN" if offer.get("available") is None else "OFFER_UNAVAILABLE")
            if offer.get("rating") is None:
                gaps.append("RATING_UNKNOWN")
            if not offer.get("affiliate_url") or not offer.get("link_validation"):
                gaps.append("AFFILIATE_LINK_NOT_VALIDATED")
            if product.get("status") != "approved":
                gaps.append("PRODUCT_OWNER_APPROVAL_REQUIRED")

            if latest is None:
                gaps.append("PI_ASSESSMENT_NOT_CREATED")
            elif latest.get("stale"):
                gaps.append("PI_ASSESSMENT_STALE")
            else:
                inputs = latest.get("inputs") or {}
                if inputs.get("eligibility") != "eligible":
                    gaps.append("AFFILIATE_ELIGIBILITY_NOT_CONFIRMED")
                if not inputs.get("eligibility_evidence_ids"):
                    gaps.append("ELIGIBILITY_EVIDENCE_MISSING")
                if offer.get("commission_percent") is not None and not inputs.get("commission_evidence_ids"):
                    gaps.append("COMMISSION_EVIDENCE_MISSING")
                if not inputs.get("commission_source") and offer.get("commission_percent") is not None:
                    gaps.append("COMMISSION_SOURCE_MISSING")
                if not inputs.get("media_rights_notes"):
                    gaps.append("MEDIA_RIGHTS_UNKNOWN")
                if not inputs.get("media_rights_evidence_ids"):
                    gaps.append("MEDIA_RIGHTS_EVIDENCE_MISSING")
                if offer.get("price") is not None and not inputs.get("price_evidence_ids"):
                    gaps.append("PRICE_EVIDENCE_MISSING")
                if offer.get("rating") is not None and not inputs.get("review_evidence_ids"):
                    gaps.append("REVIEW_EVIDENCE_MISSING")
                risk_review = inputs.get("risk_review") or {}
                gaps.extend(_risk_review_gaps(risk_review))
                audience_fit = inputs.get("audience_fit") or {"status": "unknown"}
                if audience_fit.get("status", "unknown") == "unknown":
                    gaps.append("AUDIENCE_FIT_EVIDENCE_UNKNOWN")
                decision = (latest.get("assessment") or {}).get("decision")
                if decision != "shortlist":
                    gaps.append("PI_DECISION_NOT_SHORTLIST")
                elif not latest.get("approval_current"):
                    gaps.append("PI_OWNER_APPROVAL_REQUIRED")

            observed_values = [item.get("observed_at") for item in evidence if item.get("observed_at")]
            rows.append({
                "product_id": product["id"], "product_name": product["name"],
                "product_version": product["version"], "product_status": product.get("status"),
                "offer_id": offer["id"], "offer_version": offer["version"],
                "marketplace": offer.get("marketplace"),
                "offer_status": "AVAILABLE" if offer.get("available") is True else "UNAVAILABLE" if offer.get("available") is False else "UNKNOWN",
                "evidence_count": len(evidence), "product_evidence_count": len(product_evidence),
                "offer_evidence_count": len(offer_evidence),
                "latest_evidence_observed_at": max(observed_values) if observed_values else None,
                "assessment_count": len(offer_assessments),
                "assessment_id": latest.get("id") if latest else None,
                "assessment_version": latest.get("version") if latest else None,
                "assessment_decision": (latest.get("assessment") or {}).get("decision") if latest else None,
                "assessment_stale": latest.get("stale") if latest else None,
                "approval_current": latest.get("approval_current") if latest else False,
                "risk_review_status": (
                    "NOT_REVIEWED" if latest is None else "STALE" if latest.get("stale")
                    else (latest.get("inputs") or {}).get("risk_review_status", "INCOMPLETE")
                ),
                "risk_review": (latest.get("inputs") or {}).get("risk_review", {}) if latest else {},
                "audience_fit_status": (
                    "NOT_REVIEWED" if latest is None else "STALE" if latest.get("stale")
                    else (latest.get("inputs") or {}).get("audience_fit", {}).get("status", "unknown").upper()
                ),
                "audience_fit": (latest.get("inputs") or {}).get("audience_fit", {}) if latest else {},
                "gaps": sorted(set(gaps)),
                "readiness": "READY_FOR_CONTENT_REVIEW" if not gaps else "ACTION_REQUIRED",
            })
    return sorted(rows, key=lambda row: (len(row["gaps"]), row["product_name"].casefold(), row["marketplace"] or "", row["offer_id"]))



def list_product_intelligence_assessments(studio, product_id: str | None = None) -> list[dict]:
    rows = studio.store.list("product_intelligence_assessment")
    if product_id is not None:
        rows = [row for row in rows if row.get("product_id") == product_id]
    for row in rows:
        try:
            product = studio.store.get("product", row["product_id"])
            offer = studio.store.get("offer", row["offer_id"])
            row["stale"] = (
                product["version"] != row["product_version"]
                or offer["version"] != row["offer_version"]
            )
        except ValueError:
            row["stale"] = True
        approval = row.get("approval")
        snapshot = {key: value for key, value in row.items()
                    if key not in ("id", "version", "approval", "stale", "approval_current")}
        row["approval_current"] = bool(
            not row["stale"] and approval
            and approval.get("assessment_hash") == digest(snapshot)
        )
    return sorted(rows, key=lambda row: (row.get("created_at", ""), row["id"]), reverse=True)
