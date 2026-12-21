"""Meko client: live MCP over HTTPS, plus an offline stand-in.

The live client speaks MCP JSON-RPC to Meko Cloud
(https://mcp.mekodata.ai/mcp) with an API key as Bearer token.
The offline client implements the same small interface in memory so the
demo and tests run with no account.
"""
import json
import os
import re
import time
import urllib.request
from collections import Counter

MCP_URL = os.environ.get("MEKO_MCP_URL", "https://mcp.mekodata.ai/mcp")


class MekoMCPClient:
    """Live client for Meko Cloud MCP (streamable HTTP, JSON-RPC).

    Tool signatures follow https://docs.mekodata.ai/reference/mcp-server/ :
    context_search(query, agent_id, datapack_id), memory_add(text, agent_id),
    conversation_create(agent_id, session_id) + conversation_add_message(
    conversation_id, input, output, agent_id), memory_promote(memory_ids,
    agent_id). Responses are normalized to the same shapes the offline
    stand-in returns, so agents.py works unchanged against either.
    """

    def __init__(self, api_key=None, datapack_id=None, url=MCP_URL):
        self.api_key = api_key or os.environ["MEKO_API_KEY"]
        self.datapack_id = datapack_id or os.environ.get("MEKO_DATAPACK_ID")
        self.url = url
        self._id = 0
        self._session_id = None
        self._initialized = False
        self._conversations = {}
        self._wrote_memory = False

    def _post(self, payload):
        body = json.dumps(payload).encode()
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "never-solve-it-twice/0.1",
        }
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        req = urllib.request.Request(self.url, data=body, headers=headers)
        with urllib.request.urlopen(req, timeout=60) as resp:
            sid = resp.headers.get("Mcp-Session-Id")
            if sid:
                self._session_id = sid
            return resp.read().decode()

    @staticmethod
    def _parse(payload):
        # MCP streamable HTTP may answer as SSE; take the last data line.
        if payload.startswith("event:") or "\ndata:" in payload:
            lines = [l[5:].strip() for l in payload.splitlines()
                     if l.startswith("data:")]
            payload = lines[-1] if lines else "{}"
        return json.loads(payload) if payload.strip() else {}

    def _ensure_initialized(self):
        if self._initialized:
            return
        self._id += 1
        data = self._parse(self._post({
            "jsonrpc": "2.0", "id": self._id, "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "never-solve-it-twice",
                               "version": "0.1"},
            },
        }))
        if "error" in data:
            raise RuntimeError(f"Meko initialize error: {data['error']}")
        self._post({"jsonrpc": "2.0",
                    "method": "notifications/initialized"})
        self._initialized = True

    def _call(self, tool, arguments):
        self._ensure_initialized()
        self._id += 1
        if self.datapack_id and "datapack_id" not in arguments:
            arguments = {**arguments, "datapack_id": self.datapack_id}
        data = self._parse(self._post({
            "jsonrpc": "2.0", "id": self._id, "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        }))
        if "error" in data:
            raise RuntimeError(f"Meko {tool} error: {data['error']}")
        result = data.get("result", {})
        if result.get("isError"):
            raise RuntimeError(f"Meko {tool} error: {result}")
        return _unwrap(result)

    def _ensure_conversation(self, agent_id):
        agent_id = "shared-desk"
        if agent_id not in self._conversations:
            created = self._call("conversation_create", {
                "agent_id": agent_id,
                "session_id": f"never-solve-it-twice-{agent_id}",
                "title": f"Support desk ({agent_id})",
            })
            self._conversations[agent_id] = _find_id(
                created, keys=("conversation_id", "id"))
        return self._conversations[agent_id]

    def datapack_list(self):
        return self._call("datapack_list", {
            "conversation_id": self._ensure_conversation("agent-a")})

    def context_search(self, query, agent_id):
        # A memory written seconds ago may not be indexed yet. Only after
        # a write in this session, retry briefly instead of missing the
        # reuse the demo exists to show. First searches never wait.
        retries = int(os.environ.get("MEKO_SEARCH_RETRIES", "4")) \
            if self._wrote_memory else 1
        delay = float(os.environ.get("MEKO_SEARCH_DELAY", "3"))
        result = {"memory": [], "knowledge": [], "conversations": []}
        for attempt in range(max(1, retries)):
            raw = self._call("context_search",
                             {"query": query, "agent_id": agent_id,
                              "conversation_id":
                                  self._ensure_conversation(agent_id),
                              "limit": 5})
            result = _normalize_search(raw)
            if result["memory"] or result["knowledge"]:
                return result
            if attempt + 1 < retries:
                time.sleep(delay)
        return result

    def memory_add(self, text, agent_id):
        raw = self._call("memory_add",
                         {"text": text, "agent_id": agent_id,
                          "conversation_id":
                              self._ensure_conversation(agent_id)})
        self._wrote_memory = True
        return {"id": _find_id(raw), "text": text, "raw": raw}

    def conversation_add(self, messages, agent_id):
        # Real API: create a conversation container, then add the turn.
        self._ensure_conversation(agent_id)
        user = next((m["content"] for m in messages
                     if m.get("role") == "user"), "")
        assistant = next((m["content"] for m in messages
                          if m.get("role") == "assistant"), "")
        return self._call("conversation_add_message", {
            "conversation_id": self._ensure_conversation(agent_id),
            "input": user, "output": assistant, "agent_id": agent_id,
        })

    def memory_promote(self, memory_id, agent_id="agent-a"):
        return self._call("memory_promote", {
            "memory_ids": [memory_id], "agent_id": agent_id,
            "conversation_id": self._ensure_conversation(agent_id)})


def _unwrap(result):
    """MCP result -> plain dict (structuredContent or JSON text block)."""
    if not isinstance(result, dict):
        return result
    if isinstance(result.get("structuredContent"), dict):
        return result["structuredContent"]
    for block in result.get("content", []) or []:
        if isinstance(block, dict) and block.get("type") == "text":
            try:
                parsed = json.loads(block["text"])
            except (ValueError, KeyError):
                return {"text": block.get("text", "")}
            return parsed if isinstance(parsed, dict) else {"items": parsed}
    return result


def _find_id(raw, keys=("memory_id", "id", "conversation_id")):
    if isinstance(raw, dict):
        for k in keys:
            if raw.get(k):
                return raw[k]
        for v in raw.values():
            found = _find_id(v, keys)
            if found:
                return found
    if isinstance(raw, list):
        for v in raw:
            found = _find_id(v, keys)
            if found:
                return found
    return None


def _hits(bucket):
    if isinstance(bucket, list):
        items = bucket
    elif isinstance(bucket, dict):
        items = (bucket.get("results") or bucket.get("items")
                 or bucket.get("memories") or [])
    else:
        items = []
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        text = (it.get("text") or it.get("content") or it.get("memory")
                or it.get("chunk") or "")
        score = it.get("score", it.get("raw_similarity_score", 0)) or 0
        out.append({"id": it.get("id") or it.get("memory_id"),
                    "text": text, "score": float(score)})
    out.sort(key=lambda h: -h["score"])
    return out


def _normalize_search(raw):
    if not isinstance(raw, dict):
        return {"memory": [], "knowledge": [], "conversations": []}
    if isinstance(raw.get("results"), dict):
        raw = raw["results"]
    return {
        "memory": _hits(raw.get("memory")),
        "knowledge": _hits(raw.get("knowledge_base")
                           or raw.get("knowledge")),
        "conversations": _hits(raw.get("conversation")
                               or raw.get("conversations")),
        "match_quality": raw.get("match_quality"),
    }


_STOP = set("the a an and or to of in on for with when i my it is are "
            "was were be been but now even though no not this that".split())


def _tokens(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower())
                   if w not in _STOP)


class OfflineMekoClient:
    """Same interface, keyword-overlap search, no network."""

    def __init__(self):
        self.memories = []       # {id, text, agent_id, promoted}
        self.conversations = []
        self._next = 1

    def datapack_list(self):
        return {"datapacks": [{"id": "offline", "name": "offline-demo"}]}

    def context_search(self, query, agent_id):
        q = _tokens(query)
        scored = []
        for m in self.memories:
            overlap = sum((q & _tokens(m["text"])).values())
            score = overlap / max(1, sum(q.values()))
            if score > 0:
                scored.append({**m, "score": round(score, 3)})
        scored.sort(key=lambda m: -m["score"])
        return {"memory": scored[:3], "knowledge": [], "conversations": []}

    def memory_add(self, text, agent_id):
        mem = {"id": f"mem-{self._next}", "text": text,
               "agent_id": agent_id, "promoted": False}
        self._next += 1
        self.memories.append(mem)
        return mem

    def conversation_add(self, messages, agent_id):
        self.conversations.append({"messages": messages,
                                   "agent_id": agent_id})
        return {"ok": True}

    def memory_promote(self, memory_id, agent_id=None):
        for m in self.memories:
            if m["id"] == memory_id:
                m["promoted"] = True
                return {"ok": True, "id": memory_id}
        return {"ok": False}


def first_datapack_id(listing):
    """First datapack id from a datapack_list response, any nesting."""
    if isinstance(listing, dict):
        packs = listing.get("datapacks") or listing.get("items") or []
        for pack in packs:
            if isinstance(pack, dict) and (pack.get("id") or
                                           pack.get("datapack_id")):
                return pack.get("id") or pack.get("datapack_id")
        for value in listing.values():
            found = first_datapack_id(value)
            if found:
                return found
    if isinstance(listing, list):
        for item in listing:
            found = first_datapack_id(item)
            if found:
                return found
    return None
