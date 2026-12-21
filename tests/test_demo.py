import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.agents import SupportDesk
from src.corpus import TICKETS
from src.meko_client import (OfflineMekoClient, _normalize_search,
                             _unwrap, first_datapack_id)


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


    def test_promoted_knowledge_hit_is_reused(self):
        class KnowledgeOnly:
            def context_search(self, query, agent_id):
                return {"memory": [], "knowledge": [
                    {"id": "k1", "text": "stored fix", "score": 0.8}]}
        desk = SupportDesk(KnowledgeOnly())
        self.assertEqual(desk.handle(TICKETS[1], "agent-b")["mode"],
                         "reuse")

    def test_first_datapack_id(self):
        self.assertEqual(first_datapack_id(
            {"datapacks": [{"datapack_id": "dp-1"}]}), "dp-1")
        self.assertIsNone(first_datapack_id({"datapacks": []}))


if __name__ == "__main__":
    unittest.main()
