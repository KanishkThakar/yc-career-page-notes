"""Run a synthetic demo twice with different temporary workspaces."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def run_demo(workspace):
    source = workspace / "records.json"
    output = workspace / "summary.json"
    assert not output.exists()
    source.write_text('[{"value":5},{"value":7}]', encoding="utf-8")
    records = json.loads(source.read_text(encoding="utf-8"))
    summary = {"records": len(records), "total": sum(record["value"] for record in records)}
    output.write_text(json.dumps(summary, separators=(",", ":")), encoding="utf-8")
    return output.read_bytes()


with TemporaryDirectory() as first, TemporaryDirectory() as second:
    result = run_demo(Path(first))
    assert result == run_demo(Path(second))
    assert result == b'{"records":2,"total":12}'
    print(result.decode())
