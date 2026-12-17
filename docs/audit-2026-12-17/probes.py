"""Offline diagnostic observations for 4f476d1. Run from the checkout with PYTHONPATH=."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from eye import (mission, project_acceptance, project_app, project_assignments, project_files,
                 project_history, project_live, project_reopen, project_repair, project_review,
                 project_watch, watch_capture, watch_feed)
from eye.llm_api import Reply
from tests.test_registry import KEEP, book
from tools import natural_context


def create(base, name):
    root = base / name
    root.mkdir()
    project_files.git(root, "init", "-q")
    project_files.exclude_state(root)
    return root


def event(session, kind, **data):
    return watch_capture.make_event("claude-code", session, kind, data)


def project(base):
    root = create(base, "owner")
    path = root / "keep.txt"
    path.write_text("invoice")
    project_files.git(root, "add", "keep.txt")
    plan = dict(version=1, vision="Invoices", constraints=[], registry=book(KEEP),
                milestones=[dict(id="keep", owner="Team", title="Save", goal="Store locally",
                                 requires=[], files=["keep.txt"], checks=[],
                                 commands=[dict(argv=["grep", "-q", "invoice", "keep.txt"],
                                                inputs=["keep.txt"])])])
    revision = mission.digest(plan)
    with mission.project(root, create=True) as p:
        p.approve(plan, revision)
        assert p.check("keep")[0]
    db = root / ".eye/watch.sqlite"
    watch_feed.record(db, event("A", "SessionStart"), None)
    sup = project_watch.Supervisor(root)
    sup.scan(start_jobs=False)
    before = sup.latest["candidate"]
    path.write_text("invoice v2")
    with mission.project(root) as p:
        assert p.check("keep")[0]
    saved = project_acceptance.record(root, "accept")
    evidence = saved["evidence"]
    acceptance = dict(different_status_candidate=before != evidence["candidate"],
                      changed=evidence["changes"]["paths"], coverage=evidence["coverage"],
                      override=saved["override"], full_check=project_acceptance.check(root)["state"])

    watch_feed.record(db, event("A", "PostToolUse", tool_name="Write",
                               tool_input=dict(file_path="keep.txt", content="invoice v2"),
                               tool_response=dict(success=True)), None)
    watch_feed.record(db, event("B", "Stop"), None)
    watch_feed.record(db, event("A", "Stop"), None)
    sup.scan(start_jobs=False)
    handoffs = dict(writer=sup.pending["keep.txt"]["events"][0]["session"],
                    attributed=[(h["session"], list(h["paths"])) for h in sup.handoffs])

    files = project_files.snapshot(root, {})
    change = sup.pending["keep.txt"]
    ev = project_review.Evidence(root, files, ["keep.txt"], sup.pending)
    item = next(i for i in ev.initial("keep.txt") if i["kind"] == "working tree")
    answer = dict(findings=[dict(rule="REQ-1", evidence=item["id"], quote="invoice",
                                 message="Check retention")])
    validated = project_review.findings(answer, plan, ev)[0]
    sup.add_finding(validated, {"keep.txt": change["after"]}, revision)
    sup.persist()
    with mission.project(root) as p:
        request = project_repair.request(p, sup.findings[-1]["id"])
        status = project_repair.resolve(p, request["id"])
        repair = dict(rule=validated["rule"], rule_name=KEEP["rule"],
                      obligation=request["obligation"]["status"], active=request["finding_present"],
                      checks=len(status["checks"]), result=status["state"])
        # Isolate the candidate freshness problem from the identifier mismatch.
        sup.add_finding(dict(validated, rule="retention"), {"keep.txt": change["after"]}, revision)
        sup.persist()
        rid = project_repair.request(p, sup.findings[-1]["id"])["id"]
        assert project_repair.check(p, rid)["latest_check"]["passed"]
        path.write_text("gone")
        stale = dict(mission=p.snapshot()["milestones"][0]["status"],
                     resolution=project_repair.resolve(p, rid)["state"],
                     actual_pass=p.check("keep")[0])
    return dict(acceptance=acceptance, handoffs=handoffs, repair=repair, stale_repair=stale)


def leases(base):
    root = create(base, "leases")
    a, b, c = [project_assignments.issue(root, actor.lower(), actor, ["keep.txt"], "save",
                                          revision="v1", joint=actor != "A") for actor in "ABC"]
    for reviewer in ("A", "B"):
        project_assignments.review(root, c["id"], reviewer)
    project_assignments.review(root, b["id"], "C")
    return dict(reviews_of_A=len(project_assignments.review_rows(root, a["id"])),
                pending_for_A=project_assignments.coordinate(root)["pending_reviews"].get(a["id"], []),
                result=project_assignments.close(root, a["id"], "completed", revision="v1", actor="A")["state"])


def scope(base):
    root = create(base, "scope")
    db = root / ".eye/watch.sqlite"
    mixed = event("A", "PostToolUse", tool_name="Read", tool_input=dict(file_path="public/a"),
                  tool_response=dict(path="private/b", text="OUTSIDE_MARKER"))
    watch_feed.record(db, mixed, None)
    records = project_reopen.build(root, scope=["public/"], include_conversation=False)
    sent = []

    def fake(messages, **kwargs):
        sent.append(messages[1]["content"])
        return Reply(text='{"findings":[]}')

    plan = dict(version=1, vision="Sample", constraints=[], milestones=[])
    project_review.audit(plan, mission.digest(plan), records, {}, fake)
    (root / "out-of-scope.txt").write_text("dummy")
    study = natural_context.files(root)
    return dict(marker_in_fake_audit="OUTSIDE_MARKER" in sent[0],
                unrelated_path_in_study_list="out-of-scope.txt" in study)


def history(base):
    root = create(base, "history")
    db = root / ".eye/watch.sqlite"
    prompt = event("A", "UserPromptSubmit", prompt="Preserve the orchid rule")
    filler = event("A", "Stop", last_assistant_message="Routine activity. " * 16)
    last = event("A", "PostToolUse", tool_name="Write", tool_input=dict(file_path="keep.txt"),
                 tool_response=dict(success=True))
    watch_feed.record_many(db, [(prompt, None)] + [(filler, None)] * 19999 + [(last, None)])
    changes = {"keep.txt": dict(events=[dict(id=20001, session="A")])}
    rows = project_history.snapshot(db, 20001, changes)
    live, partial = project_live.history(root, 20001)
    records = project_reopen.build(root, through=20001, scope=["keep.txt"])
    reopen = project_reopen.select(records, explicit=["watch:20001"])
    audit = project_reopen.audit(records, rows=80, budget=48000)
    return dict(events=20001, journal_bytes=db.stat().st_size, scanned=len(rows),
                first_in_scan=rows[0]["id"], live_rows=len(live), live_partial=partial,
                explicit_missing=reopen["explicit_missing"], selection_complete=reopen["complete"],
                audit_rows=len(audit["selected"]), audit_complete=audit["complete"])


def install(base):
    root = create(base, "install")
    target = root / ".opencode/plugins/divergence-eye.js"
    target.parent.mkdir(parents=True)
    target.write_text("// local customization")
    project_files.git(root, "add", ".opencode")
    project_app.opencode_setup(root)
    return dict(tracked_plugin_overwritten=target.read_text() != "// local customization")


def trimming(base):
    root = create(base, "trim")
    (root / "long.txt").write_text("x" * 4000)
    files = project_files.snapshot(root, {})
    changes = project_files.changes({}, files)
    plan = dict(version=1, vision="Sample", constraints=[], milestones=[])
    seen = []

    def fake(messages, **kwargs):
        seen.extend(row["kind"] for row in json.loads(messages[1]["content"])["evidence"])
        return Reply(text='{"findings":[]}')

    result = project_review.review(root, plan, files, changes, ["long.txt"], fake, budget=600)
    return dict(supplied_kinds=seen, marked_content=sorted(result.content),
                marked_metadata_only=sorted(result.metadata_only))


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        base = Path(temp)
        print(json.dumps(dict(**project(base), leases=leases(base), scope=scope(base),
                              history=history(base), install=install(base), trimming=trimming(base)), indent=2))
