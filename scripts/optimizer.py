#!/usr/bin/env python3
"""Budget CLI. No OpenAI credential or chargeable request is handled here."""

import argparse
import json
import os
import secrets
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime
from decimal import ROUND_CEILING, Decimal, localcontext
from pathlib import Path

import budget as b
from storage import PrivateLedger, load, transaction


def now():
    return datetime.now(UTC)


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = p.add_subparsers(dest="command", required=True, parser_class=ExactParser)
    sub.add_parser("status", help="Read status. Defaults to Advisor without setup.")
    sub.add_parser("id", help="Create a one-use reservation ID.")
    sub.add_parser(
        "pause", help="Switch this installation to Advisor. Keep all reservations."
    )
    sub.add_parser("demo", help="Run a synthetic example entirely in memory.")
    cost = sub.add_parser(
        "estimate", help="Quote one price component in USD, rounded up."
    )
    cost.add_argument("quantity")
    cost.add_argument("rate", help="USD per block, supplied by the caller")
    cost.add_argument("--per", default="1", help="Units per price block")
    cost.add_argument("--attempts", type=int, default=1)
    setup = sub.add_parser(
        "setup", help="Save a local policy. Paid modes require explicit consent."
    )
    setup.add_argument(
        "--mode", choices=("advisor", "assisted", "autonomous"), default="advisor"
    )
    setup.add_argument(
        "--plan",
        choices=(
            "unknown",
            "free",
            "go",
            "plus",
            "pro",
            "business",
            "enterprise",
            "edu",
            "other",
        ),
        default="unknown",
    )
    setup.add_argument("--org")
    setup.add_argument("--project", action="append", default=[])
    setup.add_argument("--route", choices=b.ROUTES, action="append", default=[])
    setup.add_argument(
        "--cap", help="Total authorized USD for this ledger, including previous usage"
    )
    setup.add_argument("--per-call")
    setup.add_argument("--margin", default="1")
    setup.add_argument("--until", help="Authorization end in ISO 8601 with UTC offset")
    setup.add_argument("--repo", help="Optional dedicated private GitHub owner/repo")
    setup.add_argument(
        "--join", action="store_true", help="Join an existing private ledger"
    )
    setup.add_argument(
        "--renew-shared",
        action="store_true",
        help="Explicitly change shared limits, keeping cumulative costs.",
    )
    setup.add_argument("--authorized", action="store_true")
    balance = sub.add_parser(
        "observe", help="Record verified net and all positive active balances."
    )
    balance.add_argument("org")
    balance.add_argument("net")
    balance.add_argument(
        "at", help="Actual observation time in ISO 8601 with UTC offset"
    )
    balance.add_argument(
        "--credit",
        nargs=4,
        action="append",
        default=[],
        metavar=("START", "EXPIRY", "LEFT", "TOTAL"),
    )
    balance.add_argument("--reload-off", action="store_true", required=True)
    reserve = sub.add_parser("reserve")
    reserve.add_argument("id")
    reserve.add_argument("project")
    reserve.add_argument("route", choices=b.ROUTES)
    reserve.add_argument("maximum")
    reserve.add_argument("--verified", action="store_true", required=True)
    reserve.add_argument("--approved", action="store_true")
    settle = sub.add_parser("settle")
    settle.add_argument("id")
    settle.add_argument("actual")
    settle.add_argument("--reconciled", action="store_true", required=True)
    return p


class ExactParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)


def setup(settings, a):
    if a.mode == "advisor":
        b.require(
            not (
                a.repo
                or a.join
                or a.renew_shared
                or a.org
                or a.cap
                or a.per_call
                or a.until
            ),
            "Advisor needs no financial settings.",
        )
        if "policy" in settings:
            settings["policy"]["mode"] = "advisor"
            settings["policy"]["plan"] = a.plan
        else:
            settings["plan"] = a.plan
        return {"mode": "advisor", "plan": a.plan}
    b.require(
        a.authorized
        and a.project
        and a.route
        and a.org
        and a.until
        and a.cap
        and a.per_call,
        "Need user consent, organization, project, route, deadline and both limits.",
    )
    cap, per_call, margin = b.usd(a.cap), b.usd(a.per_call), b.usd(a.margin)
    b.require(
        0 < per_call <= cap and (not a.join or a.repo),
        "Check per-call limit or --join.",
    )
    policy = {
        "mode": a.mode,
        "plan": a.plan,
        "projects": [b.alias(p) for p in a.project],
        "routes": a.route,
        "per_call": per_call,
    }
    state = b.new_account(a.org, cap, margin, a.until, now())
    b.require(
        not a.renew_shared or (a.repo and not a.join and "policy" in settings),
        "Renew from a configured installation. Do not combine with --join.",
    )
    if "policy" in settings:
        b.require(
            settings.get("repo") == a.repo and settings["owner"] == state["owner"],
            "Cannot switch account or storage within an active ledger.",
        )
        if a.join:
            state, _ = PrivateLedger(a.repo).load()
            b.require(
                state["version"] == 1 and state["owner"] == settings["owner"],
                "Wrong ledger.",
            )
            b.require(
                (state["cap"], state["margin"], state["until"])
                == (cap, margin, a.until),
                "Confirm the exact shared limits.",
            )
        elif a.renew_shared:
            state, remote, sha = load(settings)
            b.require(
                not b.totals(state)[1], "Reconcile open reservations before renewal."
            )
            state.update(cap=cap, margin=margin, until=a.until)
            remote.save(state, sha)
        else:
            state, remote, sha = load(settings)
        if a.repo:
            b.require(
                (state["cap"], state["margin"], state["until"])
                == (cap, margin, a.until),
                "Use matching limits or explicitly authorize renewal.",
            )
        else:
            state.update(cap=cap, margin=margin, until=a.until)
            # Reauthorization must never reset the accumulated ceiling or jobs.
    elif a.repo:
        remote = PrivateLedger(a.repo)
        if a.join:
            shared, _ = remote.load()
            b.require(
                all(
                    shared[k] == state[k]
                    for k in ("version", "owner", "cap", "margin", "until")
                ),
                "Shared account or limits do not match.",
            )
            state = shared
        else:
            remote.save(state, None)
    settings.update(
        owner=state["owner"],
        policy=policy,
        cap=cap,
        until=a.until,
        margin=margin,
        repo=a.repo,
    )
    if not a.repo:
        settings["account"] = state
    return {
        "mode": a.mode,
        "plan": a.plan,
        "storage": "github" if a.repo else "local",
        "cap": b.fmt(cap),
        "until": a.until,
    }


