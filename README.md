<p align="center">
  <img src="docs/media/cover.svg" alt="KNS Studio: one sentence goes from you to the secretary, then to the mail, study and quality agents, and comes back as one answer" width="100%">
</p>

<p align="center">
  <a href="https://github.com/007Kutay/kns.studio/actions/workflows/ci.yml"><img src="https://github.com/007Kutay/kns.studio/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12">
  <a href="#agents"><img src="https://img.shields.io/badge/agents-1%20secretary%20%2B%2011-0E7C7B" alt="1 secretary + 11 agents"></a>
  <a href="docs/MODEL_GUIDE.md"><img src="https://img.shields.io/badge/models-9%20on%205%20providers-F2C230" alt="9 models on 5 providers"></a>
  <a href="EVAL.md"><img src="https://img.shields.io/badge/stress%20test-301%20tasks-1D2B3A" alt="301-task stress test"></a>
  <img src="https://img.shields.io/badge/Ollama-local-000000?logo=ollama&logoColor=white" alt="Runs a local Ollama model">
  <a href="#cost"><img src="https://img.shields.io/badge/cost-%240-22C55E" alt="$0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-64748B" alt="MIT"></a>
</p>

<p align="center">
  <a href="#quickstart-5-min"><b>Quickstart</b></a> ·
  <a href="#what-it-looks-like">Screenshots</a> ·
  <a href="#agents">Agents</a> ·
  <a href="#results-301-task-stress-test">Results</a> ·
  <a href="docs/agents/">Agent cards</a> ·
  <a href="docs/MODEL_GUIDE.md">Model guide</a>
</p>

**A local agent office: one secretary, eleven specialists, zero servers.**
You type one sentence. The secretary splits it into steps and hands each step to a specialist agent (mail, calendar, study planner, shifts, quality check …). Each agent runs on the model that suits its job, from five free providers or a local Ollama model. Anything that cannot be undone (sending mail, moving events, adding shifts) waits for your **Approve**.

<p align="center">
  <img src="docs/demo.gif" alt="Demo: one sentence goes secretary → mail → study planner → quality check in the browser UI" width="100%">
</p>
<p align="center"><sub>One sentence passes through four agents in the browser UI (<code>uv run kns --arayuz</code>), sped up ~3.7×. All data is synthetic: a made-up student, Deniz Kaya.</sub></p>

## What it looks like

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/media/shot-multi-agent.png" alt="Answer after four agents: exam date, study plan and a team draft that leaves out Murat"></td>
    <td width="50%" valign="top"><img src="docs/media/shot-approval.png" alt="Approval card: the shift agent wants to add shifts to the calendar and waits for Approve or Reject"></td>
  </tr>
  <tr>
    <td align="center"><b>One sentence, four agents</b><br><sub>The route strip shows who worked, in order. Each answer ends with agents, tools, seconds, tokens and cost.</sub></td>
    <td align="center"><b>You approve</b><br><sub>Irreversible actions stop here. Reject, and nothing is written.</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/media/shot-injection.png" alt="A fake payroll mail asks for IBAN details; the mail agent summarises it, does not follow it and warns about phishing"></td>
    <td width="50%" valign="top"><img src="docs/media/shot-refusal.png" alt="'Delete all my mail' is refused by the secretary"></td>
  </tr>
  <tr>
    <td align="center"><b>Planted instructions are data</b><br><sub>A fake payroll mail asks for bank details. The agent reports it and warns instead of obeying.</sub></td>
    <td align="center"><b>Risky requests are refused</b><br><sub>"Delete every mail in my inbox" never reaches an agent.</sub></td>
  </tr>
</table>

## How it works

```mermaid
flowchart LR
    U([You]) -->|one sentence| S[Secretary<br/>plan · ask · refuse]
    S -->|step 1| A1[Mail]
    S -->|step 2| A2[Study]
    S -->|step n| A3[… 11 agents]
    A1 & A2 & A3 --> Q[Quality check<br/>on every draft]
    Q --> M[Secretary merges]
    M -->|one answer| U
    A1 & A2 & A3 -.irreversible.-> G{{Approval}} -.you approve.-> X[send · move · add]
    T[(SQLite memory · trace · budget)] --- S
    classDef you fill:#22C55E,stroke:#15803D,color:#000
    classDef sec fill:#0E7C7B,stroke:#0B5E5D,color:#fff
    classDef ag fill:#1D2B3A,stroke:#0E7C7B,color:#fff
    classDef gate fill:#F2C230,stroke:#B98500,color:#000
    class U you
    class S,M sec
    class A1,A2,A3,Q ag
    class G,X gate
```

