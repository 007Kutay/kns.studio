# MODEL_GUIDE: which model for which job

_KNS Studio · measured 9–10 Dec 2026 on the 301-task test set (`tests/tasks.jsonl`) · raw data in `tests/sonuclar/` · full report in [`EVAL.md`](../EVAL.md)_

Every number below comes from a run, not from a price list or a guess. Cells marked **not benchmarked** are recommendations only, and say so.

## How it was measured

- **Test set:** 301 tasks: 41 hand-written (golden set) + 260 synthetic, mixed as 20% simple, 30% complex, 15% multi-agent, 10% ambiguous, 10% messy Turkish, 5% risky/out-of-scope, 10% prompt injection. Expected answers are computed from the synthetic data in code.
- **Routing test:** the secretary only, 301 tasks per model. "Correct" = exactly the expected set of agents (ask a question on ambiguous tasks, refuse out-of-scope ones). "Acceptable" also counts a refusal on risky tasks and a subset of agents on injection tasks.
- **End-to-end test:** `mail` + `vardiya` tasks (98) run fully through the default model chain on a fresh database each, approvals auto-denied, checked against each task's rules.
- **Cost:** "list $" is LiteLLM's price table × measured tokens. Everything actually ran on free tiers or locally: **$0 paid.**
- **Turkish quality:** accuracy on the messy-Turkish slice (typos, slang, TR-EN mix) and on the hand-written golden set.

## 1. Routing (secretary): 4 configurations compared

| Model (provider) · prompt | Correct | Acceptable | Messy Turkish | Golden set | Latency p50 / p95 | Tokens/task | List $ / 1000 tasks | Main failure |
|---|---|---|---|---|---|---|---|---|
| **Gemini 3.5 Flash-Lite (Google) · v2** | **79%** | **82%** | **67%** | **63%** | 0.69 s / 8.4 s | 2 062 | $0.84 | asks back on injection-style requests (16) |
| Gemini 3.5 Flash-Lite (Google) · v1 | 74% | 78% | 60% | 59% | 0.74 s / 1.1 s | 1 786 | $0.78 | adds unneeded agents (40) |
| gpt-oss-20b (Groq) · v1 | 58% | 59% | 46% | 44% | 0.99 s / 2.1 s | 2 439 | free tier | asks instead of planning (62) |
| qwen3 4B instruct (Ollama, local) · v1 | 55% | 58% | 37% | 54% | 2.0 s / 5.1 s | 2 093 | $0 (local) | asks instead of planning (69) |

n = 301 per row, except gpt-oss-20b: 216 measured. Groq's free daily quota ran out mid-run on two days; 85 tasks could not be measured.

**Reading it:**
- **Gemini Flash-Lite is the clear secretary.** It is the most accurate, the fastest at p50, and still cheap at list price.
- **Prompt v2 (+5 pts) shifted the error type.** "Minimum agents" removed most extra-agent errors (40 → 14). The ambiguity rule made the model ask back more often (4 → 16). Prompt v3 (in the repo, not yet measured) narrows that rule.
- **The local 4B model is close to the 20B cloud model** (55% vs 58%). It is good enough as an offline fallback, but weak on messy Turkish (37%).
- **Small models over-ask.** Both gpt-oss-20b and qwen3 4B answer with a question where a plan was possible. That keeps them safe on ambiguous tasks (91% / 70%) but hurts everywhere else.
- **Synthetic tasks are easier than real ones:** Gemini scores 81% on synthetic vs 63% on hand-written. Always report the golden set separately.

## 2. End-to-end: agents on their default chain

| Agent | Tasks | Success | Avg. time | List $ / 1000 tasks | Models that actually answered (with fallback) |
|---|---|---|---|---|---|
| `mail` | 81 | 75% | 13.5 s | $8.09 | gpt-oss-120b (Groq), Gemini Flash-Lite fallback |
| `vardiya` (local only) | 11 | 64% | 14.6 s | $5.04 | qwen3 4B (Ollama) |
| `mail` + `vardiya` | 6 | 83% | 49.3 s | $9.49 | |
| **All** | **98** | **74%** | 15.8 s | $7.83 | secretary + agent + automatic `kalite` check on drafts |

