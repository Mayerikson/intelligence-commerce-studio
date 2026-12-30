"""Read-only commercial summary: what was reported, by whom, and what was received.

Reports are never added when they may describe the same sales, and synthetic rows
never reach a total. Nothing here proves attribution or a bank deposit.
"""
from __future__ import annotations

import re
from calendar import monthrange
from datetime import date, datetime, timezone

METRICS = ("clicks", "orders_attributed", "orders_approved", "cancelled",
           "commission_pending_cents", "commission_approved_cents", "commission_paid_cents")
DATA_CLASSES = ("REPORTED", "SYNTHETIC")
# PAID is what the program says it paid; RECEIVED is the owner confirming the money arrived.
SETTLEMENT_STATUSES = ("PENDING", "APPROVED", "PAID", "RECEIVED", "CANCELLED", "REVERSED")
SETTLEMENT_TRANSITIONS = {
    "PENDING": {"APPROVED", "PAID", "CANCELLED"},
    "APPROVED": {"PAID", "CANCELLED", "REVERSED"},
    "PAID": {"RECEIVED", "REVERSED"},
    "RECEIVED": {"REVERSED"},
    "CANCELLED": set(),
    "REVERSED": set(),
}


def moment(value):
    """A comparable instant; a timestamp without offset is read as UTC."""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def period_range(value):
    """First and last day of YYYY-MM, YYYY-MM-DD or YYYY-MM-DD/YYYY-MM-DD; None when unclear."""
    try:
        if re.fullmatch(r"\d{4}-\d{2}", value):
            year, month = int(value[:4]), int(value[5:])
            return date(year, month, 1), date(year, month, monthrange(year, month)[1])
        days = [date.fromisoformat(part) for part in value.split("/")]
    except (TypeError, ValueError):
        return None
    return (days[0], days[-1]) if len(days) <= 2 and days[0] <= days[-1] else None


def _report(row):
    return row["marketplace"], row.get("report_id")


def _current(rows):
    """Rows of reports that no other report replaced, and the first report of each chain."""
    parent = {_report(row): (row["marketplace"], row["replaces_report_id"])
              for row in rows if row.get("replaces_report_id")}
    replaced = set(parent.values())

    def root(report):
        while report in parent:
            report = parent[report]
        return report
    return [row for row in rows if _report(row) not in replaced], root


def _overlapping(rows):
    """Marketplaces where two different reports may cover the same days."""
    periods = {}
    for row in rows:
        periods.setdefault(row["marketplace"], {}).setdefault(row.get("report_id"), []).append(
            period_range(row.get("period")))
    found = set()
    for market, reports in periods.items():
        spans = [(min(s for s, _ in p), max(e for _, e in p)) if all(p) else None
                 for p in reports.values()]
        if len(spans) > 1 and (None in spans or any(
                later[0] <= earlier[1] for earlier, later in zip(sorted(spans), sorted(spans)[1:]))):
            found.add(market)
    return found


def _add(rows, blocked=False):
    unknown = {key: sum(row["metrics"].get(key) is None for row in rows) for key in METRICS}
    # Missing fields and possibly repeated reports stay UNKNOWN; they never become a number.
    totals = {key: None if blocked or not rows or unknown[key]
              else sum(row["metrics"][key] for row in rows) for key in METRICS}
    return totals, unknown


def _settlements(store, rows, root):
    results = {row["id"]: row for row in rows if "id" in row}
    current = {row["id"] for row in _current(rows)[0] if "id" in row}
    chosen, synthetic = {}, 0
    for position, item in enumerate(store.list("commission_settlement")):
        source = results.get(item.get("result_id"))
        if source is not None and source.get("data_class") == "SYNTHETIC":
            synthetic += 1
            continue
        # The same commission re-registered under a replacing report counts once.
        if source is None:
            chosen[position] = (None, item)
            continue
        key = *root(_report(source)), source["row_id"], item["external_reference"]
        rank = source["id"] in current, moment(item["observed_at"])
        if key not in chosen or rank > chosen[key][0]:
            chosen[key] = (rank, item)
    amounts = dict.fromkeys(SETTLEMENT_STATUSES)
    counts = dict.fromkeys(SETTLEMENT_STATUSES, 0)
    for _, item in chosen.values():
        amounts[item["status"]] = (amounts[item["status"]] or 0) + item["amount_cents"]
        counts[item["status"]] += 1
    return amounts, counts, synthetic


def _revision(store, kind, record_id, version):
    """Read the recorded revision, never substitute the latest mutable record."""
    if not record_id or type(version) is not int or version < 1:
        return {}
    return next((item["body"] for item in store.history(kind, record_id)
                 if item["version"] == version), {})


