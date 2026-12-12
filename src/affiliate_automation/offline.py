"""Loopback-only interface for the synthetic affiliate lab."""

import argparse
import json
import os
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.resources import files
from pathlib import Path

from .lab import Lab, PEOPLE


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass

    def send_body(self, status, data, kind="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host or self.path != "/":
            return self.send_body(404, b"{}")
        self.send_body(
            200,
            files("affiliate_automation").joinpath("lab.html").read_bytes(),
            "text/html",
        )

    def do_POST(self):
        token = self.headers.get("Authorization", "")
        actor = self.server.keys.get(token)
        if (
            not actor
            or self.path != "/lab"
            or self.headers.get("Host") != self.server.host
            or self.headers.get("Origin") != "http://" + self.server.host
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.send_body(403, b'{"error":"Confira sua chave local."}')
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 256000:
                raise ValueError("Formato ou tamanho incorreto")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Use um objeto JSON")
            if data.get("op") != "view":
                self.server.lab.apply(actor, data)
            result = self.server.lab.view(actor)
        except (
            KeyError,
            TypeError,
            ValueError,
            OverflowError,
            AttributeError,
            RecursionError,
        ) as exc:
            message = (
                str(exc)
                if type(exc) is ValueError
                else "Verifique os campos da solicitação."
            )
            return self.send_body(400, json.dumps({"error": message[:150]}).encode())
        self.send_body(200, json.dumps(result).encode())


def server(path, port):
    http = HTTPServer(("127.0.0.1", port), Handler)
    http.host = "127.0.0.1:" + str(http.server_port)
    http.keys = {"Bearer " + secrets.token_urlsafe(24): u for u in PEOPLE}
    http.lab = Lab(path)
    return http


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--db", type=Path, default=Path.home() / ".ics-lab" / "offline.sqlite3"
    )
    args = parser.parse_args()
    os.umask(0o077)
    args.db.parent.mkdir(parents=True, exist_ok=True)
    with server(args.db, args.port) as http:
        print(f"ICS local • http://{http.host} • {args.db}")
        print(
            "Chaves locais temporárias. Entregue apenas a chave individual de cada titular."
        )
        for key, user in http.keys.items():
            print(user, key.split()[1], flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            http.lab.db.close()


if __name__ == "__main__":
    main()
