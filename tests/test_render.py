"""Direct renderer tests: format only, exact strings pinned."""

import json

from sementa.render import render_json, render_payload, render_record, render_table


def test_render_json_is_sorted_and_unicode_preserving() -> None:
    assert render_json({"b": 1, "a": "café"}) == '{\n  "a": "café",\n  "b": 1\n}'
    assert json.loads(render_json([{"x": None}])) == [{"x": None}]


def test_render_record_aligns_keys_and_marks_absent_values() -> None:
    rendered = render_record({"code": "LOT-1", "chamber_id": None, "live": True, "dead": False})
    assert rendered == "code        LOT-1\nchamber_id  -\nlive        yes\ndead        no"
    assert render_record({}) == ""


def test_render_table_empty_and_ragged_rows() -> None:
    assert render_table([]) == "(none)"
    rendered = render_table(
        [
            {"code": "A", "seeds": 10},
            {"code": "LONG-CODE", "seeds": None},
        ]
    )
    lines = rendered.splitlines()
    assert lines[0] == "code       seeds"
    assert lines[1] == "---------  -----"
    assert lines[2] == "A          10   "
    assert lines[3] == "LONG-CODE  -    "


def test_render_payload_shapes() -> None:
    assert render_payload("plain text") == "plain text"
    assert render_payload(42) == "42"
    assert render_payload(None) == "-"
    assert render_payload([]) == "(none)"
    nested = render_payload(
        {"total": 3, "items": [{"code": "LOT-1"}], "meta": {"page": 1}, "empty": {}}
    )
    assert "total  3" in nested
    assert "items:\ncode" in nested
    assert "LOT-1" in nested
    assert "meta:\npage  1" in nested
    assert "empty:\n(none)" in nested
