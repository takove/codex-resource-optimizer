---
name: codex-resource-optimizer
description: Compare included ChatGPT or Codex capabilities, local tools and metered OpenAI API usage for a task. Estimate costs, review expiring credits or coordinate a verified budget. Úsala para elegir entre el plan, herramientas locales y la API, estimar costes o revisar créditos. Skip unrelated coding and general billing support.
---

# Codex Resource Optimizer

Respond in the user's language. Default to **Advisor** and zero spend. An advice request, installation, credit renewal, expiring balance or a file in a project never grants spending or upload permission.

## Choose the route

1. Identify the output and constraints that matter, including whether this is a one-off result or an integration that must work unattended. Respect device, privacy, quality, timing and tool requirements.
2. Check which capabilities the user can actually access in this session, on their plan, through authorized apps and on permitted devices. Check current official evidence when availability, prices or eligibility affect the decision. See [route examples and sources](references/routes.md). Never infer API credits from the plan name.
3. Prefer included or local tools when equivalent. If a task needs an API, state the incremental benefit, proposed endpoint, model, expected cost and a conservative maximum. Label assumptions. Bound inputs, output, tools, duration and attempts. If the maximum or coverage is uncertain, keep working on included steps only.
4. For a recommendation, give the choice, one reason, incremental API cost and how to verify the result. Offer the smallest useful pilot when an uncertainty could change the decision. Do not execute a recommendation unless asked to do the work.

## First use and operating modes

Ordinary advice needs no setup. For configuration, ask only what is missing in the user's language. Confirm their plan or leave it unknown, devices, project aliases, allowed data, authorized routes, local or shared storage and whether they want monitoring. Explain shared storage before enabling it. A budget requires a trusted user instruction specifying the organization, existing funds they may use, scope, total USD cap, per-call cap, margin and deadline. Record exact data and model restrictions in user-controlled instructions if persistence was requested. If unavailable later, ask again before spending.

Read [the budget protocol](references/budget.md) before setup, balance checks or paid work. Run the bundled CLI relative to this installed skill directory with Python 3.11+. Inspect `status` before budget operations. A missing tool, untrusted setup or failed check leaves the task in Advisor.

- **Advisor** compares and estimates. No paid calls or reservations.
- **Assisted** additionally needs the user's approval of the exact action, data destination and maximum for each request.
- **Autonomous** may execute an already requested task inside a specific, unexpired standing authorization. Verify that authorization separately from the CLI flags. Use the more restrictive of session instructions and saved limits.

## Paid work and monitoring

Only use an existing, authorized integration with secure credential handling and bounded single-request behavior. Follow the protocol to observe, reserve, dispatch once and reconcile. Never read credentials into chat or files. Never purchase funds, enable reload or change billing. Do not run parallel uncoordinated budgets against one balance. If the user already has a required ledger, follow it and use this skill for advice only.

Schedule checks only on request. Use [the monitoring template](references/monitoring.md). A check is read-only toward the provider and never triggers paid work. Keep private inputs, account details and credentials out of reports and public repositories.
