"""End-to-end demo: two agents, one shared Meko datapack.

    python3 -m src.demo          # offline stand-in
    python3 -m src.demo --live   # Meko Cloud (MEKO_API_KEY required)
"""
import sys

from .agents import SupportDesk
from .corpus import TICKETS
from .meko_client import (MekoMCPClient, OfflineMekoClient,
                          first_datapack_id)


def main():
    live = "--live" in sys.argv
    meko = MekoMCPClient() if live else OfflineMekoClient()
    listing = meko.datapack_list()
    print("datapacks:", listing)
    if live and not meko.datapack_id:
        # Default datapack would work too, but pinning the first listed
        # one keeps search, writes and promotion in the same datapack.
        meko.datapack_id = first_datapack_id(listing)
        print("using datapack:", meko.datapack_id)
    desk = SupportDesk(meko)
    # Agent A solves T-1001; Agent B (never saw it) gets the paraphrase.
    plan = [(TICKETS[0], "agent-a"), (TICKETS[1], "agent-b"),
            (TICKETS[2], "agent-b")]
    total = baseline = 0
    for ticket, agent in plan:
        result = desk.handle(ticket, agent)
        trace = result["trace"]
        total += trace["tokens"]
        baseline += ticket["runbook"]["tokens"] if ticket["runbook"] \
            else TICKETS[0]["runbook"]["tokens"]
        print(f"\n{ticket['id']} via {agent}: {result['mode']} "
              f"({trace['tokens']} tokens)")
        print(" ", result["resolution"][:160], "...")
        print("  trace:", trace["decision"], "-", trace["why"])
    promoted = desk.promote_verified()
    print(f"\npromoted to shared knowledge: {promoted}")
    saved = baseline - total
    print(f"tokens: {total} with shared memory vs {baseline} without "
          f"({saved} saved, {saved / baseline:.0%})")


if __name__ == "__main__":
    main()
