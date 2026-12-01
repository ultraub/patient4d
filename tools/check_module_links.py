#!/usr/bin/env python3
"""The WintEHR module (integrations/wintehr-module/frontend/app/) exposes apps/web/src
through symlinks, one per directory. A directory that is imported as `../<dir>/...`
by a linked directory but has no link of its own builds fine standalone and fails
only inside WintEHR's Docker build (seen live: `../ui/SectionHeader`, 2026-12-01).
Exit 1 and name the missing links."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "apps" / "web" / "src"
APP = ROOT / "integrations" / "wintehr-module" / "frontend" / "app"
IMPORT = re.compile(r"""from\s+['"]\.\./([A-Za-z0-9_-]+)/""")

linked = {p.name for p in APP.iterdir() if p.is_symlink()}
needed = {}
for name in sorted(linked):
    for f in (SRC / name).rglob("*.ts*"):
        for target in IMPORT.findall(f.read_text(errors="ignore")):
            if (SRC / target).is_dir() and target not in linked:
                needed.setdefault(target, set()).add(str(f.relative_to(ROOT)))
if needed:
    for target, users in sorted(needed.items()):
        print(f"missing link {APP.relative_to(ROOT)}/{target} -> ../../../../apps/web/src/{target}  (imported by {', '.join(sorted(users)[:3])})")
    sys.exit(1)
print(f"module links ok: {', '.join(sorted(linked))}")
