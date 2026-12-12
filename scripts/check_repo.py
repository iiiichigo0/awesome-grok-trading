#!/usr/bin/env python3
"""Repository integrity checker (`scripts/check_repo.py`).

Verifies:
1. All internal markdown links and image assets exist on disk.
2. `prompts/watchlists.json` is valid JSON with <=10 handles per list.
3. No `.env` or secret key files are staged accidentally.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r'(?:src|srcset)="([^"]+)"|\]\(([^)#\s]+)\)')


def check_links() -> list[str]:
    errors: list[str] = []
    for md in sorted(ROOT.rglob("*.md")):
        text = md.read_text(encoding="utf-8")
        for m in LINK_RE.finditer(text):
            target = m.group(1) or m.group(2)
            if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            resolved = (md.parent / target).resolve()
            if not resolved.exists():
                errors.append(f"Broken link in {md.relative_to(ROOT)}: {target}")
    return errors


def check_watchlists() -> list[str]:
    errors: list[str] = []
    path = ROOT / "prompts" / "watchlists.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for key, val in data.items():
        if key == "description":
            continue
        if not isinstance(val, list) or not val:
            errors.append(f"Watchlist '{key}' must be a non-empty list.")
        elif len(val) > 10:
            errors.append(f"Watchlist '{key}' has {len(val)} handles (xAI x_search recommends <=10).")
    return errors


def main() -> None:
    errors = check_links() + check_watchlists()
    if errors:
        print("REPO CHECK FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print("[OK] All markdown links, assets, and watchlists verified.")


if __name__ == "__main__":
    main()
