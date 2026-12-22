import json

from auditor.cpg import dedupe, load_flows
from auditor.models import Flow


def mk(src_line: int, sink_line: int) -> dict:
    """A fake flow with one source step and one sink step."""
    return {"steps": [
        {"file": "app.py", "line": src_line, "method": "m", "code": "request.args.get('x')"},
        {"file": "app.py", "line": sink_line, "method": "m", "code": "cur.execute(q)"},
    ]}

def test_source_and_sink():
    f = Flow(**mk(26, 29))
    assert f.source.line == 26
    assert f.sink.line == 29


def test_key():
    assert Flow(**mk(26, 29)).key == "app.py:29"

def test_dedupe_groups_same_sink(tmp_path):
    p = tmp_path / "flows.json"
    p.write_text(json.dumps([mk(26, 29), mk(27, 29), mk(49, 44)]))
    grouped = dedupe(load_flows(p))
    assert sorted(grouped) == ["app.py:29", "app.py:44"]
    assert len(grouped["app.py:29"]) == 2

