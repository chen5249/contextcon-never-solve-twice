"""Intake / resolver / promoter agents sharing one Meko datapack."""

REUSE_THRESHOLD = 0.25
REUSE_TOKENS = 350  # retrieval + citation, no re-derivation


class SupportDesk:
    def __init__(self, meko):
        self.meko = meko
        self.traces = []

    def handle(self, ticket, agent_id):
        """One agent handles one ticket. Returns a result dict."""
        found = self.meko.context_search(ticket["text"], agent_id)
        hits = []
        if isinstance(found, dict):
            # A promoted resolution lives in shared knowledge, not private
            # memory; either bucket is a valid reuse source.
            hits = (found.get("memory", []) or []) + \
                (found.get("knowledge", []) or [])
            hits.sort(key=lambda h: -h.get("score", 0))
        best = hits[0] if hits else None
        if best and best.get("score", 0) >= REUSE_THRESHOLD:
            trace = {
                "ticket": ticket["id"], "agent": agent_id,
                "decision": "reuse", "source_memory": best.get("id"),
                "score": best.get("score"), "tokens": REUSE_TOKENS,
                "why": "Stored resolution matches this incident; "
                       "reusing it instead of re-deriving.",
            }
            self.traces.append(trace)
            return {"ticket": ticket["id"], "mode": "reuse",
                    "resolution": best["text"], "trace": trace}

        runbook = ticket["runbook"]
        resolution = (f"Diagnosis: {runbook['diagnosis']} "
                      f"Fix: {runbook['fix']}")
        mem = self.meko.memory_add(
            f"[{ticket['id']}] {ticket['text']} -> {resolution}", agent_id)
        self.meko.conversation_add(
            [{"role": "user", "content": ticket["text"]},
             {"role": "assistant", "content": resolution}], agent_id)
        trace = {
            "ticket": ticket["id"], "agent": agent_id,
            "decision": "solve-and-store", "memory": mem.get("id"),
            "tokens": runbook["tokens"],
            "why": "No stored resolution matched; solved and wrote "
                   "the fix back to shared memory.",
        }
        self.traces.append(trace)
        return {"ticket": ticket["id"], "mode": "solved",
                "resolution": resolution, "trace": trace}

    def promote_verified(self):
        """Promote stored resolutions to shared knowledge."""
        promoted = []
        for trace in self.traces:
            if trace["decision"] == "solve-and-store" and trace.get("memory"):
                self.meko.memory_promote(trace["memory"], trace["agent"])
                promoted.append(trace["memory"])
        return promoted
