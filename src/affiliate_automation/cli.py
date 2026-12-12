"""CLI finito para importação local; não faz chamadas externas nem publica."""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from .connectors.json_file import JSONFileTrendSource
from .models import SearchRequest
from .observability import JSONLAuditSink, configure_logging
from .pipeline import AffiliateAutomation
from .signals import SignalRule, WeightedSignalProcessor
from .content import TemplateContentGenerator


def _serialize_run(run) -> dict[str, object]:
    return {
        "run_id": run.run_id,
        "source": run.source,
        "collected_at": run.collected_at,
        "started_at": run.started_at,
        "completed_at": run.completed_at,
        "items": [
            {
                "candidate": asdict(item.candidate),
                "assessment": asdict(item.assessment),
                "content": {
                    "content_id": item.content.content_id,
                    "candidate_id": item.content.candidate_id,
                    "version": item.content.version,
                    "title": item.content.title,
                    "hook": item.content.hook,
                    "caption": item.content.caption,
                    "call_to_action": item.content.call_to_action,
                    "affiliate_disclosure": item.content.affiliate_disclosure,
                    "destination": item.content.destination,
                    "evidence_refs": item.content.evidence_refs,
                    "priority_score": item.content.priority_score,
                    "content_hash": item.content.content_hash,
                    "status": item.content.status,
                    "requires_human_review": item.content.requires_human_review,
                },
            }
            for item in run.items
        ],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="affiliate-automation")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="processar um arquivo de tendências autorizado")
    run.add_argument("--input", required=True, type=Path, help="arquivo JSON de entrada")
    run.add_argument("--output", type=Path, help="destino JSON; padrão: stdout")
    run.add_argument(
        "--audit-log",
        type=Path,
        default=Path(os.environ.get("AFFILIATE_AUDIT_LOG", "var/audit.jsonl")),
    )
    run.add_argument("--term", action="append", default=[], help="termo de filtro (pode repetir)")
    run.add_argument("--marketplace", action="append", default=[], help="marketplace (pode repetir)")
    run.add_argument("--limit", type=int, default=25)
    run.add_argument(
        "--rule",
        action="append",
        default=[],
        metavar="NAME:UNIT:WEIGHT:MIN:MAX[:LOWER_IS_BETTER]",
        help="regra explícita para sinal; padrão: trend_index:index_0_100:1:0:100",
    )
    return parser


def _parse_rules(raw_rules: list[str]) -> tuple[SignalRule, ...]:
    if not raw_rules:
        return (SignalRule("trend_index", 1.0, 0.0, 100.0, "index_0_100"),)
    rules = []
    for value in raw_rules:
        parts = value.split(":")
        if len(parts) not in (5, 6):
            raise ValueError("formato de --rule inválido")
        if len(parts) == 6 and parts[5].casefold() != "lower_is_better":
            raise ValueError("orientação da regra deve ser lower_is_better quando informada")
        rules.append(
            SignalRule(
                name=parts[0],
                unit=parts[1],
                weight=float(parts[2]),
                minimum=float(parts[3]),
                maximum=float(parts[4]),
                higher_is_better=not (len(parts) == 6 and parts[5].casefold() == "lower_is_better"),
            )
        )
    return tuple(rules)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging()
    try:
        source = JSONFileTrendSource(args.input)
        pipeline = AffiliateAutomation(
            trend_source=source,
            signal_processor=WeightedSignalProcessor(_parse_rules(args.rule)),
            content_generator=TemplateContentGenerator(),
            audit_sink=JSONLAuditSink(args.audit_log),
            max_items=min(args.limit, 50),
        )
        run_result = pipeline.run(
            SearchRequest(
                terms=tuple(args.term),
                marketplaces=tuple(args.marketplace),
                limit=args.limit,
            )
        )
        encoded = json.dumps(_serialize_run(run_result), ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded, encoding="utf-8")
        else:
            sys.stdout.write(encoded)
        return 0
    except (OSError, ValueError, PermissionError) as exc:
        # A falha pode ocorrer antes da inicialização da auditoria; nunca afirmar que ela existe.
        error_type = type(exc).__name__
        sys.stderr.write(
            f"Execução interrompida ({error_type}); verifique argumentos e permissões. "
            "Detalhes sensíveis foram omitidos.\n"
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
