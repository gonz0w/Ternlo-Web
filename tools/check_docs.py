"""Offline check for local Markdown files and the pinned Temper bundle."""
from hashlib import sha256
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
bundle = root / ".agent-temper"
manifest = bundle / "SHA256SUMS"
errors = []
expected = {"SOURCE.md", "SHA256SUMS"}
for line in manifest.read_text().splitlines():
    digest, name = line.split("  ", 1)
    expected.add(name)
    path = bundle / name
    if not path.is_file() or sha256(path.read_bytes()).hexdigest() != digest:
        errors.append(f"Bundle mismatch: {name}")
actual = {str(p.relative_to(bundle)) for p in bundle.rglob("*") if p.is_file()}
if expected != actual or len(actual) != 12:
    errors.append("Unexpected bundle inventory")
for folder in (root, root / "docs", bundle, bundle / "profiles", bundle / "docs/reference"):
    for doc in folder.glob("*.md"):
        for link in re.findall(r"\]\(([^)\s]+)\)", doc.read_text()):
            target = link.split("#")[0]
            if target and "://" not in target and not (doc.parent / target).is_file():
                errors.append(f"{doc.name}: missing {target}")
if errors:
    raise SystemExit("\n".join(errors))
print("Local Markdown file links and Agent Temper bundle OK")
