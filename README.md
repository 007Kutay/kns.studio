# KNS Studio

**A local agent office: one secretary, ten specialists, zero servers.**
You give one sentence to the secretary; it splits the task and routes it to specialist agents (mail, calendar, reminders, …), each running on a different model and provider. Everything runs on your machine.

> Status: Week 6 work in progress. Currently: secretary + 3 agents (mail, takvim, hatirlatici) on synthetic data.

## Quickstart (≤ 5 min)

```bash
git clone https://github.com/007Kutay/kns.studio.git
cd kns.studio
cp .env.example .env        # Windows: copy .env.example .env — fill in only the keys you have
uv sync
uv run kns --durum          # which agents/models are available
uv run kns "Selin'in son 3 mailini özetle"
uv run kns                  # interactive mode
```

Works without any paid key: Gemini / Groq / OpenRouter free tiers + local [Ollama](https://ollama.com):

```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

## Architecture

```
you ──► secretary (plan / ask / refuse) ──► specialist agents ──► tools (mail, calendar, SQLite)
                  ▲                                │
                  └──────── merge results ◄────────┘
shared layer: SQLite memory · task log · trace (model, tokens, seconds, $) · budget · .env
```

- **Provider-agnostic models** via LiteLLM. Change a model = one line in `office.yaml` or `agents/<name>/agent.yaml`.
- **Fallback:** if a key is missing or a free limit is hit, the agent moves to the next model.
- **Human approval:** irreversible actions (`mail_gonder`, `etkinlik_tasi`, `etkinlik_sil`) never run without approval.
- **Prompt-injection guard:** tool output is wrapped in `<veri>` and treated as data, never instructions.
- **Budget:** when the daily per-agent or monthly budget is spent, agents switch to local models.
- **Agents are plugins:** add a folder under `agents/`, disable one with `acik: false` in `office.yaml`.

## Useful commands

| Command | What it does |
|---|---|
| `uv run kns --durum` | Agents, their models, which keys are present |
| `uv run kns --trace` | Last calls: agent, model, tokens, seconds, $ |
| `uv run kns --onaysiz "…"` | Run a task and auto-deny every approval (for tests) |
| `uv run pytest -q` | Mocked tests, no API key needed |

## Layout

```
office.yaml            agents on/off, model overrides, budget
secretary/             routing + planning + merging
agents/<name>/         agent.yaml · prompt.md · tools.py
office/                model layer, memory, agent loop, CLI
data/synthetic/        fake inbox, calendar, people (no real personal data)
memory/office.db       created at runtime (git-ignored)
tests/                 mocked tests + tasks.jsonl
```

## License

MIT
