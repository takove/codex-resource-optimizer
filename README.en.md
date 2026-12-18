# Codex Resource Optimizer

**Compare your subscription, local tools and OpenAI API credits for the task at hand.**

[Español](README.md) · [Download v1.0.0](https://github.com/takove/codex-resource-optimizer/releases/download/v1.0.0/codex-resource-optimizer.zip) · [MIT license](LICENSE)

Start with a recommendation. No API key, credits or paid plan required. The skill helps Codex compare quality, privacy, time and additional cost based on the capabilities you actually have.

## Install

Extract the ZIP so the skill file is at `~/.agents/skills/codex-resource-optimizer/SKILL.md`. On Windows, start in `%USERPROFILE%`. Keep a copy of any previous installation before upgrading.

Alternatively, use Git from macOS, Linux or Windows PowerShell.

```sh
git clone --depth 1 --branch v1.0.0 https://github.com/takove/codex-resource-optimizer.git "$HOME/.agents/skills/codex-resource-optimizer"
```

Open Codex and restart it if needed. See [Codex skill locations](https://learn.chatgpt.com/docs/build-skills).

```text
$codex-resource-optimizer Compare my plan, local processing and the API
for captioning 100 videos. What information is missing for a cost estimate?
How would you evaluate quality? Do not upload files or spend credits.
```

Expect Codex to ask for duration or offer to measure it locally with permission. A file count alone cannot establish cost.

## Operating modes

| Mode | Behavior | Spending permission |
|---|---|---|
| **Advisor** · default | Compare and estimate | None |
| **Assisted** | Reserve before using an authorized integration | Explicit approval per request |
| **Autonomous** | Perform a requested task through that integration | A prior grant specifying scope, limits and expiry |

Try `$codex-resource-optimizer help me set up an Advisor profile`. For paid modes specify projects, routes, authorized data, funding, limits and a deadline. Installation grants no permission and schedules nothing. Stay in Advisor if an existing mandatory ledger manages your spending.

## Offline demo

Advice works through instructions alone. The optional CLI uses Python 3.11+ and the standard library. Run from the skill folder. On Windows replace `python3` with `py -3`.

```sh
python3 -B scripts/optimizer.py demo
python3 -B scripts/optimizer.py estimate 30000 2 --per 1000000
python3 -B -m unittest discover -s tests -v
```

The demo starts with USD 10 in fictional credits and leaves a USD 1 margin. Reserving USD 2 leaves USD 7. Settling at USD 0.40 leaves USD 8.60. The example estimate is USD 0.06 using a fictional rate of USD 2 per million units. These commands use no live account or network. Tests simulate GitHub.

## Boundaries

- SQLite stores the budget outside the skill. Optional coordination uses GitHub CLI and your own dedicated private repository. Never use this public repository for financial data.
- You or the session verify dashboard balances, coverage and prices. The CLI does not fetch OpenAI billing data. Observations last up to five minutes. Credit renewals do not increase authorization.
- The budget CLI handles no OpenAI keys or inference. Codex needs an existing authorized integration to execute real requests. Uncertain charges keep their reservations.
- This cooperative ledger cannot prevent provider charges, external usage or estimation errors. Never include private ledgers, credentials or billing screenshots in public issues.

[Budget protocol](references/budget.md) · [Examples and sources](references/routes.md) · [Optional monitoring](references/monitoring.md) · [Skill instructions](SKILL.md)

Independent community project. Unaffiliated with OpenAI.
