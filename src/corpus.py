"""Sample support tickets for a file-sharing service.

Ticket 2 is the same incident as ticket 1, paraphrased by a different
user — the reuse case the demo is built around.
"""

TICKETS = [
    {
        "id": "T-1001",
        "user": "user-a",
        "text": "I renamed my file's pickup code to a new one, but now "
                "when I try to reuse the old code SXNDE it always says "
                "the code is already taken, even though no file uses it.",
        "runbook": {
            "diagnosis": "Stale code index: renaming a pickup code left "
                         "the old code's index record pointing at the "
                         "file, so the occupancy check sees the index "
                         "and reports the old code as taken.",
            "fix": "Delete the old code index immediately on rename; "
                   "occupancy checks must verify a real file exists "
                   "and self-heal by clearing stale index records.",
            "tokens": 4200,
        },
    },
    {
        "id": "T-1042",
        "user": "user-b",
        "text": "Changed a pickup code yesterday. The previous code "
                "shows as occupied whenever I try to assign it to "
                "another file, but nothing is using that code anymore.",
        "runbook": None,  # resolved by reuse, not by the runbook
    },
    {
        "id": "T-1050",
        "user": "user-c",
        "text": "A 251 MB file fails to upload to my WebDAV drive every "
                "time, smaller files work fine.",
        "runbook": {
            "diagnosis": "Single-request upload size limit (~100 MB) "
                         "on the WebDAV endpoint.",
            "fix": "Chunked upload in the web file list: split into "
                   "16 MB parts, per-part SHA-256, server-side "
                   "reassembly and verification.",
            "tokens": 3600,
        },
    },
]
