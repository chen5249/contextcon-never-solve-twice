# Demo video script (<5 min)

1. **0:00 Problem** — "Support agents solve the same incident twice
   because each agent keeps its own history." Show ticket T-1001
   (pickup code stuck as 'already taken' after rename).
2. **0:40 Agent A solves** — run demo; Agent A searches Meko (miss),
   solves, writes memory + conversation + decision trace to datapack.
   Show the datapack in Meko Cloud UI.
3. **1:40 Agent B reuses** — different agent, paraphrased ticket
   T-1042. `context_search` hits, Agent B reuses the fix, cites
   T-1001, trace shows why reuse was safe. 350 vs 4,200 tokens.
4. **2:40 No false reuse** — unrelated ticket T-1050 (upload size
   limit) misses and is solved fresh, then promoted to shared
   knowledge with `memory_promote`.
5. **3:40 Metrics** — token comparison table; Meko relevance scoring
   and datapack metrics in the Cloud UI.
6. **4:20 Close** — architecture diagram; "one agent's learning
   becomes every agent's advantage."
