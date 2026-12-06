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
output = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
dest = root / "frontend/pilot/reviewed-data.json"
if "--check" in sys.argv:
    if dest.read_text(encoding="utf-8") != output:
        sys.exit("Regenerate the preview data: python scripts/sync_preview_pilot.py")
else:
    dest.write_text(output, encoding="utf-8")
