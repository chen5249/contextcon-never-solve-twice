import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.agents import SupportDesk
from src.corpus import TICKETS
from src.meko_client import OfflineMekoClient, _normalize_search, _unwrap


class TestSharedMemory(unittest.TestCase):
    def test_second_agent_reuses_first_agents_fix(self):
        desk = SupportDesk(OfflineMekoClient())
        first = desk.handle(TICKETS[0], "agent-a")
        second = desk.handle(TICKETS[1], "agent-b")
        self.assertEqual(first["mode"], "solved")
        self.assertEqual(second["mode"], "reuse")
        self.assertLess(second["trace"]["tokens"],
                        first["trace"]["tokens"])

    def test_unrelated_ticket_is_solved_not_reused(self):
        desk = SupportDesk(OfflineMekoClient())
        desk.handle(TICKETS[0], "agent-a")
        third = desk.handle(TICKETS[2], "agent-b")
        self.assertEqual(third["mode"], "solved")

    def test_live_response_normalization(self):
        raw = {"memory": {"results": [
            {"memory_id": "m1", "content": "fix text", "score": 0.9}]},
            "knowledge_base": [], "conversation": []}
        out = _normalize_search(raw)
        self.assertEqual(out["memory"][0]["id"], "m1")
        self.assertEqual(out["memory"][0]["text"], "fix text")
        wrapped = {"content": [{"type": "text",
                                "text": '{"memory_id": "m2"}'}]}
        self.assertEqual(_unwrap(wrapped), {"memory_id": "m2"})


if __name__ == "__main__":
    unittest.main()
