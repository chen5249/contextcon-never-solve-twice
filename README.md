# Never Solve It Twice

ContextCon hackathon entry (theme 02 — Agentic support). A multi-agent
support desk where every agent shares one governed memory through
[Meko](https://mekodata.ai) as the context layer: when one agent solves a
ticket, the resolution, its reasoning trace, and its token cost are stored
in a Meko datapack; when another agent meets a similar ticket, it searches
Meko first and reuses the proven fix instead of re-deriving it.

## Why

Support teams re-solve the same incident again and again because each
agent (and each shift) keeps its own history. This project makes the
second occurrence nearly free: retrieval instead of reasoning.

## How it works

1. **Intake agent** receives a ticket and calls `context_search` on the
   shared datapack before doing any reasoning.
2. **Hit** (score above threshold): the agent reuses the stored
   resolution, cites the original ticket, and records a decision trace
   saying why reuse was safe.
3. **Miss**: the **resolver agent** works the ticket (here: a scripted
   runbook over a small incident corpus; swap in any LLM), then writes
   back `memory_add` (the durable fix), `conversation_add` (the full
   exchange), and a decision trace with token counts.
4. **Promoter** periodically promotes verified resolutions into shared
   knowledge (`memory_promote`) so every agent — and human — sees them.
5. **Metrics** compare tokens spent on first solve vs. reuse, and time
   to resolution, printed after every run.

## Quick start (offline demo, no account)

```sh
python3 -m src.demo
```

Runs two tickets about the same incident through two different agents
against an in-memory stand-in with the same interface as the Meko client,
and prints the reuse decision trace and token comparison.

## Quick start (live Meko)

1. Create a free account at https://cloud.mekodata.ai (Free plan, no
   credit card). Create a datapack and copy its ID.
2. Generate an API key under **Settings → API Keys** (shown once).
3. Run:

```sh
export MEKO_API_KEY=mko_tkn_...
export MEKO_DATAPACK_ID=<datapack id>
python3 -m src.demo --live
```

If `MEKO_DATAPACK_ID` is unset, the demo pins the first datapack from
`datapack_list` so search, writes and promotion stay in one datapack.
After a write, search retries briefly (indexing lag) before giving up
on reuse; tune with `MEKO_SEARCH_RETRIES` / `MEKO_SEARCH_DELAY`.

The live client speaks MCP (JSON-RPC over HTTPS) to
`https://mcp.mekodata.ai/mcp` with the API key as a Bearer token.

## Layout

- `src/meko_client.py` — MCP client for Meko Cloud + offline stand-in
- `src/agents.py` — intake / resolver / promoter agents
- `src/demo.py` — end-to-end demo with token metrics
- `src/corpus.py` — sample support tickets (file-sharing service incidents)
- `tests/` — offline tests
- `docs/DEMO_SCRIPT.md` — <5 minute demo video script
- `docs/PLAN.md` — architecture and submission checklist

## Measured results (offline demo, deterministic)

These numbers are from the offline stand-in. The live path was verified against Meko Cloud on 2026-12-21: datapack listing, context_search reuse (score 0.72 on the paraphrased ticket), memory_add and conversation writes all succeeded with a real API key.

| Ticket | Agent | Mode | Tokens |
| --- | --- | --- | --- |
| T-1001 pickup code "already taken" after rename | agent-a | solved + stored | 4,200 |
| T-1042 same incident, paraphrased | agent-b | **reuse from Meko** | **350** |
| T-1050 unrelated upload-size failure | agent-b | solved fresh (no false reuse) | 3,600 |
| **Total** | | | **8,150 vs 12,000 baseline (32% saved)** |

The reuse path costs 12x fewer tokens than re-deriving the fix
(350 vs 4,200). Every decision writes a trace (decision, source memory,
score, tokens, why) so "why did the agent reuse this?" is answerable
in one lookup. Verified resolutions are promoted with `memory_promote`
into the datapack's shared knowledge layer.

## Tests

```sh
python3 -m unittest discover tests -v
```

Covers cross-agent reuse, no false reuse on unrelated tickets, and
normalization of live Meko MCP responses.

## License

MIT
