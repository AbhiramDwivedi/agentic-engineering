"""Tests for the governance chapter (8.6) companion code. Offline, stdlib + pydantic."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from governance import RecordWriter, disclosure_label

FIXED = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)


def _writer(tmp_path):
    return RecordWriter(tmp_path / "records.jsonl", now=lambda: FIXED)


def _write(w, **over):
    base = dict(actor="listing-agent", action="publish_listing", reason="passed review",
                model="claude-sonnet-5-5", prompt_version="copy-v3",
                subject="listing:bunk-bed-0417", run_id="run-1", status="proposed")
    base.update(over)
    return w.write(**base)


def test_one_json_line_per_record(tmp_path):
    w = _writer(tmp_path)
    _write(w)
    _write(w, action="reprice")
    lines = (tmp_path / "records.jsonl").read_text().splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert first["record_id"] == "rec-000001"
    assert first["at"] == FIXED.isoformat()
    assert first["overridden_by"] is None


def test_override_is_recorded(tmp_path):
    w = _writer(tmp_path)
    _write(w, overridden_by="merchant-42")
    assert w.read_all()[0].overridden_by == "merchant-42"


def test_append_only_correction_leaves_original_untouched(tmp_path):
    w = _writer(tmp_path)
    _write(w)
    before = (tmp_path / "records.jsonl").read_text()
    fix = w.correct("rec-000001", actor="reviewer-7", action="unpublish_listing",
                    reason="wrong price", model="claude-sonnet-5-5", prompt_version="copy-v3",
                    subject="listing:bunk-bed-0417", run_id="run-1", status="approved")
    after = (tmp_path / "records.jsonl").read_text()
    assert after.startswith(before)
    assert fix.corrects == "rec-000001" and fix.record_id == "rec-000002"


def test_reopen_continues_numbering(tmp_path):
    _write(_writer(tmp_path))
    assert _write(_writer(tmp_path)).record_id == "rec-000002"


def test_failed_validation_does_not_burn_or_duplicate_ids(tmp_path):
    w = _writer(tmp_path)
    assert _write(w).record_id == "rec-000001"
    with pytest.raises(ValidationError):
        _write(w, status="bogus")
    assert _write(w).record_id == "rec-000002"
    assert _write(_writer(tmp_path)).record_id == "rec-000003"


def test_unpersisted_write_stops_the_action(tmp_path, monkeypatch):
    w = _writer(tmp_path)
    real_open = Path.open

    def failing_open(self, mode="r", *a, **k):
        if mode == "a":
            raise OSError("disk full")
        return real_open(self, mode, *a, **k)

    monkeypatch.setattr(Path, "open", failing_open)
    ran = []
    with pytest.raises(OSError):
        approval = _write(w, status="approved")  # raises, so the next line never runs
        ran.append(approval)
    assert ran == [] and w._count == 0


def _exec_fields(**over):
    base = dict(actor="system", action="publish_listing", reason="published",
                model="claude-sonnet-5-5", prompt_version="listing-copy@v14",
                subject="listing:bunk-bed-0417", run_id="run-1")
    base.update(over)
    return base


def test_execute_records_outcome(tmp_path):
    w = _writer(tmp_path)
    approval = _write(w, status="approved")
    done = w.execute(approval, lambda: None, **_exec_fields())
    assert done.status == "executed" and done.outcome_of == approval.record_id


def test_execute_failure_records_failed_and_reraises(tmp_path):
    w = _writer(tmp_path)
    approval = _write(w, status="approved")

    def boom():
        raise RuntimeError("storefront down")

    with pytest.raises(RuntimeError):
        w.execute(approval, boom, **_exec_fields())
    last = w.read_all()[-1]
    assert last.status == "failed" and last.reason == "storefront down"
    assert last.outcome_of == approval.record_id


def test_execute_requires_approval(tmp_path):
    w = _writer(tmp_path)
    proposed = _write(w)
    with pytest.raises(ValueError):
        w.execute(proposed, lambda: None, **_exec_fields())


def test_crash_between_approval_and_action_is_reconciled(tmp_path):
    w = _writer(tmp_path)
    approval = _write(w, status="approved")
    assert [r.record_id for r in _writer(tmp_path).unfinished()] == [approval.record_id]
    w.execute(approval, lambda: None, **_exec_fields())
    assert _writer(tmp_path).unfinished() == []


def test_bunk_bed_trace_matches_chapter(tmp_path):
    w = _writer(tmp_path)
    common = dict(model="claude-sonnet-5-5", prompt_version="listing-copy@v14",
                  subject="listing:bunk-bed-0417", run_id="run-0417")
    w.write(actor="listing-agent", action="publish_listing", status="proposed",
            reason="new listing with a rail-height safety claim", output_ref="draft-a1", **common)
    approval = w.correct("rec-000001", actor="merchandiser-7", action="publish_listing",
                         status="approved", overridden_by="merchandiser-7",
                         reason="rail height overstated; claim cut", output_ref="draft-a2", **common)
    w.execute(approval, lambda: None, actor="publisher", action="publish_listing",
              reason="published", output_ref="draft-a2", **common)
    at = FIXED.isoformat()
    base = dict(at=at, delegated_by=None, **common)
    assert [r.model_dump() for r in w.read_all()] == [
        dict(record_id="rec-000001", actor="listing-agent", action="publish_listing",
             reason="new listing with a rail-height safety claim", status="proposed",
             output_ref="draft-a1", overridden_by=None, corrects=None, outcome_of=None, **base),
        dict(record_id="rec-000002", actor="merchandiser-7", action="publish_listing",
             reason="rail height overstated; claim cut", status="approved",
             output_ref="draft-a2", overridden_by="merchandiser-7", corrects="rec-000001",
             outcome_of=None, **base),
        dict(record_id="rec-000003", actor="publisher", action="publish_listing",
             reason="published", status="executed", output_ref="draft-a2",
             overridden_by=None, corrects=None, outcome_of="rec-000002", **base),
    ]
    assert _writer(tmp_path).unfinished() == []


def test_disclosure_label():
    assert disclosure_label(surface="chat", ai_generated=True).startswith("You are chatting")
    assert disclosure_label(surface="listing", ai_generated=True) == "Written by AI."
    assert "reviewed by a person" in disclosure_label(
        surface="listing", ai_generated=True, human_reviewed=True)
    assert disclosure_label(surface="listing", ai_generated=False) == ""
