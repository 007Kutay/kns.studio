# KNS Studio

**A local agent office: one secretary, ten specialists, zero servers.**
You give one sentence to the secretary; it splits the task and routes it to specialist agents (mail, calendar, reminders, …), each running on a different model and provider. Everything runs on your machine.

> Status: Week 6 work in progress. Secretary + 11 specialist agents on synthetic data, proactive triggers, human approval, trace and budget.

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

## Agents

| Agent | What it does | Default model (provider) | Proactive |
|---|---|---|---|
| `mail` | Searches/summarises personal, school and work inboxes; drafts replies; mark read; delete one-by-one with approval | gpt-oss-120b (Groq) | 08:00 daily triage |
| `takvim` | Lists events, finds conflicts, adds/moves events (moves need approval) | Gemini 3.8 Flash (Google) | 30 min before meetings |
| `hatirlatici` | Reminders, promises you made in sent mail, long-term preferences | qwen3.8-27b (Groq) | 09:00 daily |
| `ders` | Reads PDF notes (topic summary, question difficulty, mini quiz); exam schedule + topic weights → spaced study plan, ICS export | gpt-oss-120b (Groq) | 21:00 tomorrow's plan |
| `kariyer` | Matches job/internship listings to your profile, deadlines, missing documents; applies only with approval | Gemma 4 31B :free (OpenRouter) | 09:00 deadline alerts |
| `arastirma` | Web research with sources; free certified programs; flags single-source claims | Nemotron 3 Ultra :free (OpenRouter) | Monday 10:00 |
| `ders_video` | Summarises lecture transcripts: formulas, exam hints, homework | Command A (Cohere) | New transcript in folder |
| `vardiya` | Work shifts from work mail → calendar (approval), conflicts, shift swaps, weather before a shift (Open-Meteo) | qwen3 4B (Ollama, **local only**) | New shift mail |
| `kalite` | Checks every draft before sending: unknown recipients, missing attachments, invented numbers | Command A (Cohere) | New draft (also automatic after every task) |
| `brif` | One-page weekly "CEO briefing": priorities, risks, missed promises | gpt-oss-20b (Groq) | Monday 08:00 |
| `finans` | Subscriptions, bills and statements from mail; totals computed in code; unused subscriptions | Gemini 3.5 Flash-Lite (Google) | 1st of month · renewal mail |

Runs entirely on free tiers + local Ollama: 9 distinct models across 5 providers, no provider above 4 of 12 roles (33%). Every agent falls back to a free or local model. Adding a paid provider (DeepSeek, OpenAI, Claude) is one key in `.env` + one line in `agent.yaml`. Agent cards: [`docs/agents/`](docs/agents/).

## MCP

**Client:** agents use three MCP servers (Python, launched with `uvx`, no Node needed):

| Server | Used by | Allowed tools |
|---|---|---|
| `mcp-server-git` (this repo) | `kariyer`, `brif` | read-only: `git_log`, `git_show`, `git_status`, `git_branch`, `git_remote` |
| `mcp-server-fetch` | `kariyer`, `arastirma` | `fetch` |
| `mcp-server-time` | `takvim` | `convert_time` |

Write tools (`git_commit`, `git_reset`, …) are never exposed to agents. Check with `uv run kns --mcp`.

**Server:** the office itself is an MCP server (`kns-mcp`) with `sekretere_gorev_ver`, `bildirimleri_getir`, `maliyet_ozeti`, `ajanlari_listele`.

Claude Desktop → Settings → Developer → Edit Config:

```json
{
  "mcpServers": {
    "kns-studio": { "command": "uv", "args": ["--directory", "C:\\dev\\kns.studio", "run", "kns-mcp"] }
  }
}
```

Claude Code: `claude mcp add kns-studio -- uv --directory /path/to/kns.studio run kns-mcp`

Irreversible actions are never executed through MCP (no human in the loop there); they are proposed, and you approve them in the terminal.

## Skills

`skills/<name>/SKILL.md`, loaded on demand: the agent's prompt only lists name + description, and the agent calls `skill_yukle` when the task needs the full instructions (logged in the trace).

| Skill | Agents | What it does |
|---|---|---|
| `oncelik-puani` | mail, brif | 0–100 mail priority rubric (sender, waiting reply, deadline, suspicious) |
| `mail-uslubu` | mail, kalite | The user's writing style per recipient (professor, employer, team, friend) |
| `haftalik-brif` | brif | One-page weekly briefing template + priority formula |
| `sinav-calisma-plani` | ders | Spaced-repetition study plan rules, time split by topic weight |

## Panel

`uv run kns --panel` → http://localhost:8765: task flow (agents, tokens, seconds, $ per task), agent × model table, full trace, approvals, proactive notifications. Refreshes every 5 s, local only.

## Useful commands

| Command | What it does |
|---|---|
| `uv run kns --durum` | Agents, their models, which keys are present |
| `uv run kns --ping` | Sends a tiny request to every model: is the name right, does the key work |
| `uv run kns --proaktif` | Proactive mode: agents act on schedules and events (Ctrl+C to stop) |
| `uv run kns --proaktif --simule 2026-12-08T17:30` | Run one moment of the synthetic week (e.g. a new shift mail arrives) |
| `uv run kns --bildirimler` | Latest proactive notifications |
| `uv run kns --ek notes.pdf "summarise the exam topics"` | Give a task with an attached file |
| `uv run kns --panel` | Local dashboard: tasks, trace, cost |
| `uv run kns --mcp` | Start MCP servers and list their tools |
| `uv run kns-mcp` | Run the office as an MCP server |
| `uv run kns --kartlar --calistir` | Regenerate agent cards with real example outputs |
| `uv run kns --trace` | Last calls: agent, model, tokens, seconds, $ |
| `uv run kns --onaysiz "…"` | Run a task and auto-deny every approval (for tests) |
| `uv run pytest -q` | Mocked tests, no API key needed |

## Layout

```
office.yaml            agents on/off, model overrides, budget
secretary/             routing + planning + merging
agents/<name>/         agent.yaml · prompt.md · tools.py
skills/<name>/         SKILL.md (loaded on demand)
office/mcp_client.py   MCP client · office/mcp_server.py  office as MCP server · office/panel.py  dashboard
office/                model layer, memory, agent loop, CLI
data/synthetic/        fake inbox, calendar, people (no real personal data)
memory/office.db       created at runtime (git-ignored)
tests/                 mocked tests + tasks.jsonl
```

## License

MIT
