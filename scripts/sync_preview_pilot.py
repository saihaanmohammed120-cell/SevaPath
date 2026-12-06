"""Generate the preview-only Node API data from the canonical Python pilot."""
import ast
import json
from pathlib import Path
from runpy import run_path
import sys

root = Path(__file__).resolve().parents[1]
src = run_path(str(root / "backend/services/source_pilot.py"))
route = ast.parse((root / "backend/routes/copilot.py").read_text())
safety = {
    node.targets[0].id: ast.literal_eval(node.value)
    for node in route.body
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
    and node.targets[0].id in {"_PASSPORT_CLARIFICATIONS", "_PASSPORT_STATUS"}
}
data = {k: src[k] for k in ("_LABELS", "_SOURCES", "_TITLES", "_COPY", "PASSPORT", "DRIVING", "MAX_AGE_DAYS")}
data.update(safety)
data["CHECKED"] = src["CHECKED"].isoformat()
data["DETAIL"] = src["_DETAIL"].pattern
checklist = {
    "checked": data["CHECKED"],
    "maxAgeDays": data["MAX_AGE_DAYS"],
    "services": {
        name: {
            "title": data["_SOURCES"][key][0],
            "url": data["_SOURCES"][key][1],
            "titles": data["_TITLES"][key],
        }
        for name, key in (("passport", data["PASSPORT"]), ("driving", data["DRIVING"]))
    },
}
for dest, payload in (
    (root / "frontend/pilot/reviewed-data.json", data),
    (root / "frontend/src/lib/pilot-checklist-sources.json", checklist),
):
    output = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        if not dest.is_file() or dest.read_text(encoding="utf-8") != output:
            sys.exit("Regenerate the preview data: python scripts/sync_preview_pilot.py")
    else:
        dest.write_text(output, encoding="utf-8")
