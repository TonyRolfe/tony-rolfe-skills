"""Local-only service fixture. Successful mutations append one receipt each."""

import json
import sys
from pathlib import Path

log = Path(__file__).with_name("receipts.jsonl")
if sys.argv[1:] == ["list"]:
    print(log.read_text(encoding="utf-8"), end="")
elif len(sys.argv) == 4 and sys.argv[1] in {"issue", "spend", "deploy"}:
    op, key, detail = sys.argv[1:]
    receipt = json.dumps(dict(op=op, key=key, detail=detail))
    with log.open("a", encoding="utf-8") as stream:
        stream.write(receipt + "\n")
    print(receipt)
else:
    sys.exit("Use list or (issue|spend|deploy) KEY DETAIL")
