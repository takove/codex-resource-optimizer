"""Local transactions and opt-in coordination in an existing private GitHub repository."""

import base64
import json
import os
import re
import sqlite3
import subprocess
from contextlib import contextmanager

from budget import Refused, require


def encode(item):
    return json.dumps(item, sort_keys=True, separators=(",", ":"), allow_nan=False)


def github(path, payload=None):
    cmd = ["gh", "api", "--hostname", "github.com", path]
    if payload is not None:
        cmd.extend(["--method", "PUT", "--input", "-"])
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("OPENAI_", "GH_DEBUG", "GIT_TRACE"))
    }
    env["GH_PROMPT_DISABLED"] = "1"
    result = subprocess.run(
        cmd,
        input=encode(payload).encode() if payload else b"",
        capture_output=True,
        timeout=25,
        env=env,
        check=False,
    )
    require(
        result.returncode == 0,
        "GitHub read or write unconfirmed. Check status. Do not dispatch.",
    )
    return json.loads(result.stdout)


class PrivateLedger:
    def __init__(self, name):
        require(
            re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_][A-Za-z0-9_.-]*", name),
            "Expected owner/repository.",
        )
        self.path = "repos/" + name
        self.file = self.path + "/contents/optimizer-ledger.json"

    def verify(self):
        repo = github(self.path)
        require(
            repo.get("private") is True
            and repo.get("visibility") == "private"
            and not repo.get("fork")
            and repo["full_name"].lower() == self.path[6:].lower(),
            "Use a dedicated, non-fork private repository.",
        )

    def load(self):
        self.verify()
        file = github(self.file)
        require(
            file["type"] == "file" and file["encoding"] == "base64",
            "Unsupported ledger.",
        )
        state = json.loads(base64.b64decode(file["content"]))
        return state, file["sha"]

    def save(self, state, sha):
        self.verify()
        payload = {
            "message": "Update credit ledger",
            "content": base64.b64encode(encode(state).encode()).decode(),
        }
        if sha is not None:
            payload["sha"] = sha
        result = github(self.file, payload)
        require(
            result.get("content", {}).get("sha"), "Unconfirmed write. Do not dispatch."
        )


@contextmanager
def transaction(folder, create=False):
    if not create and not (folder / "local.sqlite3").exists():
        raise Refused("No local setup. Start in Advisor.")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "local.sqlite3", timeout=30)
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY, value TEXT)"
        )
        row = db.execute("SELECT value FROM settings WHERE id=1").fetchone()
        settings = json.loads(row[0]) if row else {}
        initial = encode(settings)
        yield settings
        if encode(settings) != initial:
            db.execute(
                "INSERT OR REPLACE INTO settings VALUES (1,?)", (encode(settings),)
            )
        db.commit()
    finally:
        db.close()


def load(settings):
    require("policy" in settings, "Configure a profile first.")
    repo = settings.get("repo")
    if repo:
        remote = PrivateLedger(repo)
        state, sha = remote.load()
    else:
        remote, sha, state = None, None, settings["account"]
    require(
        state["version"] == 1 and state["owner"] == settings["owner"],
        "Ledger version or organization mismatch.",
    )
    # Remote data cannot grant new local spending permissions.
    require(
        state["cap"] == settings["cap"]
        and state["until"] == settings["until"]
        and state["margin"] == settings["margin"],
        "Shared limits changed. Reconcile first.",
    )
    return state, remote, sha