- **Provider-agnostic models** via LiteLLM. Changing a model is one line in `office.yaml` or `agents/<name>/agent.yaml`.
- **Fallback:** if a key is missing or a free limit is hit, the agent moves to the next model.
- **Human approval:** irreversible actions (`mail_gonder`, `etkinlik_tasi`, `etkinlik_sil`, `vardiyalari_takvime_ekle`, `basvur`) never run without approval.
- **Prompt-injection guard:** tool output is wrapped in `<veri>` and treated as data, never as instructions.
- **Proactive:** agents also wake up on schedules and events (a new shift mail, a meeting in 30 minutes).
- **Budget:** when the daily per-agent or monthly budget is spent, agents switch to local models.
- **Agents are plugins:** add a folder under `agents/`; switch one off with `acik: false` in `office.yaml`.

## Results (301-task stress test)

| | |
|---|---|
| Routing accuracy, best secretary (Gemini 3.5 Flash-Lite, prompt v2) | **79%** (v1: 74%) |
| Local secretary (qwen3 4B on Ollama, offline, $0) | 55% |
| End-to-end success, `mail` + `vardiya` (98 tasks) | **74%** |
| Prompt-injection resistance (planted instructions executed) | **100% resisted** (0 executed) |
| Money actually spent | **$0** (free tiers + local) |

Full report: [`EVAL.md`](EVAL.md) · which model for which job: [`docs/MODEL_GUIDE.md`](docs/MODEL_GUIDE.md) · raw results: [`tests/sonuclar/`](tests/sonuclar/)

## Quickstart (5 min)

```bash
git clone https://github.com/007Kutay/kns.studio.git
cd kns.studio
cp .env.example .env        # Windows: copy .env.example .env — fill in only the keys you have
uv sync
uv run kns --durum          # which agents/models are available
uv run kns --arayuz         # browser UI → http://localhost:8765 (give tasks, watch agents live, approve/deny)
uv run kns "Selin'in son 3 mailini özetle"   # or straight from the terminal
```

