"""Local, synthetic campaign simulator. Only the server calls these commands."""

import hashlib
import io
import json
import sqlite3
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone

from .models import TrendCandidate, SignalAssessment, ContentDraft, PublicationApproval
from .content import TemplateContentGenerator
from .connectors.openpost import OpenPostConfig, OpenPostDraftPublisher

NETWORKS = {
    "Instagram": "Reel • mostre um detalhe",
    "Facebook": "Feed • compare duas opções",
    "TikTok": "Vídeo curto • comece com a pergunta",
    "WhatsApp": "Mensagem curta • resuma a utilidade",
}
GROUPS = {"A": "Econômico", "B": "Custo-benefício", "C": "Premium"}
MARKETS = ("Amazon", "Mercado Livre")
PEOPLE = {"owner": "Proprietário", "p1": "Irmã 1", "p2": "Irmã 2"}
METRICS = (
    "alcance",
    "impressoes",
    "curtidas",
    "comentarios",
    "compartilhamentos",
    "salvos",
    "cliques",
    "pedidos",
    "comissao_centavos",
)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def check(ok, msg="Entrada inválida"):
    if not ok:
        raise ValueError(msg)


def label(value):
    check(
        isinstance(value, str)
        and 0 < len(value.strip()) <= 120
        and not any(c in value for c in ":/@<>\\")
        and "www." not in value.lower(),
        "Use apenas descrições fictícias sem URLs",
    )
    return value.strip()


def initial():
    return dict(
        people=PEOPLE.copy(),
        accounts={},
        offers={},
        batches={},
        paused=False,
        clock="2030-01-01T08:00",
        results={},
        sent={},
    )


def account(s, user, network):
    check(user in s["people"] and network in NETWORKS)
    key = user + "-" + network
    check(key not in s["accounts"], "Conta já cadastrada")
    s["accounts"][key] = dict(user=user, network=network, enabled=False, revision=1)


def offer(s, data):
    market = data["market"]
    group = data["group"]
    price = data["price"]
    rating = data["rating"]
    reviews = data["reviews"]
    check(market in MARKETS and group in GROUPS)
    check(
        type(price) in (float, int)
        and 0 < price <= 1000000
        and type(rating) in (float, int)
        and 0 <= rating <= 5
        and type(reviews) == int
        and 0 <= reviews <= 10000000
    )
    item = {k: label(data[k]) for k in ("name", "category", "seller", "evidence")}
    check(
        not any(
            all(item[k] == old[k] for k in ("name", "seller"))
            and old["market"] == market
            for old in s["offers"].values()
        ),
        "Oferta repetida",
    )
    ident = f"LAB{len(s['offers'])+1:03}"
    s["offers"][ident] = dict(
        **item,
        market=market,
        group=group,
        price=round(price, 2),
        rating=rating,
        reviews=reviews,
        updated=now(),
        links={
            u: f"https://{u}.invalid/{MARKETS.index(market)+1}/{ident}"
            for u in s["people"]
        },
    )


def seed(s):
    check(
        not s["offers"] and not s["accounts"],
        "A demonstração exige catálogo e contas vazios",
    )
    for u in s["people"]:
        for net in NETWORKS:
            account(s, u, net)
            # The demo represents three fictional participants who opted in.
            s["accounts"][u + "-" + net]["enabled"] = True
    for i, name in enumerate(["Pote Brisa", "Kit Modular Lume", "Organizador Prisma"]):
        offer(
            s,
            dict(
                name=name,
                category="Organização",
                seller=f"Loja Demo {i+1}",
                market=MARKETS[i % 2],
                price=[19.9, 59.9, 149.9][i],
                rating=4.6 + i / 10,
                reviews=120 + i * 25,
                group="ABC"[i],
                evidence="Catálogo sintético 001",
            ),
        )


class LocalOpenPost(OpenPostDraftPublisher):
    """Use real request construction, approval checks and receipt parser, never HTTP."""

    def _open(self, request):
        payload = json.loads(request.data)
        check(payload["social_account_ids"] == list(self._config.social_account_ids))
        reply = io.BytesIO(
            json.dumps(
                dict(status="draft", id="sim-" + request.get_header("Idempotency-key"))
            ).encode()
        )
        reply.status = 201
        reply.headers = {}
        return reply


def config(key):
    return OpenPostConfig("https://openpost.invalid", "lab", "synthetic", (key,))