def demo():
    t = b.timepoint("2030-02-01T12:00:00Z")
    account = b.new_account(
        "org-demo", b.usd("12"), b.usd("1"), "2030-03-01T00:00:00Z", t
    )
    policy = {
        "mode": "assisted",
        "plan": "unknown",
        "projects": ["sample"],
        "routes": ["responses"],
        "per_call": b.usd("2"),
    }
    b.observe(
        account,
        "org-demo",
        b.usd("10"),
        [
            ["2030-02-01", "2030-03-01", "8", "8"],
            ["2030-01-01", "2030-06-01", "2", "2"],
        ],
        t.isoformat(),
        t,
        True,
    )
    values = [b.fmt(b.availability(account, t)[0])]
    b.reserve(
        account, policy, "a" * 32, "sample", "responses", b.usd("2"), t, True, True
    )
    values.append(b.fmt(b.availability(account, t)[0]))
    b.settle(account, "a" * 32, b.usd("0.40"), t, True)
    values.append(b.fmt(b.availability(account, t)[0]))
    return {
        "simulation": True,
        "before": values[0],
        "reserved": values[1],
        "after": values[2],
    }


def run(a, folder):
    cmd = a.command
    if cmd == "demo":
        return demo()
    if cmd == "id":
        return {"id": secrets.token_hex(16)}
    if cmd == "estimate":
        for n in (a.quantity, a.rate, a.per):
            b.usd(n)
        b.require(
            1 <= a.attempts <= 1000 and Decimal(a.per) > 0, "Invalid attempts or block."
        )
        with localcontext() as ctx:
            ctx.prec = 60
            cost = Decimal(a.quantity) * Decimal(a.rate) * a.attempts / Decimal(a.per)
            return {
                "estimated_usd": str(
                    cost.quantize(Decimal("0.000001"), rounding=ROUND_CEILING)
                )
            }
    if cmd == "status" and not (folder / "local.sqlite3").exists():
        return {"mode": "advisor", "plan": "unknown", "max_next": "0.000000"}
    with transaction(folder, create=cmd == "setup") as settings:
        if cmd == "setup":
            return setup(settings, a)
        if cmd == "pause":
            if "policy" in settings:
                settings["policy"]["mode"] = "advisor"
            return {"mode": "advisor"}
        if cmd == "status" and "policy" not in settings:
            return {
                "mode": "advisor",
                "plan": settings.get("plan", "unknown"),
                "max_next": "0.000000",
            }
        policy = settings.get("policy", {})
        if cmd in ("reserve", "observe"):
            b.require(
                policy.get("mode") in ("assisted", "autonomous"),
                "Advisor cannot write a budget.",
            )
        state, remote, sha = load(settings)
        t = now()
        if cmd == "status":
            return b.report(state, policy, t)
        if cmd == "observe":
            b.observe(state, a.org, b.usd(a.net), a.credit, a.at, t, a.reload_off)
        if cmd == "reserve":
            deadline = b.reserve(
                state,
                policy,
                a.id,
                a.project,
                a.route,
                b.usd(a.maximum),
                t,
                a.verified,
                a.approved,
            )
        if cmd == "settle":
            b.settle(state, a.id, b.usd(a.actual), t, a.reconciled)
        if remote:
            remote.save(state, sha)
    if cmd == "reserve":
        b.require(
            t <= now() < deadline,
            "Reservation held but expired during write. Do not dispatch.",
        )
        return {
            "reserved": a.id,
            "maximum": a.maximum,
            "dispatch_before": deadline.isoformat(),
        }
    return b.report(state, policy, now())


if __name__ == "__main__":
    os.umask(0o077)
    try:
        print(
            json.dumps(
                run(parser().parse_args(), Path.home() / ".codex-resource-optimizer"),
                indent=2,
            )
        )
    except b.Refused as exc:
        sys.exit(str(exc))
    except (
        ValueError,
        OSError,
        TypeError,
        KeyError,
        AttributeError,
        sqlite3.Error,
        subprocess.SubprocessError,
    ):
        sys.exit("Unconfirmed state. Do not dispatch. Check status before any retry.")