def publication_trace(store, publication):
    """Resolve the offer and link bound to the published content revision.

    Both stores preserve revision history. Missing or inconsistent ancestry is
    UNKNOWN rather than repaired from the latest catalog. This is still only
    operator-reported attribution, not proof of a click, sale or receipt.
    """
    kind = publication.get("content_kind")
    if kind not in {"content", "content_package"}:
        return dict.fromkeys(("product_id", "product_version", "product", "offer_id",
                              "offer_version", "marketplace", "affiliate_url")) | {"trace_status": "UNKNOWN"}
    content = _revision(store, kind, publication.get("content_id"),
                        publication.get("content_version"))
    product_id, offer_id = content.get("product_id"), content.get("offer_id")
    product_version, offer_version = content.get("product_version"), content.get("offer_version")
    product = _revision(store, "product", product_id, product_version)
    offer = _revision(store, "offer", offer_id, offer_version)
    channel = publication.get("channel")
    if kind == "content":
        destination = (content.get("channels") or {}).get(channel) or {}
        content_link = destination.get("link") if destination.get("blocked") is False else None
    else:
        brief = (content.get("package") or {}).get("brief") or {}
        content_link = brief.get("affiliate_url") if brief.get("channel") == channel else None
    binding = (bool(product_id and offer_id and product and offer and content_link)
               and offer.get("product_id") == product_id
               and offer.get("affiliate_url") == content_link
               and channel in (offer.get("link_validation") or {}).get("channels", []))
    return {
        "product_id": product_id, "product_version": product_version,
        "product": product.get("name"), "offer_id": offer_id, "offer_version": offer_version,
        "marketplace": offer.get("marketplace") if binding else None,
        "affiliate_url": content_link if binding else None,
        "trace_status": "VERSION_BOUND" if binding else "UNKNOWN",
    }


def _by_publication(store, rows, blocked):
    linked = {}
    for row in rows:
        if row.get("publication_id"):
            linked.setdefault(row["publication_id"], []).append(row)
    if not linked:
        return []
    records = {kind: {item["id"]: item for item in store.list(kind)}
               for kind in ("publication", "campaign")}
    output = []
    for key, group in sorted(linked.items()):
        publication = records["publication"].get(key, {})
        provenance = publication_trace(store, publication)
        totals, unknown = _add(group, any(row["marketplace"] in blocked for row in group))
        clicks, orders = totals["clicks"], totals["orders_attributed"]
        output.append({
            "publication_id": key, "channel": publication.get("channel"), "url": publication.get("url"),
            "campaign_id": publication.get("campaign_id"),
            "campaign": records["campaign"].get(publication.get("campaign_id"), {}).get("name"),
            "content_id": publication.get("content_id"), "content_version": publication.get("content_version"),
            **provenance,
            "metrics": totals, "unknown_counts": unknown,
            "orders_per_click": round(orders / clicks, 4) if clicks and orders is not None else None,
            "attribution": "reported_only",
        })
    return output


def summarize(store):
    everything = store.list("result")
    synthetic = [row for row in everything if row.get("data_class") == "SYNTHETIC"]
    rows = [row for row in everything if row.get("data_class") != "SYNTHETIC"]
    current, root = _current(rows)
    overlapping = _overlapping(current)
    totals, unknown = _add(current, bool(overlapping))
    markets = {}
    for row in current:
        markets.setdefault(row["marketplace"], []).append(row)
    split = {market: _add(group, market in overlapping) for market, group in markets.items()}
    amounts, counts, synthetic_settlements = _settlements(store, everything, root)
    return {
        "period": "all_imported_reports",
        "attribution": "reported_only",
        "reconciliation": {
            "source": "operator_evidence",
            "independently_verified": False,
            "currency": "BRL",
            "amounts_cents_by_status": amounts,
            "observations_by_status": counts,
            "records": sum(counts.values()),
            "synthetic_records_excluded": synthetic_settlements,
        },
        "independently_verified": False,
        "totals": totals,
        "data_status": "REPORTED" if current else "NO_REPORTS",
        "unknown_counts": unknown,
        "by_marketplace": {market: value[0] for market, value in split.items()},
        "unknown_counts_by_marketplace": {market: value[1] for market, value in split.items()},
        "by_publication": _by_publication(store, current, overlapping),
        "rows": len(current),
        "rows_excluded": {"synthetic": len(synthetic), "replaced": len(rows) - len(current)},
        "rows_without_data_class": sum(row.get("data_class") is None for row in current),
        "rows_without_publication": sum(not row.get("publication_id") for row in current),
        "overlapping_marketplaces": sorted(overlapping),
        "financial_unit": "BRL_cents",
        "publication": "DISABLED",
    }
