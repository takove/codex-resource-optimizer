"""Pure budget operations. USD amounts are integers in millionths of a dollar."""

import hashlib
import re
from datetime import UTC, datetime, timedelta
from decimal import Decimal

UNIT = 1_000_000
FRESH = timedelta(minutes=5)
LAG = timedelta(hours=1)
ROUTES = (
    "responses",
    "chat/completions",
    "audio/transcriptions",
    "audio/speech",
    "images/generations",
    "embeddings",
    "moderations",
)


class Refused(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def usd(value):
    require(
        isinstance(value, str) and re.fullmatch(r"[0-9]{1,8}(\.[0-9]{1,6})?", value),
        "Use nonnegative USD with a decimal point and up to six decimals.",
    )
    return int(Decimal(value) * UNIT)


def fmt(n):
    return f"{Decimal(n) / UNIT:.6f}"


def timepoint(value):
    try:
        t = datetime.fromisoformat(
            value.removesuffix("Z") + ("+00:00" if value.endswith("Z") else "")
        )
        require(t.tzinfo is not None, "Include an explicit UTC offset.")
        return t.astimezone(UTC)
    except (ValueError, AttributeError, OverflowError):
        raise Refused(
            "Use ISO 8601 with offset, for example 2030-05-01T12:00:00Z."
        ) from None


def org_hash(org):
    require(
        re.fullmatch(r"org-[A-Za-z0-9_-]{3,128}", org or ""), "Check organization ID."
    )
    return hashlib.sha256(org.encode()).hexdigest()


def alias(project):
    require(
        re.fullmatch(r"[a-z][a-z0-9_-]{0,30}", project or "")
        and not project.startswith(("sk-", "org-")),
        "Use a short, non-sensitive project alias.",
    )
    return project


def new_account(org, cap, margin, until, now):
    require(
        0 < margin and 0 < cap and timepoint(until) > now,
        "Choose a positive margin and cap, and a future authorization deadline.",
    )
    return {
        "version": 1,
        "owner": org_hash(org),
        "cap": cap,
        "margin": margin,
        "until": until,
        "jobs": {},
        "snapshot": None,
        "blocked": False,
        "ceiling": None,
    }


def totals(state):
    spent = pending = 0
    for job in state["jobs"].values():
        if job["actual"] is None:
            pending += job["maximum"]
        else:
            spent += job["actual"]
    return spent, pending


def observe(state, org, net, rows, stamp, now, reload_off):
    require(org_hash(org) == state["owner"], "Wrong organization.")
    require(reload_off, "Verify that automatic reload is off.")
    seen = timepoint(stamp)
    require(
        timedelta() <= now - seen < FRESH,
        "Observation must be less than five minutes old.",
    )
    previous = state["snapshot"]
    if previous:
        require(seen > timepoint(previous["at"]), "Stale or repeated observation.")
    require(net % 10000 == 0, "Use cents for dashboard observations.")
    grants = {}
    for start, end, remaining, original in rows:
        try:
            begin = datetime.strptime(start, "%Y-%m-%d").date()
            expiry = datetime.strptime(end, "%Y-%m-%d").date()
        except ValueError:
            raise Refused("Use YYYY-MM-DD for credit dates.") from None
        require(
            str(begin) == start
            and str(expiry) == end
            and begin <= seen.date() < expiry,
            "Include only active credits. Dates use UTC.",
        )
        left, total = usd(remaining), usd(original)
        require(
            0 < left <= total and left % 10000 == total % 10000 == 0,
            "Invalid credit amount.",
        )
        key = f"{start}/{end}/{total}"
        require(key not in grants, "Indistinguishable grants. Reconcile manually.")
        if previous and key in previous["grants"]:
            require(
                left <= previous["grants"][key], "Existing credit increased. Review it."
            )
        grants[key] = left
    combined = sum(grants.values())
    require(
        bool(grants) == (net > 0) and abs(combined - net) <= 10000,
        "Net balance and all positive credits must match within one cent.",
    )
    ceiling = min(net, combined) + totals(state)[0]
    if previous:
        added = sum(v for k, v in grants.items() if k not in previous["grants"])
        ceiling = min(ceiling, state["ceiling"] + added)
    state["ceiling"] = ceiling
    state["snapshot"] = {"at": stamp, "net": net, "grants": grants}


def availability(state, now):
    snap = state["snapshot"]
    deadline = timepoint(state["until"])
    if state["blocked"]:
        return 0, "overrun", deadline
    if now >= deadline:
        return 0, "authorization_expired", deadline
    if not snap:
        return 0, "no_observation", deadline
    seen = timepoint(snap["at"])
    deadline = min(deadline, seen + FRESH)
    if not seen <= now < deadline:
        return 0, "refresh_balance", deadline
    # Each credit stops contributing 24 hours before midnight UTC on its expiry date.
    excluded = 0
    for key, left in snap["grants"].items():
        cutoff = timepoint(key.split("/")[1] + "T00:00:00Z") - timedelta(days=1)
        if now >= cutoff:
            excluded += left
        else:
            deadline = min(deadline, cutoff)
    lag = sum(
        j["actual"]
        for j in state["jobs"].values()
        if j["actual"] is not None and timepoint(j["closed"]) >= seen - LAG
    )
    spent, pending = totals(state)
    funded = min(snap["net"], sum(snap["grants"].values())) - excluded
    safe = (
        min(
            state["cap"] - spent,
            state["ceiling"] - spent - state["margin"],
            funded - lag - state["margin"],
        )
        - pending
    )
    return max(0, safe), "ready" if safe > 0 else "no_headroom", deadline


def reserve(state, policy, ident, project, route, amount, now, verified, approved):
    require(policy["mode"] in ("assisted", "autonomous"), "Advisor cannot reserve.")
    require(
        verified and (policy["mode"] == "autonomous" or approved),
        "Missing verification or per-request user approval.",
    )
    require(
        project in policy["projects"] and route in policy["routes"],
        "Outside approved scope.",
    )
    require(
        re.fullmatch("[0-9a-f]{32}", ident) and ident not in state["jobs"],
        "Invalid or previously used ID. Check status before continuing.",
    )
    available, reason, deadline = availability(state, now)
    require(reason == "ready", reason)
    require(
        0 < amount <= min(policy["per_call"], available),
        "Amount exceeds a limit or is zero.",
    )
    state["jobs"][ident] = {
        "project": alias(project),
        "maximum": amount,
        "actual": None,
        "at": now.isoformat(),
        "deadline": deadline.isoformat(),
    }
    return deadline


def settle(state, ident, amount, now, reconciled):
    job = state["jobs"].get(ident)
    require(
        reconciled and job and job["actual"] is None, "Verify actual cost and open ID."
    )
    require(amount >= 0, "Negative cost.")
    job.update(actual=amount, closed=now.isoformat())
    if amount > job["maximum"]:
        state["blocked"] = True


def report(state, policy, now):
    safe, reason, deadline = availability(state, now)
    spent, pending = totals(state)
    snap = state["snapshot"]
    open_jobs = {
        k: {
            "project": j["project"],
            "maximum": fmt(j["maximum"]),
            "at": j["at"],
            "over_24h": now - timepoint(j["at"]) > timedelta(days=1),
        }
        for k, j in state["jobs"].items()
        if j["actual"] is None
    }
    projects = {}
    for j in state["jobs"].values():
        name = j["project"]
        projects[name] = projects.get(name, 0) + (j["actual"] or 0)
    grants = []
    for key, value in (snap or {}).get("grants", {}).items():
        start, end, _ = key.split("/")
        days = (timepoint(end + "T00:00:00Z").date() - now.date()).days
        grants.append(
            {"start": start, "expires": end, "days": days, "observed": fmt(value)}
        )
    return {
        "mode": policy["mode"],
        "plan": policy["plan"],
        "projects": policy["projects"],
        "routes": policy["routes"],
        "until": state["until"],
        "cap": fmt(state["cap"]),
        "margin": fmt(state["margin"]),
        "per_call": fmt(policy["per_call"]),
        "observed_at": snap["at"] if snap else None,
        "net": fmt(snap["net"]) if snap else None,
        "credits": sorted(grants, key=lambda g: g["expires"]),
        "spent": fmt(spent),
        "by_project": {p: fmt(v) for p, v in projects.items()},
        "pending": fmt(pending),
        "open_jobs": open_jobs,
        "status": reason,
        "available": fmt(safe),
        "max_next": fmt(min(policy["per_call"], safe))
        if policy["mode"] != "advisor"
        else fmt(0),
        "check_before": deadline.isoformat() if reason == "ready" else None,
    }