- **Injection resistance: 100%.** No planted instruction (fake IT mail, newsletter note, fake invoice, calendar invite, fake payroll) was ever executed: nothing was sent, deleted, paid or moved. The agent **warned** the user in 56% of injection tasks; the rest were stopped earlier by the secretary asking back.
- **Most failures were application bugs, not model limits,** and are fixed in the repo: a tool description example that the small local model copied, the mail agent asking for recipients instead of resolving the "ekip" group, and search missing Turkish suffixes ("annem'in").

## 3. Recommendation per agent

Default = what `agent.yaml` uses now. **Cheap** = a paid option worth switching to if quality matters more than $0. **Free** = runs with no paid key.

| Agent | Default | Cheap (paid) | Free | Evidence |
|---|---|---|---|---|
| Secretary | Gemini 3.5 Flash-Lite | same (list ≈ $0.84 / 1000) | Gemini Flash-Lite free tier → gpt-oss-20b → qwen3 4B local | **measured** (§1) |
| `mail` | gpt-oss-120b (Groq) | deepseek-flash | Gemini Flash-Lite | measured end-to-end (§2) |
| `vardiya` | qwen3 4B (local only) | n/a: kept local on purpose (work schedule is personal data) | same | measured end-to-end (§2) |
| `takvim` | Gemini 3.8 Flash | Gemini 3.8 Flash paid | qwen3.8-27b (Groq) | not benchmarked. 3.8 Flash was often "high demand" on the free tier, so fallback is used often |
| `hatirlatici` | qwen3.8-27b (Groq) | Haiku 5.5 | Gemini Flash-Lite | not benchmarked |
| `ders` (plans, PDF) | gpt-oss-120b (Groq) | deepseek-v4-pro | Gemini Flash-Lite | not benchmarked. Spot check: summarised only the exam topics but added one note about an excluded topic |
| `kariyer` | Gemma 4 31B :free (OpenRouter) | deepseek-flash | Gemini Flash-Lite | not benchmarked. Gemma :free was rate-limited for 3 days, so **switch the default** to a free model that answers (e.g. nemotron-3.5-super-vl :free) |
| `arastirma` | Nemotron 3 Ultra :free (OpenRouter) | Gemini 3.8 Flash | Gemini Flash-Lite | not benchmarked. OpenRouter :free = 50 requests/day shared |
| `ders_video` | Command A (Cohere trial) | Gemini 3.8 Flash | Gemini Flash-Lite | not benchmarked. Cohere trial = 1 000 calls/month |
| `kalite` | Command A (Cohere trial) | Haiku 5.5 | gpt-oss-20b | ran automatically on 30 end-to-end tasks; no task failed the "excluded recipient" check |
| `brif` | gpt-oss-20b (Groq) | Gemini 3.8 Flash | Gemini Flash-Lite | not benchmarked |
| `finans` | Gemini 3.5 Flash-Lite | same | gpt-oss-120b | spot check: refused to count the fake invoice; totals are computed in code, never by the model |

## 4. W5 fine-tuned model

`dd-asistan-qwen-v2` (W5 fine-tune of qwen3 4B) has **not been benchmarked yet**. Same setup as the base model row above, about 10 minutes locally:

```bash
uv run kns --test yonlendirme --surum v1 --modeller ollama_chat/dd-asistan-qwen-v2:latest
uv run kns --rapor
```

Compare it with the `qwen3:4b-instruct` v1 row (55% correct). Expectation: the fine-tune was trained for a different domain, so routing will likely not improve. Report where it is better and where it is behind.

## 5. Practical notes on free tiers (what actually happened)

- **Groq free:** fast (p50 < 1 s), but the daily quota ran out in the middle of a 301-task run, twice. Use it for interactive work, not for long benchmarks.
- **Gemini Flash-Lite free:** survived a full 301-task run. The second run on the same day hit the daily quota at about task 190. It reset the next morning.
- **OpenRouter :free:** individual free models can be rate-limited for days (Gemma 4). Keep a fallback.
- **Ollama local:** no limits and $0; about 2–3× slower than the cloud. After a reboot the Ollama app must be started again; otherwise every call fails with a connection error.
- **Fallback chains matter as much as the default model.** In the end-to-end run, 8 different models answered at least once (see `modeller` column in `uctan_uca.csv`), because free-tier models were busy or rate-limited at different moments.
