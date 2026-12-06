"""Check that the same-origin preview answers match the canonical service on the synthetic set."""
import json
from pathlib import Path
import subprocess
from unittest.mock import patch
from datetime import date
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
from services import source_pilot
from routes.copilot import _passport_clarification
from evaluate_source_pilot import CASES

batch = [[q, lang] for _, lang, q, *_ in CASES]
batch += [["Passport: is my upload government authenticated?", "en"]]
program = """const {guide}=require('./frontend/pilot/source-pilot.cjs');const fs=require('node:fs');
const a=JSON.parse(fs.readFileSync(0,'utf8')); console.log(JSON.stringify(a.map(([q,l])=>guide(q,l,new Date('2026-12-06')))));"""
output = json.loads(subprocess.check_output(["node","-e",program],cwd=root,input=json.dumps(batch),text=True))
for (question,lang), answer in zip(batch, output, strict=True):
    matched = source_pilot.match(question)
    safety = _passport_clarification(question.casefold(), lang) if matched == [source_pilot.PASSPORT] else None
    with patch.object(source_pilot, "today", return_value=date(2026,12,6)):
        expected = source_pilot.response(question, lang, matched, safety)
    assert tuple(answer[k] for k in ("reply","reason","official_sources","suggested_actions")) == expected, (question, answer, expected)
print(f"{len(batch)} identical canonical and preview results")
