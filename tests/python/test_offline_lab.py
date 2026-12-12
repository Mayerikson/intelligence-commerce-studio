import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from affiliate_automation.lab import Lab, METRICS
from affiliate_automation.offline import server


class OfflineLabTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "lab.db"
        self.lab = Lab(self.path)
        self.addCleanup(lambda: self.lab.db.close())
        self.cmd("seed")
        self.plan = dict(
            name="Demo",
            angle="Qual você escolheria?",
            products=["LAB001", "LAB002", "LAB003"],
            accounts=["owner-Instagram", "p1-TikTok", "p2-WhatsApp"],
            start="2030-01-01T09:00",
        )
        self.end = "2030-01-01T11:00"

    def cmd(self, op, user="owner", **data):
        self.lab.apply(user, dict(op=op, **data))

    def batch(self, key="1"):
        return self.lab.read()["batches"][key]

    def approve(self, op, key="1"):
        self.cmd(op, id=key, stamp=self.batch(key)["stamp"])

    def ready(self):
        self.cmd("prepare", **self.plan)
        self.approve("approve")
        self.approve("schedule")

    def test_no_network_restart_duplicate_and_import(self):
        with patch(
            "urllib.request.build_opener",
            side_effect=AssertionError("external transport"),
        ):
            self.ready()
            self.cmd("advance", until=self.plan["start"])
            self.assertEqual(len(self.lab.read()["sent"]), 3)
            self.lab.db.close()
            self.lab = Lab(self.path)
            self.cmd("advance", until=self.end)
            self.cmd("advance", until=self.end)
        s = self.lab.read()
        self.assertEqual(len(s["sent"]), 9)
        self.assertEqual(len(s["accounts"]), 12)
        self.assertEqual({p["group"] for p in s["offers"].values()}, set("ABC"))
        for p in self.batch()["pieces"]:
            self.assertTrue(p["receipt"].startswith("sim-ics-draft-"))
            owner = s["accounts"][p["account"]]["user"]
            self.assertIn(
                s["offers"][p["product"]]["links"][owner],
                p["draft"]["affiliate_disclosure"],
            )
            self.assertIn("Publicidade", p["draft"]["affiliate_disclosure"])
        rows = [
            dict.fromkeys(METRICS, 1) | dict(id=k, feedback="Teste") for k in s["sent"]
        ]
        self.cmd("metrics", rows=rows)
        self.cmd("metrics", rows=rows)
        self.assertEqual(len(self.lab.read()["results"]), 9)
        self.assertEqual(len(self.lab.view("p1")["results"]), 3)
        with self.assertRaises(ValueError):
            self.cmd("metrics", rows=[rows[0] | {"cliques": 10}])

    def test_permissions_and_private_links(self):
        self.cmd("prepare", **self.plan)
        for op in [
            "approve",
            "schedule",
            "metrics",
            "rename",
            "pause",
            "advance",
            "import",
            "seed",
            "prepare",
        ]:
            with self.assertRaises(ValueError):
                self.cmd(op, user="p1")
        with self.assertRaises(ValueError):
            self.cmd("permission", user="owner", account="p1-TikTok", enabled=True)
        data = json.dumps(self.lab.view("p1"))
        self.assertNotIn("owner.invalid", data)
        self.assertNotIn("p2.invalid", data)
        self.assertIn("p1.invalid", data)

    def test_pause_failure_audit_and_retry(self):
        self.ready()
        self.cmd("pause", paused=True)
        with self.assertRaises(ValueError):
            self.cmd("advance", until=self.end)
        self.cmd("pause", paused=False)
        self.cmd("advance", until=self.end, fail=True)
        self.assertEqual(len(self.lab.read()["sent"]), 8)
        self.assertIn("failed", str(self.lab.view("owner")["audit"]))
        self.cmd("advance", until=self.end)
        self.assertEqual(len(self.lab.read()["sent"]), 9)

    def test_revocation_invalidates_even_after_regrant(self):
        self.ready()
        for enabled in (False, True):
            self.cmd("permission", user="p1", account="p1-TikTok", enabled=enabled)
        self.cmd("advance", until=self.end)
        self.assertEqual(len(self.lab.read()["sent"]), 6)
        self.assertEqual(
            [p["state"] for p in self.batch()["pieces"]].count("cancelled"), 3
        )

    def test_version_and_approval_gates(self):
        self.cmd("prepare", **self.plan)
        with self.assertRaises(ValueError):
            self.approve("schedule")
        self.approve("approve")
        old = self.batch()["stamp"]
        self.cmd("prepare", id="1", stamp=old, **(self.plan | {"angle": "E agora?"}))
        self.assertEqual(self.batch()["version"], 2)
        self.assertEqual(len(self.batch()["history"]), 1)
        self.assertNotIn("approval", self.batch())
        with self.assertRaises(ValueError):
            self.cmd("approve", id="1", stamp=old)
        with self.assertRaises(ValueError):
            self.cmd("prepare", id="1", stamp=old, **self.plan)

    def test_account_slot_collision(self):
        self.ready()
        self.cmd("prepare", **self.plan)
        self.approve("approve", "2")
        with self.assertRaises(ValueError):
            self.approve("schedule", "2")
        self.assertEqual(self.batch("2")["stage"], "draft")

    def test_offer_import_atomic_and_synthetic(self):
        row = dict(
            name="Cesta",
            seller="Demo",
            market="Amazon",
            category="Casa",
            group="C",
            evidence="Ficha",
            price=10,
            rating=4,
            reviews=1,
        )
        with self.assertRaises(ValueError):
            self.cmd("import", rows=[row, row | dict(name="https://external.invalid/")])
        self.assertEqual(len(self.lab.read()["offers"]), 3)
        self.cmd("import", rows=[row])
        self.assertEqual(
            len(set(self.lab.read()["offers"]["LAB004"]["links"].values())), 3
        )

    def test_new_account_requires_consent(self):
        with LabConnection() as lab:
            lab.apply("owner", dict(op="account", user="p2", network="Instagram"))
            self.assertFalse(lab.read()["accounts"]["p2-Instagram"]["enabled"])
            lab.apply("p2", dict(op="permission", account="p2-Instagram", enabled=True))
            self.assertTrue(lab.read()["accounts"]["p2-Instagram"]["enabled"])

    def test_http_origin_and_access(self):

        with server(":memory:", 0) as srv:
            self.addCleanup(srv.lab.db.close)
            for origin, key, expected in [
                ("http://other.invalid", "bad", 403),
                ("http://" + srv.host, "bad", 403),
                ("http://other.invalid", next(iter(srv.keys)), 403),
                ("http://" + srv.host, next(iter(srv.keys)), 200),
            ]:
                conn = http.client.HTTPConnection(srv.host, timeout=2)
                conn.request(
                    "POST",
                    "/lab",
                    '{"op":"view"}',
                    {
                        "Origin": origin,
                        "Authorization": key,
                        "Content-Type": "application/json",
                    },
                )
                srv.handle_request()
                response = conn.getresponse()
                self.assertEqual(response.status, expected)
                response.read()
                conn.close()


class LabConnection:
    def __enter__(self):
        self.lab = Lab(":memory:")
        return self.lab

    def __exit__(self, *args):
        self.lab.db.close()
