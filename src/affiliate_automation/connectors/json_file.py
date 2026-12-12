"""Fonte JSON local: não navega sites, não faz scraping e não chama APIs."""
from __future__ import annotations

import json
from pathlib import Path

from ..models import SearchRequest, SignalBatch, SignalEvidence, TrendCandidate


class ImportDataError(ValueError):
    pass


class JSONFileTrendSource:
    name = "authorized-json-import"
    MAX_BYTES = 1_000_000

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def collect(self, request: SearchRequest) -> SignalBatch:
        try:
            if self.path.stat().st_size > self.MAX_BYTES:
                raise ImportDataError("arquivo de entrada excede o limite de 1 MB")
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            provider = str(raw["provider"])
            collected_at = str(raw["collected_at"])
            rows = raw["items"]
            if not isinstance(rows, list):
                raise ImportDataError("items deve ser uma lista")
            candidates = tuple(self._candidate(row, provider, collected_at) for row in rows)
        except ImportDataError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise ImportDataError("arquivo JSON inválido ou indisponível") from exc

        terms = tuple(term.casefold() for term in request.terms)
        marketplaces = {market.casefold() for market in request.marketplaces}
        matched = []
        for item in candidates:
            if marketplaces and item.marketplace.casefold() not in marketplaces:
                continue
            if terms and not any(term in item.title.casefold() for term in terms):
                continue
            matched.append(item)
            if len(matched) >= request.limit:
                break
        return SignalBatch(source=provider, collected_at=collected_at, candidates=tuple(matched))

    @staticmethod
    def _candidate(row: object, provider: str, batch_time: str) -> TrendCandidate:
        if not isinstance(row, dict):
            raise ImportDataError("cada item deve ser um objeto")
        try:
            signals_data = row.get("signals", [])
            if not isinstance(signals_data, list):
                raise ImportDataError("signals deve ser uma lista")
            signals = tuple(
                SignalEvidence(
                    name=str(signal["name"]),
                    value=None if signal.get("value") is None else float(signal["value"]),
                    unit=str(signal.get("unit", "unknown")),
                    source=str(signal["source"]),
                    observed_at=str(signal.get("observed_at", batch_time)),
                    period=None if signal.get("period") is None else str(signal["period"]),
                    scope=None if signal.get("scope") is None else str(signal["scope"]),
                    evidence_url=None if signal.get("evidence_url") is None else str(signal["evidence_url"]),
                    limitation=None if signal.get("limitation") is None else str(signal["limitation"]),
                )
                for signal in signals_data
            )
            return TrendCandidate(
                candidate_id=str(row["candidate_id"]),
                title=str(row["title"]),
                marketplace=str(row["marketplace"]),
                product_url=str(row["product_url"]),
                collected_at=str(row.get("collected_at", batch_time)),
                source=str(row.get("source", provider)),
                signals=signals,
            )
        except ImportDataError:
            raise
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ImportDataError("item contém campos inválidos ou ausentes") from exc
