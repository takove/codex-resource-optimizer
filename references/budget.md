# Budget protocol

All commands use `python3 -B scripts/optimizer.py` from this skill's directory. Windows users can use `py -3` with Python 3.11 or later. The examples use placeholders. Replace them only with verified values. Never pass an API key. Command output is JSON on success. A nonzero exit or missing confirmation means stop before dispatch.

## Set up once

`status` works without a database. `setup --plan unknown` saves an optional Advisor preference. Supported plan labels are hints only. Check `setup --help` for choices.

Obtain explicit authorization before configuring either paid mode. Confirm what counts as eligible funding, the exact project and task scope, endpoints, models, authorized data, currency, budget limits, safety margin and expiration with time zone. Avoid private names. Use an existing, trusted integration that retrieves credentials from the OS credential store or a secret manager restricted to the provider. Never request a key in chat.

```text
setup --mode assisted --plan PLAN --org ORG_ID --project ALIAS --route responses --cap TOTAL_USD --per-call MAX_USD --margin MARGIN_USD --until ISO_TIMESTAMP --authorized
```

Replace `assisted` with `autonomous` only for a standing authorization. Repeat project and route flags as needed. Every listed project can use every listed route within one shared cap. Restrict combinations further in the user instructions. Use routes without the /v1/ prefix. No credentials, requests or content belong in these fields.

The cap is cumulative for the ledger. Increasing it requires authorization of the new **total**, including past spending. Neither an observation nor a renewal resets spending. The positive margin applies to funded balance, separately from the cap. `pause` disables new reservations on this installation, preserving outstanding jobs. Confirm status on all devices if suspending shared use. A previously authorized external operation must be stopped separately.

## Choose storage before the first reservation

Local SQLite in `~/.codex-resource-optimizer/local.sqlite3` is the default. Use one persistent OS account for a local budget. Protect that directory with normal account permissions. Losing or deleting it loses tracking. Do not start fresh against the same balance without reconciliation.

Optional GitHub sharing requires an existing dedicated **private**, initialized, non-fork repository on github.com, trusted participants and authenticated GitHub CLI with contents access on every device. Keep the repository private, with a fixed default branch and no untrusted workflows. Never select the public skill repository. Ask permission to share the organization ID hash, funding and authorization amounts, dates, random reservation IDs, project aliases and costs in Git history. Check for pre-existing conflicting budgets first.

- First device adds `--repo OWNER/REPO` to setup. This creates `optimizer-ledger.json` on the default branch. A second creation fails.
- Other devices add `--repo OWNER/REPO --join` with the same organization, cap, margin and exact deadline string. Keep individual scope and permissions local. Ephemeral workers must rejoin the verified ledger on each fresh installation.
- After explicit renewal approval and reconciliation, repeat setup on one configured device with `--repo OWNER/REPO --renew-shared` and the new limits. Other devices must explicitly rejoin. Use the original storage and organization. Reconfiguration never erases debits or overrun blocks.

GitHub reads check repository visibility. Updates require the last file SHA. On conflict, unconfirmed write or interrupted connection, check the ID in status and the private ledger before taking any action. Never substitute a local ledger. If shared access is unavailable, continue with included tools.

## Observe funding

Check the provider's [organization](https://platform.openai.com/settings/organization/general), [net API credit balance and auto-reload](https://platform.openai.com/settings/organization/billing/overview) and [active credits](https://platform.openai.com/settings/organization/billing/credit-grants) in the authorized signed-in account or through trusted current observations provided by the user. Do not inspect API keys. Confirm renewal from a new active row. Avoid historical totals.

```text
observe ORG_ID NET_USD OBSERVED_AT --reload-off --credit START EXPIRY REMAINING ORIGINAL
```

Repeat `--credit` for every active positive row. Use YYYY-MM-DD dates, USD with a decimal point and the actual observation time with offset, e.g. `2030-02-03T14:00:00-05:00`. With zero net and no positive rows, omit the credit flags. Do not replace a stale timestamp with the current time. Stop if auto-reload is on, the organization is wrong, rows are ambiguous, or net and rows differ by over one cent. Use a fresh observation after corrections. The script trusts the person or agent reading the dashboard.

The calculation takes the lower balance, excludes each credit 24 hours before its expiry date at 00:00 UTC, subtracts held reservations and a margin, and discounts recent costs for one hour against the observation. It also applies a cumulative ceiling and the user cap. New reservations require a reading under five minutes old. If a grant cannot cover the route, or only some balances are authorized, verify the funding order and full coverage independently. The CLI pools all active rows. If restricted funds might be used, **do not dispatch**.

## Reserve one bounded operation

1. Confirm the actual client's organization, covered model and route, data authorization, [price](https://developers.openai.com/api/docs/pricing/) and a conservative bound. Include all billable dimensions. Disable retries, background fan-out and unbounded tool loops. If the client cannot bound the request, stay in Advisor.
2. Run `status` and inspect `max_next`, pending jobs, status and expiry. Use fixed decimals without rounding up the available amount. Run `id` and retain it locally. In Assisted, obtain the user's explicit approval for this one action before adding `--approved`.
3. Run `reserve ID ALIAS ROUTE MAXIMUM_USD --verified` with the required approval flag. These flags attest to checks performed outside the CLI. Never fabricate approval. Require a successful exit, matching `reserved` ID and a future `dispatch_before`.
4. Dispatch **once** via the user's authorized integration before the deadline, for exactly that reservation. The script itself sends no OpenAI requests. Expired or uncertain writes should never trigger dispatch. Never replay an uncertain request.
5. Verify the cost from usage and applicable pricing or billing, then run `settle ID ACTUAL_USD --reconciled`. Round costs up to six decimals. Settle zero only with evidence of no charge. If uncertain, keep the reservation open. Recheck `status`. An overrun blocks new reservations for investigation. Leave the block in place until a human reviews the discrepancy.

This is cooperative accounting. Delayed billing, competing clients, manual changes, broken integrations and incorrect estimates can cause charges. A reservation is not a provider spending limit. See [prepaid billing](https://help.openai.com/en/articles/8264644-setting-up-and-managing-prepaid-api-billing).
