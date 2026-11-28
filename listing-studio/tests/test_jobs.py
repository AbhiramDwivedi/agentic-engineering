"""Tests for the deployment & runtimes chapter (8.7) companion code. Offline, stdlib only."""
from jobs.queue import LEASE_SECONDS, JobStore, claim, complete, heartbeat, reclaim_stalled, submit


def test_submit_returns_id_without_running_and_is_idempotent():
    s = JobStore()
    a = submit(s, {"sku": "LS-1"}, "key-1")
    b = submit(s, {"sku": "LS-1"}, "key-1")
    assert a == b and len(s.jobs) == 1
    assert s.jobs[a].status == "queued" and s.jobs[a].attempts == 0


def test_heartbeat_extends_lease_and_prevents_reclaim():
    s = JobStore()
    jid = submit(s, {}, "k")
    lease = claim(s, "w1", now=0)
    assert heartbeat(s, lease, now=25)
    assert reclaim_stalled(s, now=LEASE_SECONDS + 1) == []
    assert s.jobs[jid].status == "running"


def test_stalled_job_is_reclaimed_and_redelivery_applies_side_effect_once():
    s = JobStore()
    jid = submit(s, {}, "k")
    first = claim(s, "w1", now=0)
    assert reclaim_stalled(s, now=LEASE_SECONDS + 1) == [jid]
    assert s.jobs[jid].status == "queued"
    second = claim(s, "w2", now=40)
    assert heartbeat(s, first, now=41) is False  # the old worker is told to stop
    assert complete(s, second, 42, "published") is True
    assert complete(s, first, 43, "published-again") is False
    assert complete(s, second, 44, "published-again") is False  # already done
    assert s.effects == {"k": "published"} and s.jobs[jid].attempts == 2


def test_same_key_resubmitted_after_done_does_not_repeat_effect():
    s = JobStore()
    jid = submit(s, {}, "k")
    lease = claim(s, "w1", now=0)
    complete(s, lease, 1, "published")
    assert submit(s, {}, "k") == jid
    assert len(s.effects) == 1


def test_three_attempts_then_abandoned():
    s = JobStore()
    jid = submit(s, {}, "k")
    now = 0.0
    for n in range(3):
        claim(s, f"w{n}", now=now)
        now += LEASE_SECONDS + 1
        reclaim_stalled(s, now=now)
    assert s.jobs[jid].status == "abandoned" and s.jobs[jid].result is None
    assert s.jobs[jid].attempts == 3


def test_expired_lease_cannot_renew_before_sweep():
    s = JobStore()
    submit(s, {}, "k")
    lease = claim(s, "w1", now=0)
    assert heartbeat(s, lease, now=LEASE_SECONDS + 1) is False
    assert complete(s, lease, LEASE_SECONDS + 1, "published") is False
    assert s.effects == {}


def test_stale_attempt_under_same_worker_name_is_rejected():
    s = JobStore()
    jid = submit(s, {}, "k")
    first = claim(s, "w", now=0)
    assert reclaim_stalled(s, now=31) == [jid]
    second = claim(s, "w", now=40)
    assert complete(s, first, 41, "published") is False
    assert s.effects == {}
    assert complete(s, second, 42, "published") is True
    assert len(s.effects) == 1


def test_diagram_timeline():
    s = JobStore()
    jid = submit(s, {}, "k")
    a = claim(s, "A", now=0)
    assert heartbeat(s, a, now=25) is True  # lease runs to 55
    assert reclaim_stalled(s, now=31) == []
    assert reclaim_stalled(s, now=56) == [jid]
    b = claim(s, "B", now=60)
    assert s.jobs[jid].attempts == 2
    assert heartbeat(s, a, now=61) is False
    assert complete(s, a, 61, "published") is False
    assert complete(s, b, 80, "published") is True
    assert s.effects == {"k": "published"}
