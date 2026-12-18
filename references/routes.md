# Compare the options available today

Check the current session's tools, the user's stated constraints and the actual app or account. A missing connector here alone does not justify a paid request. If an option is uncertain, label it and explain how to check. Compare incremental cost for the same deliverable.

| Task | Start with | When to evaluate a metered route | Acceptance check |
|---|---|---|---|
| Summarize one file | Included file tools or a local parser | A product must produce a validated record unattended | Check required fields against the source |
| Transcribe 100 recordings | Local sample on the permitted device, included transcription for compatible individual files | An authorized pipeline needs different timing, accuracy, timestamps or speaker handling | Compare errors on a representative, consented sample and extrapolate runtime |
| Review a support chatbot | Codex tests with fictional input and deterministic fixtures | Validate the actual deployed model's response contract in an isolated test | Check schema, correct action and latency with outbound actions disabled |
| Create one illustration | Included image tools when enabled | An application needs automated generation at runtime | Check size, output count and visual requirements |
| Index documents | Local full-text search and existing indexes | Test semantic retrieval when keyword search misses known queries | Compare relevant hits on held-out queries |
| Prepare a voice track | Existing authorized recording or included export, if supported | A product needs reproducible generated audio files | Confirm pronunciation, timing and usage permission |

For audio, distinguish recordings from streaming, transcription from synthesis, and conversational voice from licensed export. Check consent before uploading. For sensitive data, keep processing on the authorized device. Never treat API budget approval as data consent.

## Estimate from current evidence

Use [ChatGPT plans](https://openai.com/chatgpt/pricing/), [API credit eligibility](https://developers.openai.com/api/docs/guides/chatgpt-api-credits/), [models](https://developers.openai.com/api/docs/models/) and [pricing](https://developers.openai.com/api/docs/pricing/). Check the linked organization, covered endpoints, model version, service tier and billable units. Record date and links with the quote. Avoid hard-coded plan benefits, prices, grant sizes and renewal dates.

Run `python3 -B scripts/optimizer.py estimate QUANTITY RATE --per BLOCK --attempts COUNT` per charge component. For example, at a **fictional** USD 2 per million input tokens, 30,000 tokens cost USD 0.06. Run `estimate 30000 2 --per 1000000`. Add output, audio, tools and other applicable costs separately. Use separate maximum quantities for the bound. The calculator rounds up to a millionth of USD. It does not discover prices or enable retries.

For 100 videos with only a file count available, cost cannot be inferred. Ask for duration or obtain aggregate metadata from authorized files locally. Do not upload files just to make an estimate.
