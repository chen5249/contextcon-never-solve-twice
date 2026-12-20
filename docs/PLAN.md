# ContextCon plan — Never Solve It Twice

- Event: ContextCon (HackerEarth), theme 02 Agentic support
- Deadline: 2027-01-17 23:59 PT — demo video (<5 min) + public GitHub repo
- Prize pool $10,000 (grand $4,000; best shared memory $1,000)

## Meko access (researched 2026-12-20)

- Meko = Yugabyte's context engine: datapacks hold memory, knowledge,
  conversations, decision traces; agents reach it over one MCP endpoint.
- Meko Cloud: https://cloud.mekodata.ai — Free plan, **no credit card**.
  Free-tier lifetime limits include ~1,000 conversation turns, 10,000
  memory adds, 1,000 searches of each type — plenty for this build.
- Signup is browser-based (email/password or Google). After signup a
  default datapack exists; create a dedicated datapack for the project.
- API key: Settings → API Keys → Generate (prefix `mko_tkn_`, shown
  once, up to 10 active keys, 365-day expiry). No card, no real-name
  check found in docs.
- MCP endpoint: `https://mcp.mekodata.ai/mcp`, auth
  `Authorization: Bearer <key>` (+ a User-Agent header; the cloud WAF
  requires one). OAuth alternative exists for GUI clients.
- Key tools: `datapack_list`, `context_search` (memory+knowledge+
  conversations in one call), `memory_add`, `memory_search`,
  `memory_promote`, `conversation_add`, `knowledgebase_search`.
- Also open source (Apache 2.0, github.com/yugabyte/meko) with a local
  server (MCP + REST on 127.0.0.1:7777) as fallback.

## Architecture

```
ticket ──► Intake agent ──context_search──► Meko datapack
              │  hit: reuse + trace            ▲   │
              │  miss                          │   │ memory_add /
              ▼                                │   │ conversation_add
          Resolver agent ── runbook/LLM ───────┘   │
          Promoter ── memory_promote (verified fixes → shared knowledge)
          Metrics ── tokens first-solve vs reuse, MTTR
```

Agents are separate processes/identities sharing only the datapack —
that is the point of the demo: Agent B never saw Agent A's ticket.

## Demo corpus

Realistic file-sharing-service support incidents (genericized): pickup
code reported "already taken" after rename, download link expiring
early, upload failing over a size limit, progress bar invisible.
Ticket 2 is a paraphrase of ticket 1 from a different user/agent.

## Needed accounts / keys

- HackerEarth registration: name, email, company, LinkedIn, GitHub
  (user has LinkedIn — link still needed from user).
- Meko Cloud free account (cplugse@gmail.com) + API key + datapack ID.
- GitHub repo (public) — push only after user confirms.
- Optional LLM key for resolver; demo works scripted without one.

## Checklist

- [ ] User provides LinkedIn URL → register on HackerEarth
- [ ] Create Meko Cloud account, datapack, API key (browser signup)
- [ ] Run `python3 -m src.demo --live`, verify datapack_list + reuse hit
- [ ] Push repo to GitHub (public) after user confirms
- [ ] Record <5 min demo per docs/DEMO_SCRIPT.md
- [ ] Submit video link + repo before 2027-01-17 23:59 PT