def make_piece(s, pid, key, version, angle):
    a = s["accounts"][key]
    p = s["offers"][pid]
    link = p["links"][a["user"]]
    candidate = TrendCandidate(
        pid, p["name"], p["market"], link, p["updated"], p["evidence"]
    )
    base = TemplateContentGenerator(config(key).approval_destination).generate(
        candidate, SignalAssessment(pid, None, 0, 0, 1, ())
    )
    script = f"1. {NETWORKS[a['network']]}. 2. Mostre {p['name']} e a alternativa. 3. Pergunte: {angle}"
    draft = replace(
        base,
        version=version,
        title=f"{GROUPS[p['group']]} • {p['name']}",
        caption=f"{NETWORKS[a['network']]} — {angle}",
        call_to_action="Compare as condições antes de escolher.",
        affiliate_disclosure="Publicidade • link de afiliado fictício. Simulação sem compra. "
        + link,
    )
    return dict(
        product=pid,
        account=key,
        permission=a["revision"],
        script=script,
        draft=asdict(draft),
    )


def valid(s, piece):
    a = s["accounts"][piece["account"]]
    return a["enabled"] and a["revision"] == piece["permission"]


def prepare(s, d):
    products = d["products"]
    accounts = d["accounts"]
    check(
        isinstance(products, list)
        and isinstance(accounts, list)
        and products
        and accounts
        and len(set(products)) == len(products)
        and len(set(accounts)) == len(accounts)
        and len(products) * len(accounts) <= 120
    )
    start = datetime.strptime(d["start"], "%Y-%m-%dT%H:%M")
    check(
        start.isoformat(timespec="minutes") > s["clock"],
        "Escolha um horário futuro no relógio simulado",
    )
    angle = label(d["angle"])
    key = d.get("id") or str(len(s["batches"]) + 1)
    previous = s["batches"].get(key)
    check(previous is not None or not d.get("id"))
    if previous:
        check(
            d.get("stamp") == previous["stamp"],
            "Recarregue a versão atual antes de editar",
        )
    check(
        not previous or previous["stage"] in ("review", "draft"), "Calendário fechado"
    )
    version = 1 if not previous else previous["version"] + 1
    pieces = []
    for i, pid in enumerate(products):
        for acc in accounts:
            piece = make_piece(s, pid, acc, version, angle)
            check(valid(s, piece), "Conta desativada")
            piece.update(
                slot=(start + timedelta(hours=i)).isoformat(timespec="minutes"),
                id=f"{key}-{version}-{len(pieces)+1}",
            )
            pieces.append(piece)
    history = (
        previous["history"] + [{k: v for k, v in previous.items() if k != "history"}]
        if previous
        else []
    )
    s["batches"][key] = dict(
        id=key,
        name=label(d["name"]),
        angle=angle,
        version=version,
        stage="review",
        pieces=pieces,
        history=history,
        stamp=digest(pieces),
    )


def approval(s, d, actor):
    b = s["batches"][d["id"]]
    pieces = b["pieces"]
    check(
        not s["paused"] and all(valid(s, p) for p in pieces),
        "Pausa ou autorização alterada",
    )
    check(d["stamp"] == b["stamp"] == digest(pieces), "Versão desatualizada")
    check(all(p["slot"] > s["clock"] for p in pieces), "Reagende o lote")
    if d["op"] == "approve":
        check(b["stage"] == "review")
        b["approval"] = dict(actor=actor, time=now(), hash=b["stamp"])
        for p in pieces:
            draft = ContentDraft(**p["draft"])
            proof = PublicationApproval(
                draft.content_hash, draft.destination, actor, now()
            )
            receipt = LocalOpenPost(config(p["account"])).create_draft(draft, proof)
            p["receipt"] = receipt.external_id
        b.update(stage="draft", stamp=digest(pieces))
    else:
        check(b["stage"] == "draft")
        occupied = {
            (p["account"], p["slot"])
            for batch in s["batches"].values()
            if batch["stage"] in ("scheduled", "done")
            for p in batch["pieces"]
            if p.get("state") != "cancelled"
        }
        check(
            not any((p["account"], p["slot"]) in occupied for p in pieces),
            "Horário já reservado para esta conta",
        )
        b.update(
            stage="scheduled", calendar=dict(actor=actor, time=now(), hash=b["stamp"])
        )


def advance(s, d):
    check(not s["paused"], "Operação pausada")
    target = datetime.strptime(d["until"], "%Y-%m-%dT%H:%M").isoformat(
        timespec="minutes"
    )
    check(target >= s["clock"])
    s["clock"] = target
    log = []
    fail = d.get("fail", False)
    for b in s["batches"].values():
        if b["stage"] != "scheduled":
            continue
        for p in b["pieces"]:
            if p.get("state") in ("sent", "cancelled") or p["slot"] > target:
                continue
            if not valid(s, p):
                p["state"] = "cancelled"
            elif fail:
                p["state"] = "failed"
                fail = False
            else:
                check(p["id"] not in s["sent"])
                s["sent"][p["id"]] = target
                p["state"] = "sent"
            log.append([p["id"], p["state"]])
        if all(p.get("state") in ("sent", "cancelled") for p in b["pieces"]):
            b["stage"] = "done"
    return log


