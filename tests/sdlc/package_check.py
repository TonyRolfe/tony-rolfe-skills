"""Check that both standalone packages contain the same SRS and resolve their links."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def check_package(name):
    folder = (ROOT / name).resolve()
    pending = [folder / "SKILL.md"]
    seen = set()
    while pending:
        page = pending.pop()
        if page in seen:
            continue
        seen.add(page)
        for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            target = (page.parent / link).resolve(strict=True)
            if not target.is_relative_to(folder):
                raise SystemExit(f"Non-portable link in {page}: {link}")
            pending.append(target)
    unused = set(folder.rglob("*.md")) - seen
    if unused:
        raise SystemExit(f"Unreachable resources: {unused}")
    print(f"{name}: {len(seen)} linked Markdown files including entry point")


for skill in ("sdlc", "to-srs"):
    check_package(skill)
for relative in ("references/requirements.md", "assets/srs.md"):
    if (ROOT / "sdlc" / relative).read_bytes() != (ROOT / "to-srs" / relative).read_bytes():
        raise SystemExit(f"Refresh to-srs/{relative} from sdlc/{relative}")
print("Standalone SRS resources match")
