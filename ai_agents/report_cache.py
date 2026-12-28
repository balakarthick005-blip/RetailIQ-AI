"""Read/write a structured AI report without reusing mismatched evidence."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from ai_agents.schemas import BusinessReport, validate_references

ROOT=Path(__file__).resolve().parents[1]

def report_path(evidence, source):
    return ROOT/"reports"/f"retailiq_ai_report_{evidence['META']['report_date']}_{source}.json"

def read_cached(evidence, source):
    # The fallback supports the successful Day 5 report already on the user's laptop.
    for path in [report_path(evidence,source), ROOT/"reports"/f"retailiq_ai_report_{evidence['META']['report_date']}.json"]:
        try:
            data=json.loads(path.read_text(encoding="utf-8"))
            if data.get("evidence") != evidence:
                continue
            report=validate_references(BusinessReport.model_validate(data["ai_report"]),evidence)
            return report
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return None

def write_cached(evidence,source,report):
    path=report_path(evidence,source)
    path.parent.mkdir(parents=True,exist_ok=True)
    payload={"evidence":evidence,"ai_report":report.model_dump(),"status":"AI suggestions; verify before action"}
    temporary=None
    try:
        with NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as f:
            temporary=Path(f.name)
            json.dump(payload,f,indent=2,ensure_ascii=False)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path
