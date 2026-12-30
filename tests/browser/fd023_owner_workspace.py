"""FD-023 one-shot synthetic browser proof. No production auth or network effects.

Reuses the existing commercial vertical slice against actual PostgreSQL and
the real OIDC verifier, then checks actual Chromium login/render/write/reopen.
Only loopback HTTPS and a disposable issuer. No external provider or real data.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from http.client import HTTPSConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from playwright.sync_api import sync_playwright, expect

from affiliate_automation.studio.cloud_auth import OIDCVerifier, OwnerOIDCClientConfig
from affiliate_automation.studio.cloud_server import create_server
from affiliate_automation.studio.composition import build_studio_runtime
from affiliate_automation.studio.providers import Settings
from test_cloud_store_integration import CloudStoreIntegrationTests

OWNER = "fd023-synthetic-owner"
CLIENT = "fd023-test-client"
AUDIENCE = "https://ics-fd023.example.invalid/api"
KEY_ID = "fd023-ephemeral"
ROOT = Path(__file__).resolve().parents[2]
SCOPES = json.loads(re.search(r'const scopes = (\[[^\n]+\]);',
    (ROOT / "src/affiliate_automation/studio/web/owner.js").read_text())[1])


def digest(value):
    return base64.urlsafe_b64encode(hashlib.sha256(value.encode()).digest()).decode().rstrip("=")


class TestIssuer:
    def __init__(self, tls):
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key()))
        self.jwk.update(kid=KEY_ID, alg="RS256", use="sig")
        self.codes = {}
        self.lock = threading.Lock()
        self.exchanges = 0
        self.redirect = ""
        issuer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass  # Do not log authorization codes or tokens.

            def reply(self, value, status=200):
                raw = json.dumps(value).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", issuer.redirect.rsplit("/app", 1)[0])
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                parsed = urlsplit(self.path)
                if parsed.path == "/.well-known/openid-configuration":
                    return self.reply(dict(issuer=issuer.url, authorization_endpoint=issuer.url+"/authorize",
                                           token_endpoint=issuer.url+"/token", jwks_uri=issuer.url+"/jwks"))
                if parsed.path == "/jwks":
                    return self.reply({"keys": [issuer.jwk]})
                if parsed.path != "/authorize":
                    return self.reply({"error": "not_found"}, 404)
                q = parse_qs(parsed.query)
                req = {k: v[0] for k,v in q.items() if len(v)==1}
                if (req.get("client_id") != CLIENT or req.get("audience") != AUDIENCE
                        or req.get("redirect_uri") != issuer.redirect or req.get("response_type") != "code"
                        or req.get("code_challenge_method") != "S256"
                        or not re.fullmatch(r"[A-Za-z0-9_-]{43}", req.get("code_challenge",""))
                        or not req.get("state") or set(req.get("scope","").split()) != set(SCOPES)):
                    return self.reply({"error":"invalid_request"}, 400)
                code = secrets.token_urlsafe(32)
                with issuer.lock:
                    issuer.codes[code] = (req["code_challenge"], time.monotonic()+90, req["scope"])
                self.send_response(302)
                self.send_header("Location", issuer.redirect+"?"+urlencode({"code":code,"state":req["state"]}))
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_POST(self):
                if self.path != "/token":
                    return self.reply({"error":"not_found"},404)
                length = int(self.headers.get("Content-Length","0"))
                if not 0 < length < 16384:
                    return self.reply({"error":"invalid_request"},400)
                fields = parse_qs(self.rfile.read(length).decode())
                req = {k:v[0] for k,v in fields.items() if len(v)==1}
                if (self.headers.get("Origin") != issuer.redirect.rsplit("/app",1)[0]
                        or req.get("grant_type") != "authorization_code" or req.get("client_id") != CLIENT
                        or req.get("redirect_uri") != issuer.redirect):
                    return self.reply({"error":"invalid_request"},400)
                with issuer.lock:
                    grant = issuer.codes.pop(req.get("code",""),None)
                    if not grant or time.monotonic()>=grant[1] or digest(req.get("code_verifier",""))!=grant[0]:
                        return self.reply({"error":"invalid_grant"},400)
                    issuer.exchanges += 1
                return self.reply({"access_token":issuer.token(scopes=grant[2].split()),
                                   "token_type":"Bearer","expires_in":300})

        self.server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.url = f"https://127.0.0.1:{self.server.server_port}"
        self.server.socket = tls.wrap_socket(self.server.socket,server_side=True)
        self.thread = threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()

    def token(self, subject=OWNER, scopes=SCOPES, *, audience=AUDIENCE):
        now = int(time.time())
        return jwt.encode(dict(iss=self.url,aud=audience,sub=subject,iat=now,exp=now+300,
                               scope=" ".join(scopes)), self.key, algorithm="RS256",headers={"kid":KEY_ID})

    def close(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=5)


class BrowserProof(CloudStoreIntegrationTests):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        cert = Path(self.tmp.name)/"cert.pem"
        key = Path(self.tmp.name)/"key.pem"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes",
                        "-keyout",str(key),"-out",str(cert),"-days","1","-subj","/CN=127.0.0.1",
                        "-addext","subjectAltName=IP:127.0.0.1"],
                       check=True, stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.load_cert_chain(cert,key)
        self.client_tls = ssl.create_default_context(cafile=str(cert))
        self.issuer = TestIssuer(self.tls)
        self.addCleanup(self.issuer.close)
        # Pin the one isolated database; refuse any accidental supplied remote DB.
        dsn = os.environ["ICS_FD023_TEST_DSN"]
        parsed = urlsplit(dsn)
        self.assertEqual(parsed.scheme,"postgresql")
        self.assertEqual(parsed.hostname,"127.0.0.1")
        self.assertEqual(parsed.path,"/ics_fd023")
        from unittest.mock import patch
        self.env = patch.dict(os.environ,{"SSL_CERT_FILE":str(cert),"DATABASE_URL":dsn,
            "ICS_RUNTIME_MODE":"cloud","ICS_CLOUD_OWNER_SUBJECT":OWNER,
            "ICS_OIDC_ISSUER":self.issuer.url,"ICS_OIDC_AUDIENCE":AUDIENCE,
            "ICS_OIDC_JWKS_URL":self.issuer.url+"/jwks","ICS_OIDC_CLIENT_ID":CLIENT})
        self.env.start(); self.addCleanup(self.env.stop)
        self.verifier = OIDCVerifier.from_environment()
        self._start_app()
        self.addCleanup(self._stop_app)
        self.token = self.issuer.token()
        self.assertEqual(self.store.backend,"postgresql")
        self.assertEqual(self.request("GET","/readyz")[0],200)
        self.assertFalse(self.store.list("product"), "refuse nonempty database")

    def _start_app(self, port=0):
        self.runtime = build_studio_runtime(settings=Settings(),oidc_verifier=self.verifier)
        self.store = self.runtime.store
        self.server = create_server(self.runtime,self.verifier,"127.0.0.1",port)
        self.server.socket = self.tls.wrap_socket(self.server.socket,server_side=True)
        self.url = f"https://127.0.0.1:{self.server.server_port}"
        self.issuer.redirect = self.url+"/app"
        os.environ["ICS_OIDC_REDIRECT_URI"] = self.issuer.redirect
        OwnerOIDCClientConfig.from_environment()
        self.thread = threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()

    def _stop_app(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=5)
        self.runtime.close()

    def request(self, method, path, payload=None, extra_headers=None):
        headers = {"Authorization":"Bearer "+self.token}
        if extra_headers: headers.update(extra_headers)
        body = None
        if payload is not None:
            headers["Content-Type"]="application/json"; body=json.dumps(payload)
        connection = HTTPSConnection("127.0.0.1",self.server.server_port,timeout=10,context=self.client_tls)
        try:
            connection.request(method,path,body=body,headers=headers)
            response=connection.getresponse()
            raw=response.read()
            return response.status,json.loads(raw) if raw else {}
        finally: connection.close()

    def test_browser_and_existing_vertical_slice(self):
        # Real JWT verifier negatives (no fake verifier and no auth bypass).
        for auth,expected in [("",401),("Bearer invalid",401),
               ("Bearer "+self.issuer.token(subject="wrong-owner"),403),
               ("Bearer "+self.issuer.token(scopes=["openid"]),403),
               ("Bearer "+self.issuer.token(audience="wrong-audience"),401)]:
            self.assertEqual(self.request("GET","/api/dashboard",extra_headers={"Authorization":auth})[0],expected)
        print("PASS: unauthenticated, invalid, wrong subject, missing scope, wrong audience denied",flush=True)

        # The complete already-existing affiliate vertical slice, on actual
        # PostgreSQL and actual HTTP/RS256/JWKS. No external links are visited.
        super().test_owner_commercial_vertical_slice_persists_through_real_store()
        print("PASS: existing complete synthetic affiliate chain on PostgreSQL",flush=True)

        output=Path("fd023-evidence"); output.mkdir(exist_ok=True)
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            # Trust only the isolated test endpoints in this disposable browser
            # context. Hosted certificate chain and a real IdP are NOT tested.
            context=browser.new_context(ignore_https_errors=True,viewport={"width":1440,"height":1000})
            allowed={self.url,self.issuer.url}
            def block_external(route):
                u=urlsplit(route.request.url)
                origin=f"{u.scheme}://{u.netloc}"
                if origin in allowed: route.continue_()
                else: route.abort()
            context.route("**/*",block_external)
            page=context.new_page()
            errors=[]
            page.on("pageerror",lambda error:errors.append(str(error)))

            def login():
                page.goto(self.url+"/app",wait_until="domcontentloaded")
                expect(page.locator("#signin")).to_be_enabled(timeout=15000)
                page.locator("#signin").click()
                expect(page.locator("#workspace")).to_be_visible(timeout=20000)
                expect(page.locator("#product-list")).to_contain_text("Produto de teste",timeout=30000)
                expect(page.locator("#dashboard-clicks")).to_have_text("5",timeout=10000)
                expect(page.locator("#dashboard-orders")).to_have_text("1",timeout=10000)
                expect(page.locator("#error")).to_be_hidden()
            login()
            self.assertEqual(self.issuer.exchanges,1)
            print("PASS: Chromium real PKCE callback /app and rendered product/results",flush=True)
            form=page.locator("#product-form")
            form.locator("[name=name]").fill("FD023 — candidato sintetico via navegador")
            form.locator("[name=category]").select_option(label="Casa e organização")
            form.locator("[name=audience]").fill("Publico sintetico para teste isolado")
            form.locator("[name=evidence_url]").fill("https://www.amazon.com.br/dp/EXAMPLE")
            form.locator("[name=observed_at]").fill("2026-12-16T12:00:00Z")
            form.locator("[name=fact]").fill("Fixture exclusivamente sintetica do navegador.")
            form.locator("[name=limitation]").fill("Nao constitui evidencia comercial real.")
            form.locator("button[type=submit]").click()
            expect(page.locator("#product-list")).to_contain_text("FD023 — candidato sintetico via navegador",timeout=20000)
            expect(page.locator("#error")).to_be_hidden()
            candidate=next(x for x in self.store.list("product") if x["name"].startswith("FD023"))
            self.assertEqual(candidate["status"],"candidate")
            print("PASS: browser form wrote candidate to PostgreSQL (not approved)",flush=True)

            port=self.server.server_port
            self._stop_app()
            self._start_app(port)
            self.assertEqual(self.request("GET","/readyz")[0],200)
            self.assertEqual(self.store.get("product",candidate["id"])["status"],"candidate")
            self.assertEqual(len(self.store.list("result")),1)
            login()
            expect(page.locator("#product-list")).to_contain_text("FD023 — candidato sintetico via navegador")
            self.assertEqual(self.issuer.exchanges,2)
            self.assertFalse(errors, f"Browser JavaScript error count: {len(errors)}")
            page.locator("#product-list").screenshot(path=str(output/"ics-synthetic-catalog.png"))
            browser.close()
        print("PASS: app/database connection restart, re-login, candidate and results persisted",flush=True)
        (output/"fd023-result.json").write_text(json.dumps({"negative_auth":"PASS","affiliate_api_on_actual_postgres":"PASS",
          "chromium_pkce_login_and_render":"PASS","browser_candidate_write":"PASS","restart_persistence":"PASS",
          "managed_backup_restore":"NOT_RUN","real_idp":"NOT_RUN","public_tls_ca":"NOT_RUN","production":"NOT_RUN",
          "real_revenue":"NOT_PROVEN","fixture_only":True},indent=2)+"\n")


if __name__=="__main__":
    suite=unittest.TestSuite([BrowserProof("test_browser_and_existing_vertical_slice")])
    raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