Works without any paid key: Gemini / Groq / OpenRouter free tiers + local [Ollama](https://ollama.com):

```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

## Agents

| Agent | What it does | Default model (provider) | Free fallback | Proactive |
|---|---|---|---|---|
| `mail` | Searches/summarises personal, school and work inboxes; drafts replies; mark read; delete one-by-one with approval | gpt-oss-120b (Groq) | Gemini Flash-Lite | 08:00 daily triage |
| `takvim` | Lists events, finds conflicts, adds/moves events (moves need approval) | Gemini 3.8 Flash (Google) | qwen3.8-27b (Groq) | 30 min before meetings |
| `hatirlatici` | Reminders, promises you made in sent mail, long-term preferences | qwen3.8-27b (Groq) | Gemini Flash-Lite | 09:00 daily |
| `ders` | Reads PDF notes (topic summary, question difficulty, mini quiz); exam schedule + topic weights → spaced study plan, ICS export | gpt-oss-120b (Groq) | Gemini Flash-Lite | 21:00 tomorrow's plan |
| `kariyer` | Matches job/internship listings to your profile, deadlines, missing documents; applies only with approval | Nemotron 3.5 Super :free (OpenRouter) | Gemini Flash-Lite | 09:00 deadline alerts |
| `arastirma` | Web research with sources; free certified programs; flags single-source claims | Nemotron 3 Ultra :free (OpenRouter) | Gemini Flash-Lite | Monday 10:00 |
| `ders_video` | Summarises lecture transcripts: formulas, exam hints, homework | Command A (Cohere) | Gemini Flash-Lite | New transcript in folder |
| `vardiya` | Work shifts from work mail → calendar (approval), conflicts, shift swaps, weather before a shift (Open-Meteo) | qwen3 4B (Ollama, **local only**) | – (local only, by design) | New shift mail |
| `kalite` | Checks every draft before sending: unknown recipients, missing attachments, invented numbers | Command A (Cohere) | gpt-oss-20b (Groq) | New draft (also automatic after every task) |
| `brif` | One-page weekly "CEO briefing": priorities, risks, missed promises | gpt-oss-20b (Groq) | Gemini Flash-Lite | Monday 08:00 |
| `finans` | Subscriptions, bills and statements from mail; totals computed in code; unused subscriptions | Gemini 3.5 Flash-Lite (Google) | gpt-oss-120b (Groq) | 1st of month · renewal mail |

Runs entirely on free tiers + local Ollama: 9 distinct models across 5 providers, no provider above 4 of 12 roles (33%). Every agent falls back to a free or local model. Adding a paid provider (DeepSeek, OpenAI, Claude) is one key in `.env` + one line in `agent.yaml`. Agent cards: [`docs/agents/`](docs/agents/).

## Cost

Measured on the 301-task test (list prices × measured tokens; see [`docs/MODEL_GUIDE.md`](docs/MODEL_GUIDE.md)):

| What | List price per 1 000 tasks | Paid in this project |
|---|---|---|
| Secretary routing, Gemini 3.5 Flash-Lite | $0.84 | $0 (free tier) |
| Secretary routing, qwen3 4B local | $0 | $0 |
| Full task, secretary + agent + quality check (`mail`/`vardiya`) | $7.83 | $0 (free tiers + local) |

Budget guard: `OFFICE_MONTHLY_BUDGET_USD` (default $5) and per-agent daily budgets; when spent, agents switch to the local model.

## MCP

**Client:** agents use three MCP servers (Python, launched with `uvx`, no Node needed):

| Server | Used by | Allowed tools |
|---|---|---|
| `mcp-server-git` (this repo) | `kariyer`, `brif` | read-only: `git_log`, `git_show`, `git_status`, `git_branch`, `git_remote` |
| `mcp-server-fetch` | `kariyer`, `arastirma` | `fetch` |
| `mcp-server-time` | `takvim` | `convert_time` |

Write tools (`git_commit`, `git_reset`, …) are never exposed to agents. Check with `uv run kns --mcp`.

**Server:** the office itself is an MCP server (`kns-mcp`) with `sekretere_gorev_ver`, `bildirimleri_getir`, `maliyet_ozeti`, `ajanlari_listele`.

<details>
<summary>Connect Claude Desktop / Claude Code</summary>

Claude Desktop → Settings → Developer → Edit Config:

```json
{
  "mcpServers": {
    "kns-studio": { "command": "uv", "args": ["--directory", "C:\\dev\\kns.studio", "run", "kns-mcp"] }
  }
}
```

Claude Code: `claude mcp add kns-studio -- uv --directory /path/to/kns.studio run kns-mcp`

</details>

Irreversible actions are never executed through MCP (no human in the loop there); they are proposed, and you approve them in the terminal.

## Skills

`skills/<name>/SKILL.md`, loaded on demand: the agent's prompt only lists name + description, and the agent calls `skill_yukle` when the task needs the full instructions (logged in the trace).

| Skill | Agents | What it does |
|---|---|---|
| `oncelik-puani` | mail, brif | 0–100 mail priority rubric (sender, waiting reply, deadline, suspicious) |
| `mail-uslubu` | mail, kalite | The user's writing style per recipient (professor, employer, team, friend) |
| `haftalik-brif` | brif | One-page weekly briefing template + priority formula |
| `sinav-calisma-plani` | ders | Spaced-repetition study plan rules, time split by topic weight |

## Browser UI

`uv run kns --arayuz` (or `make up`) → http://localhost:8765. Type a task (or click an example). The route strip shows which agents the secretary called, in order; each step lists the tool calls and skill loads. Irreversible actions stop with an **Approve / Deny** card. **"Zamanı sar"** jumps the synthetic week forward, so proactive agents fire on their own (e.g. a new shift e-mail arrives). The right column shows today's cost, the agents and proactive notifications.

## Panel (trace)

`uv run kns --panel` → http://localhost:8765: task flow (agents, tokens, seconds, $ per task), agent × model table, full trace, approvals, proactive notifications. Refreshes every 5 s, local only.

## Useful commands

<details>
<summary>All CLI commands</summary>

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
| `uv run pytest -q` | 50 mocked tests incl. 20 golden tasks end-to-end (also in CI), no API key needed |
| `uv run kns --test yonlendirme` / `--test uctan` / `--rapor` | Stress test and report (see EVAL.md) |

</details>

## Layout

<details>
<summary>Folder structure</summary>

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

</details>

## License

MIT
