import base64
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import budget as b
import optimizer as cli
import storage

T = datetime(2030, 2, 3, 12, tzinfo=UTC)
END = "2030-03-15T00:00:00Z"
ORG = "org-example"
ROWS = " --credit 2030-02-01 2030-03-01 8 10 --credit 2030-01-01 2030-05-01 2 5"
OBS = f"observe {ORG} 10 {T.isoformat()} --reload-off" + ROWS
SETUP = (
    f"setup --mode assisted --org {ORG} --cap 12 --per-call 9 --until {END}"
    " --project demo --route responses --authorized"
)
RES = "reserve " + "a" * 32 + " demo responses 2 --verified"
CLOSE = "settle " + "a" * 32 + " 0.40 --reconciled"
REPO = " --repo sample/test-budget"


def call(folder, command):
    return cli.run(cli.parser().parse_args(command.split()), folder)


class Local(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.path = Path(td.name) / "state"
        self.clock = patch.object(cli, "now", return_value=T)
        self.time = self.clock.start()
        self.addCleanup(self.clock.stop)

    def run_cli(self, command):
        return call(self.path, command)

    def ready(self, setup=SETUP):
        self.run_cli(setup)
        self.run_cli(OBS)

    def test_advisor_no_files_no_network(self):
        with patch("subprocess.run", side_effect=AssertionError):
            self.assertEqual(self.run_cli("status")["mode"], "advisor")
            self.assertEqual(self.run_cli("demo")["after"], "8.600000")
            self.assertFalse(self.path.exists())
            self.run_cli("setup --plan plus")
            with self.assertRaises(b.Refused):
                self.run_cli(RES + " --approved")
            with self.assertRaises(b.Refused):
                self.run_cli(OBS)

    def test_real_entrypoint(self):
        run = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts/optimizer.py"), "demo"],
            capture_output=True,
            check=True,
            cwd=self.path.parent,
        )
        self.assertEqual(json.loads(run.stdout)["reserved"], "7.000000")

    def test_costs_round_up(self):
        self.assertEqual(
            self.run_cli("estimate 1000 2 --per 1000000 --attempts 3")["estimated_usd"],
            "0.006000",
        )
        self.assertEqual(
            self.run_cli("estimate 1 0.1 --per 1000000")["estimated_usd"], "0.000001"
        )
        for term in ["NaN", "0.0000001", "1e3", "-1", "inf", "1,5"]:
            with self.assertRaises(b.Refused):
                self.run_cli("estimate 1 " + term)

    def test_consent_and_scope(self):
        with self.assertRaises(b.Refused):
            self.run_cli(SETUP.replace("--authorized", ""))
        self.ready()
        for cmd in [
            RES,
            RES.replace("demo", "other") + " --approved",
            RES.replace("responses", "audio/speech") + " --approved",
        ]:
            with self.assertRaises(b.Refused):
                self.run_cli(cmd)
        self.assertEqual(self.run_cli("status")["pending"], "0.000000")

    def test_assisted_settle_and_reuse(self):
        self.ready()
        self.run_cli(RES + " --approved")
        self.assertEqual(self.run_cli("status")["available"], "7.000000")
        self.assertEqual(self.run_cli(CLOSE)["available"], "8.600000")
        for cmd in (CLOSE, RES + " --approved"):
            with self.assertRaises(b.Refused):
                self.run_cli(cmd)

    def test_autonomous_cap_and_pause(self):
        conf = SETUP.replace("assisted", "autonomous").replace(
            "--cap 12 --per-call 9", "--cap 2 --per-call 2"
        )
        self.ready(conf)
        self.run_cli(RES)
        self.run_cli("pause")
        self.assertEqual(self.run_cli("status")["max_next"], "0.000000")
        with self.assertRaises(b.Refused):
            self.run_cli(RES + " --approved")
        self.run_cli(CLOSE)
        self.run_cli(conf)
        self.assertEqual(self.run_cli("status")["max_next"], "1.600000")

    def test_wrong_org_rows_and_dates(self):
        self.ready()
        later = OBS.replace(T.isoformat(), (T + timedelta(seconds=1)).isoformat())
        self.time.return_value = T + timedelta(seconds=1)
        for cmd in (
            OBS,
            later.replace(ORG, "org-wrong"),
            later.replace(" 10 ", " 10.02 ", 1),
            later.replace("2030-02-01", "2030-02-05"),
            later.replace("2030-03-01", "2030-02-03"),
            later.replace(" 8 10", " 9 10").replace(" 2 5", " 1 5"),
            later.replace(" 10 ", " 18 ", 1) + " --credit 2030-02-01 2030-03-01 8 10",
        ):
            with self.assertRaises(b.Refused):
                self.run_cli(cmd)
        self.assertEqual(
            self.run_cli(later.replace(" 10 ", " 9.99 ", 1))["available"], "8.990000"
        )

    def test_expiry_and_lag(self):
        self.ready()
        self.run_cli(RES + " --approved")
        self.run_cli(CLOSE)
        for interval in (timedelta(minutes=5), timedelta(hours=2)):
            self.time.return_value = T + interval
            self.assertEqual(self.run_cli("status")["available"], "0.000000")
            result = self.run_cli(
                OBS.replace(T.isoformat(), self.time.return_value.isoformat())
            )
            self.assertEqual(result["available"], "8.600000")
        self.time.return_value = b.timepoint("2030-02-28T00:00:00Z")
        r = self.run_cli(OBS.replace(T.isoformat(), self.time.return_value.isoformat()))
        self.assertEqual(r["available"], "1.000000")
        self.time.return_value = b.timepoint(END)
        self.assertEqual(self.run_cli("status")["status"], "authorization_expired")

    def test_pending_survives_new_reading(self):
        self.ready()
        self.run_cli(RES + " --approved")
        self.time.return_value = T + timedelta(hours=25)
        result = self.run_cli(
            OBS.replace(T.isoformat(), self.time.return_value.isoformat())
        )
        self.assertTrue(result["open_jobs"]["a" * 32]["over_24h"])
        self.assertEqual(result["available"], "7.000000")
        self.assertEqual(self.run_cli(CLOSE.replace("0.40", "3"))["status"], "overrun")

    def test_concurrent(self):
        self.ready()

        def attempt(i):
            try:
                self.run_cli(f"reserve {i:032x} demo responses 2 --approved --verified")
                return True
            except b.Refused:
                return False

        with ThreadPoolExecutor(6) as pool:
            self.assertEqual(sum(pool.map(attempt, range(6))), 4)
        self.assertEqual(self.run_cli("status")["pending"], "8.000000")

    def test_renewal_keeps_all_debits_and_rejects_extra(self):
        self.ready()
        self.run_cli(RES + " --approved")
        self.run_cli(CLOSE)
        self.time.return_value = T + timedelta(hours=2)
        self.run_cli(SETUP.replace("--cap 12", "--cap 20"))
        result = self.run_cli(
            OBS.replace(T.isoformat(), self.time.return_value.isoformat())
        )
        self.assertEqual(result["available"], "8.600000")
        self.assertEqual(result["max_next"], "8.600000")

    def test_network_timeout_at_commit(self):
        fake = FakeGitHub()
        with patch.object(storage, "github", side_effect=fake):
            self.ready(SETUP + REPO)
            self.time.side_effect = [T, T + timedelta(minutes=6)]
            with self.assertRaises(b.Refused):
                self.run_cli(RES + " --approved")
            self.time.side_effect = None
            self.assertEqual(self.run_cli("status")["pending"], "2.000000")

    def test_fail_closed_on_public_repository(self):
        fake = FakeGitHub()
        fake.private = False
        with patch.object(storage, "github", side_effect=fake):
            with self.assertRaises(b.Refused):
                self.run_cli(SETUP + REPO)
            self.assertIsNone(fake.data)

    def test_no_authorization_from_credit_renewal(self):
        self.ready(SETUP.replace("--cap 12 --per-call 9", "--cap 2 --per-call 2"))
        self.run_cli(RES + " --approved")
        self.run_cli(CLOSE)
        self.time.return_value = b.timepoint("2030-03-02T00:00:00Z")
        r = self.run_cli(
            f"observe {ORG} 12 2030-03-02T00:00:00Z --reload-off --credit 2030-03-01 2030-04-01 10 10 --credit 2030-01-01 2030-05-01 2 5"
        )
        self.assertEqual(r["available"], "1.600000")

    def test_github(self):
        fake = FakeGitHub()
        other = self.path.parent / "other"
        with patch.object(storage, "github", side_effect=fake):
            self.ready(SETUP + REPO)
            call(other, SETUP + REPO + " --join")
            self.run_cli(RES + " --approved")
            self.assertEqual(call(other, "status")["pending"], "2.000000")
            with self.assertRaises(b.Refused):
                self.run_cli(SETUP + REPO + " --renew-shared")
            call(other, CLOSE)
            updated = SETUP.replace("--cap 12", "--cap 13") + REPO
            self.run_cli(updated + " --renew-shared")
            with self.assertRaises(b.Refused):
                call(other, "status")
            call(other, updated + " --join")
            self.assertEqual(call(other, "status")["spent"], "0.400000")
            self.assertNotIn(ORG, base64.b64decode(fake.data).decode())
            fake.private = False
            with self.assertRaises(b.Refused):
                call(other, "status")

    def test_conflict_no_fallback(self):
        fake = FakeGitHub()
        with patch.object(storage, "github", side_effect=fake):
            self.ready(SETUP + REPO)
            fake.conflict = True
            with self.assertRaises(b.Refused):
                self.run_cli(RES + " --approved")
            self.assertEqual(self.run_cli("status")["pending"], "0.000000")
            with closing(sqlite3.connect(self.path / "local.sqlite3")) as db:
                self.assertNotIn(
                    "account",
                    json.loads(db.execute("SELECT value FROM settings").fetchone()[0]),
                )


class FakeGitHub:
    def __init__(self):
        self.private = True
        self.data = None
        self.conflict = False
        self.sha = None

    def __call__(self, path, payload=None):
        if path == "repos/sample/test-budget":
            return {
                "private": self.private,
                "visibility": "private",
                "fork": False,
                "full_name": "sample/test-budget",
            }
        if payload is None:
            return {
                "type": "file",
                "encoding": "base64",
                "content": self.data,
                "sha": self.sha,
            }
        if self.conflict or self.sha != payload.get("sha"):
            raise b.Refused("conflict")
        self.data = payload["content"]
        self.sha = str(int(self.sha or "0") + 1)
        return {"content": {"sha": self.sha}}