def metrics(s, d):
    rows = d["rows"]
    check(isinstance(rows, list) and 0 < len(rows) <= 500)
    for row in rows:
        key = row["id"]
        check(key in s["sent"], "Entrega ainda não simulada")
        check(
            set(row) == set(METRICS) | {"id", "feedback"}
            and all(type(row[k]) == int and 0 <= row[k] <= 100000000 for k in METRICS)
        )
        check(row["pedidos"] <= row["cliques"] and row["alcance"] <= row["impressoes"])
        if row["feedback"] != "":
            label(row["feedback"])
        check(
            key not in s["results"] or s["results"][key] == row,
            "Métrica já registrada com outros valores",
        )
        s["results"][key] = row
    return [r["id"] for r in rows]


def change(s, actor, d):
    op = d["op"]
    admin = actor == "owner"
    if op == "permission":
        a = s["accounts"][d["account"]]
        check(actor == a["user"], "Apenas o titular pode alterar sua permissão")
        check(type(d["enabled"]) == bool)
        a.update(enabled=d["enabled"], revision=a["revision"] + 1)
        return [d["account"], a["enabled"], a["revision"]]
    if op == "account":
        check(admin or actor == d["user"])
        account(s, d["user"], d["network"])
        return d["user"] + "-" + d["network"]
    check(admin, "Acesso exclusivo do proprietário")
    if op == "seed":
        seed(s)
    elif op == "rename":
        check(d["user"] in s["people"])
        s["people"][d["user"]] = label(d["name"])
    elif op == "import":
        check(isinstance(d["rows"], list) and 0 < len(d["rows"]) <= 50)
        for row in d["rows"]:
            offer(s, row)
    elif op == "prepare":
        prepare(s, d)
        return d.get("id") or str(len(s["batches"]))
    elif op in ("approve", "schedule"):
        approval(s, d, actor)
    elif op == "advance":
        return advance(s, d)
    elif op == "metrics":
        return metrics(s, d)
    elif op == "pause":
        check(type(d["paused"]) == bool)
        s["paused"] = d["paused"]
    else:
        raise ValueError("Comando desconhecido")
    return d.get("id", op)


class Lab:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript(
            """CREATE TABLE IF NOT EXISTS snapshot (id INTEGER PRIMARY KEY, data TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS audit (seq INTEGER PRIMARY KEY, at TEXT, actor TEXT, action TEXT, detail TEXT);"""
        )
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO snapshot VALUES(1,?)", (json.dumps(initial()),)
            )

    def read(self):
        return json.loads(
            self.db.execute("SELECT data FROM snapshot WHERE id=1").fetchone()[0]
        )

    def apply(self, actor, d):
        check(actor in PEOPLE and isinstance(d, dict))
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            s = self.read()
            detail = change(s, actor, d)
            self.db.execute(
                "UPDATE snapshot SET data=? WHERE id=1",
                (json.dumps(s, allow_nan=False),),
            )
            self.db.execute(
                "INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                (
                    now(),
                    actor,
                    d["op"],
                    json.dumps(
                        dict(
                            batch=d.get("id"),
                            stamp=d.get("stamp"),
                            event=detail,
                            input=digest(d),
                        ),
                        ensure_ascii=False,
                    ),
                ),
            )

    def view(self, actor):
        check(actor in PEOPLE)
        s = self.read()
        if actor != "owner":
            s["accounts"] = {
                k: v for k, v in s["accounts"].items() if v["user"] == actor
            }
            for o in s["offers"].values():
                o["links"] = {actor: o["links"][actor]}
            for b in s["batches"].values():
                b["pieces"] = [p for p in b["pieces"] if p["account"] in s["accounts"]]
                b["history"] = []
            s["batches"] = {k: b for k, b in s["batches"].items() if b["pieces"]}
            visible = {p["id"] for b in s["batches"].values() for p in b["pieces"]}
            for table in ("sent", "results"):
                s[table] = {k: v for k, v in s[table].items() if k in visible}
        s["audit"] = self.db.execute(
            "SELECT seq,at,actor,action,detail FROM audit WHERE actor=? OR ?='owner' ORDER BY seq DESC LIMIT 80",
            (actor, actor),
        ).fetchall()
        s.update(actor=actor, networks=list(NETWORKS), groups=GROUPS, metrics=METRICS)
        return s
