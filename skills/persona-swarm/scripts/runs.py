"""Run lifecycle. A caller owns native worker creation and evidence review."""

import json
import re
from copy import deepcopy
from datetime import datetime
from itertools import combinations, groupby
from pathlib import Path

import adaptive as waves
import control
import progressive as disclosure
import sessions
import tokens
import video as clips
from analytics import compare, compatible
from insights import saturation
from integrity import (
    audit,
    check_review,
    check_worker,
    counts,
    derive,
    final_status,
    load_run,
    snapshot_digest,
    unique,
    verify_snapshot,
)
from profiles import ROUTES, brief, config, diversity, generate, role_data, scenario
from render import comparison_md, radar_svg, render
from scenario_audit import inspect_brief
from scheduler import (
    budget,
    charge,
    initialize_schedule,
    payload,
    queue,
    reserve_slot,
    verify_schedule,
)
from storage import ROOT, atomic, clean, confined, digest, parse, read, require, validate


def now():
    return datetime.now().astimezone()


def completed(p):
    directory = p.path("runs")
    if directory.exists():
        for name in sorted(
            (
                x.name
                for x in directory.iterdir()
                if re.fullmatch(r"\d{4}-\d\d-\d\d_\d{3,}", x.name)
            ),
            key=lambda n: (n[:10], int(n[11:])),
            reverse=True,
        ):
            path = p.run(name, "manifest.json")
            if path.exists() and read(path)["status"] == "complete":
                yield name


def select(p, rid=None):
    rid = rid or next(completed(p), None)
    require(rid, "No complete run. Finish an evaluation or specify --run ID")
    return load_run(p, rid)


def reserve(p):
    date = now().date().isoformat()
    n = 1
    while True:
        rid = f"{date}_{n:03}"
        try:
            p.run(rid).mkdir(parents=True)
            return rid
        except FileExistsError:
            n += 1


def inputs(p, evidence):
    sources = []
    for leaf in dict.fromkeys(evidence or []):
        require(not clips.is_media(leaf), "Use video and --video for reviewed media")
        path = confined(p.root, leaf)
        parts = tuple(s.casefold() for s in Path(leaf).parts)
        private = ".persona-swarm" in parts
        transcript = parts[:2] == (".persona-swarm", "evidence")
        require(
            path.is_file()
            and (not private or transcript)
            and not set(parts) & {".git", ".agents"}
            and clean(leaf) == leaf,
            f"Provide a de-identified, project-relative product file: {leaf}",
        )
        sources.append({"path": leaf, "sha256": digest(path.read_bytes())})
    return sources


def unchanged(p, m):
    if "video" in m:
        return clips.load(p, clips.identifier(m["video"])) == m["video"]
    return inputs(p, [x["path"] for x in m["inputs"]]) == m["inputs"]


def plan(people, scenarios, th):
    assignments = []
    skipped = []
    for index, person in enumerate(people, 1):
        available = []
        for task in scenarios:
            if "*" in task["roles"] or person["type"] in task["roles"]:
                available.append(task["id"])
            else:
                reason = (
                    "บทบาทนี้อยู่นอกขอบเขตภารกิจ"
                    if th
                    else "Role outside the scenario's eligible audience"
                )
                skipped.append(
                    {"persona_id": person["id"], "scenario_id": task["id"], "reason": reason}
                )
        assignments.append(
            {
                "id": f"a-{index:03}",
                "persona_id": person["id"],
                "scenarios": available,
                "status": "pending" if available else "skipped",
                "attempts": 0,
                "unstarted": 0,
                "errors": [],
            }
        )
    return assignments, skipped


def begin(
    p,
    command,
    *,
    kind="native",
    bias=None,
    capacity=1,
    method=None,
    preset=None,
    language=None,
    scenario_ids=None,
    product_version=None,
    evidence=None,
    video=None,
    progressive=None,
    step_ms=None,
    baseline=None,
    accept_single=False,
    agents=None,
    token_budget=None,
    approve_estimate=False,
    adaptive=False,
    business=False,
    preview=False,
    variant=None,
    behavioral=False,
    direct_browser=False,
    execution=None,
    autonomous=False,
    target=None,
    stop_before=None,
    devices=None,
    require_direct=False,
    control_slots=None,
    max_actions=None,
    timeout_seconds=None,
):
    require(
        kind != "single-agent" or accept_single,
        "Get user consent for sequential simulation and pass --accept-single",
    )
    if command == "swarm" and agents == 100:
        agents = None
    require(agents is None or command == "custom", "Use custom --agents N")
    if autonomous:
        require(
            execution in control.DIRECT,
            "Select --computer-use or --execution browser for --autonomous",
        )
        require_direct = True
    if video is not None:
        require(
            not evidence
            and not direct_browser
            and not target
            and execution in (None, "auto", "evidence"),
            "Use video alone as shared evidence without direct interaction",
        )
    policy = control.plan(
        execution,
        evidence or video,
        target,
        stop_before,
        devices,
        require_direct,
        control_slots,
        max_actions,
        timeout_seconds,
    )
    if autonomous:
        policy["autonomous"] = True
    if policy:
        require(not direct_browser, "Choose one execution policy, omit --direct-browser")
        behavioral = True
        direct_browser = "target" in policy
        capacity = min(capacity, policy.get("control_slots", capacity))
    require(token_budget is None or token_budget > 0, "--token-budget must be positive")
    require(capacity > 0, "--capacity must be positive")
    public, brand = brief(p, "product"), brief(p, "brand")
    if variant:
        public = variant["task"]
    require(public, "Add sanitized public context to .persona-swarm/product.md")
    require(
        not direct_browser or (behavioral and kind != "single-agent"),
        "Direct browser requires --behavioral and independent workers",
    )
    clip = clips.load(p, video) if video is not None else None
    sources = clips.inputs(clip) if clip else inputs(p, evidence)
    if progressive:
        require(
            not variant
            and kind != "single-agent"
            and not direct_browser
            and not target
            and (policy or {}).get("mode", "evidence") == "evidence",
            "Use progressive only with isolated shared evidence",
        )
    sequence = disclosure.prepare(p, progressive, step_ms, clip, sources)
    if behavioral and not clip:
        for source in sources:
            name = source["path"]
            if name.lower().endswith(".png"):
                from behavior import validate_png

                require(
                    name.startswith(".persona-swarm/evidence/") and name.endswith(".redacted.png"),
                    "Review and redact screenshots before attaching .redacted.png evidence",
                )
                validate_png(confined(p.root, name).read_bytes())
            else:
                require(
                    Path(name).suffix.lower() in {".md", ".txt", ".json", ".csv", ".html"},
                    "Use sanitized text or reviewed .redacted.png evidence",
                )

    fingerprint = digest(json.dumps([public, brand, sources], sort_keys=True))
    if command == "retest":
        require(
            baseline and sources, "Retest requires --baseline ID and --evidence FILE or --video ID"
        )
        old = load_run(p, baseline)
        prior = old["manifest"]
        require(
            disclosure.protocol(sequence) == disclosure.protocol(prior.get("progressive")),
            "Repeat the progressive source, mode and window for retest",
        )
        require(
            clips.protocol(clip) == clips.protocol(prior.get("video")),
            "Repeat the video protocol and available channels for matched retests",
        )
        require(
            policy == prior.get("execution"),
            "Repeat the baseline execution policy for a matched retest",
        )
        require(
            (behavioral, direct_browser)
            == (bool(prior.get("behavioral")), bool(prior.get("direct_browser"))),
            "Explicitly repeat the baseline behavioral and direct-browser flags, or start a new run",
        )
        require(
            "bias" in prior, "Legacy baseline lacks the bias protocol. Start a fresh evaluation"
        )
        if bias is None:
            bias = prior["bias"]
        require(bias == prior["bias"], "Retest must use the same --bias as the baseline")
        require("experiment_key" not in prior, "Repeat the experiment design for a new comparison")
        require(
            prior["status"] == "complete"
            or (
                (
                    prior.get("admission", {}).get("stop") == "saturation"
                    or prior.get("adaptive", {}).get("locked") == prior["counts"]["completed"] > 0
                )
                and not prior["counts"]["failed"]
            ),
            "Use a completed baseline or a verified adaptive stop",
        )
        require(not business or prior.get("business"), "Retest preserves the business protocol")
        require(not adaptive or "adaptive" in prior, "Retest preserves the cohort policy")
        adaptive = "adaptive" in prior
        business = prior.get("business", False)
        require(prior["kind"] == kind, "Choose the same --kind as the baseline")
        require(
            sorted(x["sha256"] for x in sources) != sorted(x["sha256"] for x in prior["inputs"]),
            "Supply new evidence for retest",
        )
        require(not scenario_ids and not preset, "Retest preserves scenarios and preset")
        if method is None:
            method = prior["method"]
        cfg = deepcopy(prior["config"])
        from profiles import DEFAULTS

        for key in (
            "moderate_tokens",
            "high_tokens",
            "very_high_tokens",
            "wave_size",
            "quiet_waves",
        ):
            cfg["evaluation"].setdefault(key, DEFAULTS["evaluation"][key])
        cfg["product"]["version"] = clean(product_version or "unspecified")
        if language:
            cfg["evaluation"]["language"] = language
        scope = prior["scope"]
        people, scenarios, rubric = old["personas"], old["scenarios"], prior["rubric"]
        guides = read(p.run(baseline, "context.json"))["guides"]
    else:
        require(not baseline, "Use --baseline with retest")
        require(
            command != "quick" or not scenario_ids or len(scenario_ids) == 1,
            "Quick covers one task. Select one --scenario or use full",
        )
        scope = command
        cfg = config(
            p,
            preset,
            language,
            product_version,
            scenario_ids or ROUTES.get(command),
            command,
            agents=agents,
        )
        if variant:
            cfg["product"].update(task=public, success=variant["success"])
            cfg["memory"]["enabled"] = False
            cfg["personas"] = variant["personas"]
            validate("config", cfg)
        scenarios = [scenario(p, key) for key in cfg["scenarios"]]
        people = generate(p, cfg, quick=scope == "quick", save=not preview)
        guides = {person["type"]: role_data(p, person["type"])[2] for person in people}
        rubric = (ROOT / "references/scoring-system.md").read_text(encoding="utf8")
    if autonomous:
        require(
            len(scenarios) == 1 and cfg["product"].get("task", "").strip(),
            "Use one --scenario and specify a product task for the autonomous goal",
        )
    if bias is None:
        bias = "standard"
    require(bias in ("standard", "strict", "adversarial"), "Invalid bias level")
    require(
        bias != "adversarial" or kind != "single-agent",
        "Adversarial requires independent native reviewers",
    )
    if token_budget is not None:
        cfg["evaluation"]["token_budget"] = token_budget
    validate("config", cfg)
    require(
        len(people) <= min(100, cfg["evaluation"].get("max_agents", 100)),
        "Use at most 100 profiles and respect max_agents",
    )
    th = cfg["evaluation"]["language"] == "th"
    # Interleave types so an early batch isn't dominated by one high-count role.
    if command != "retest":
        people.sort(key=lambda p: int(p["id"].rsplit("-", 1)[1]))
        if autonomous and len(policy["devices"]) == 2:
            # With an even number of roles, plain rotation always assigns a
            # given role to one device. Alternate the starting side per round.
            ordered = []
            for i, (_, group) in enumerate(
                groupby(people, key=lambda p: p["id"].rsplit("-", 1)[1])
            ):
                row = list(group)
                if len(ordered) % 2 != i % 2 and len(row) > 1:
                    row = row[1:] + row[:1]
                ordered.extend(row)
            people = ordered
    if adaptive and command != "retest":
        people = waves.diversify(people, scenarios)
    assignments, skipped = plan(people, scenarios, th)
    if business:
        require(
            any(
                j["scenarios"] and p["type"] != "brand"
                for j, p in zip(assignments, people, strict=True)
            ),
            "Business evaluation requires an eligible customer",
        )
    require(
        any(a["scenarios"] for a in assignments),
        "No eligible pairs. Add the relevant persona type or change --scenario",
    )
    limitations = []
    if not brand:
        limitations.append(
            "ไม่มีเกณฑ์แบรนด์ จึงไม่ให้คะแนนความสอดคล้อง"
            if th
            else "No brand benchmark. Brand consistency is N/A."
        )
    if kind != "native":
        limitations.append(
            ("ไม่มีผู้ประเมินอิสระ" if th else "No independent native workers") + f" ({kind})."
        )
    m = {
        "schema_version": 1,
        "created_at": now().isoformat(),
        "finished_at": None,
        "version": "0.7.2",
        "analysis_revision": 2,
        "bias": bias,
        "kind": kind,
        "status": "running",
        "command": command,
        "scope": scope,
        "config": cfg,
        "brand_available": bool(brand),
        "fingerprint": fingerprint,
        "rubric_version": digest(rubric),
        "rubric": rubric,
        "unit": "0-10",
        "baseline": baseline,
        "assignments": assignments,
        "skipped": skipped,
        "limitations": limitations,
        "method": clean(
            method or ("ตรวจเอกสารที่ให้มา" if th else "Shared, read-only evidence review")
        ),
        "capacity": min(
            1 if kind == "single-agent" else capacity, cfg["evaluation"]["max_concurrent_agents"]
        ),
        "inputs": sources,
    }
    if sequence:
        m["progressive"] = sequence
        limitations.append(
            "การตัดสินใจจำลองจากหลักฐานที่เปิดทีละช่วง ไม่ใช่ข้อมูลการรับชมของคนจริง"
            if th
            else "Sequential decisions are simulated. No human retention or reading time was measured."
        )
    if clip:
        m["video"] = clip
        if not method:
            m["method"] = "หลักฐานวิดีโอร่วม" if th else "Shared video evidence"
        limitations.append(
            "ใช้หลักฐานร่วมจากแหล่งเดียว เวลาในคลิปไม่ใช่เวลาปฏิบัติงานของผู้ประเมิน"
            if th
            else "One shared video source. Clip timestamps do not measure worker task time."
        )
    if behavioral:
        m["behavioral"] = True
    if policy:
        m["execution"] = policy
        if not method:
            m["method"] = ("วิธีที่ขอ" if th else "Requested mode") + " · " + policy["mode"]
    if direct_browser:
        m["direct_browser"] = True
    if variant:
        m["experiment_key"] = variant["key"]
    ctx = {"product": public, "brand": brand, "scenarios": scenarios, "guides": guides}
    m["diversity"] = diversity(people)
    if m["diversity"]["duplicates"]:
        limitations.append(
            "พบโปรไฟล์ที่ซ้ำกัน ตรวจสอบก่อนเริ่มงาน" if th else "Review duplicate profiles before dispatch."
        )
    if m["diversity"].get("similar"):
        limitations.append(
            "ตรวจคู่โปรไฟล์ที่คล้ายกันก่อนเริ่มงาน"
            if th
            else "Inspect similar profile pairs before dispatch."
        )
    size = sum(confined(p.root, x["path"]).stat().st_size for x in sources)
    if business:
        m["business"] = True
    if adaptive:
        locked = None
        if variant:
            locked = len(waves.eligible(m))
        if command == "retest":
            locked = prior["counts"]["completed"]
        m["adaptive"] = {
            "increment": cfg["evaluation"]["wave_size"],
            "quiet_waves": cfg["evaluation"]["quiet_waves"],
            "locked": locked,
        }
    initialize_schedule(m, people, ctx, size, approve_estimate or token_budget is not None)
    waves.refresh(m, people, [])
    if preview:
        plan_preview = tokens.preflight(m)
        if sequence:
            plan_preview["progressive"] = {
                **{k: sequence[k] for k in ("source", "mode", "step_ms")},
                "checkpoints": len(sequence["steps"]),
            }
        if clip:
            plan_preview["video"] = {
                "level": clip["level"],
                "channels": clips.channels(clip),
                "fallback": clip["fallback"],
                "media_bytes": size,
            }
        return plan_preview
    m["counts"] = counts(m)
    if not baseline and cfg["memory"]["enabled"] and cfg["memory"]["compare_previous_run"]:
        for rid in completed(p):
            candidate = load_run(p, rid)
            if compatible(candidate, {"manifest": m, "personas": people, "scenarios": scenarios}):
                m["baseline"] = rid
                break
    if variant and variant.get("study_runs"):
        m["study_runs"] = variant["study_runs"]
        rid = variant["run_id"]
    else:
        rid = reserve(p)
    m["run_id"] = rid
    m["snapshot_digest"] = snapshot_digest(m, people, ctx)
    validate("manifest", m)
    atomic(p.run(rid, "PERSONAS.json"), people)
    atomic(
        p.run(rid, "context.json"),
        ctx,
    )
    atomic(p.run(rid, "manifest.json"), m)
    fields = {
        "product": public,
        "task": cfg["product"]["task"],
        "success": cfg["product"]["success"],
    }
    fields.update(
        {s["id"] + "." + k: s[k] for s in scenarios for k in ("task", "success", "start") if k in s}
    )
    report = inspect_brief(fields, cfg["evaluation"]["language"])
    atomic(p.run(rid, "SCENARIO-AUDIT.json"), report)
    return {**queue(m), "scenario_flags": report["flags"]}


def update_waves(p, m, *, verify=False):
    if "adaptive" in m:
        rid = m["run_id"]
        workers = [
            read(p.run(rid, "agents", j["id"] + ".json"))
            for j in m["assignments"]
            if j["status"] == "complete"
        ]
        waves.refresh(m, read(p.run(rid, "PERSONAS.json")), workers, verify=verify)


def persist(p, m):
    update_waves(p, m)
    m["counts"] = counts(m)
    m["budget"] = budget(m)
    verify_schedule(m)
    atomic(p.run(m["run_id"], "manifest.json"), validate("manifest", m))


def complete_pending_write(p, rid):
    """Replay a journal if a process stopped between the two atomic file replacements."""
    journal = p.run(rid, ".transition.json")
    if journal.exists():
        data = read(journal)
        m = validate("manifest", data["manifest"])
        agent = validate("agent", data["agent"])
        require(m["run_id"] == rid and m["status"] == "running", "Bad transition journal")
        current = read(p.run(rid, "manifest.json"))
        require(
            current["status"] == "running"
            and current["run_id"] == rid
            and current["fingerprint"] == m["fingerprint"]
            and current["created_at"] == m["created_at"],
            "Stale transition journal",
        )
        atomic(p.run(rid, "agents", agent["assignment_id"] + ".json"), agent)
        persist(p, m)
        journal.unlink()


def running(p, rid):
    complete_pending_write(p, rid)
    m = validate("manifest", read(p.run(rid, "manifest.json")))
    require(
        m["status"] == "running" and m["run_id"] == rid,
        "Use an open run. Finalized results are immutable",
    )
    require("admission" in m, "Open legacy run. Finish it with its original Skill before upgrading")
    verify_schedule(m)
    control.verify(m)
    clips.verify_manifest(m)
    disclosure.verify(m)
    update_waves(p, m, verify=True)
    if "snapshot_digest" in m:
        verify_snapshot(m, read(p.run(rid, "PERSONAS.json")), read(p.run(rid, "context.json")))
    if "study_runs" in m and m["admission"]["initial_budget"] is not None:
        # Refresh under the project lock. Only accounting crosses arms, never answers.
        pressure = 0
        for other in m["study_runs"]:
            if other == rid:
                continue
            complete_pending_write(p, other)
            peer = validate("manifest", read(p.run(other, "manifest.json")))
            require(
                peer["run_id"] == other and peer["study_runs"] == m["study_runs"],
                "Changed study roster",
            )
            verify_schedule(peer)
            b = peer["budget"]
            require(b["limit"] is not None, "Missing study allocation")
            pressure += b["used"] + b["reserved"] + tokens.pending_cost(peer) - b["limit"]
        m["admission"]["peer_pressure"] = max(0, pressure)
    return m


def checkpoint(
    p,
    rid,
    action="checkpoint",
    capacity=None,
    token_budget=None,
    reason=None,
    approve_estimate=False,
):
    m = running(p, rid)
    ctx = read(p.run(rid, "context.json"))
    people = unique(read(p.run(rid, "PERSONAS.json")), "id")
    completed_jobs = []
    for a in m["assignments"]:
        if a["status"] in ("complete", "failed"):
            record = validate("agent", read(p.run(rid, "agents", a["id"] + ".json")))
            require(
                record["status"] == a["status"] and record["attempts"] == a["attempts"],
                "Worker checkpoint disagrees",
            )
            if a["status"] == "complete":
                check_worker(m, a, people[a["persona_id"]]["type"], record["result"])
                completed_jobs.append(record)
    if action == "pause":
        require(reason and reason.strip(), "Supply --reason")
        m["paused"] = clean(reason)
    if action == "resume":
        require(
            m["fingerprint"]
            == digest(json.dumps([ctx["product"], ctx["brand"], m["inputs"]], sort_keys=True))
            and unchanged(p, m),
            "Changed snapshot or evidence. Restore it before resuming",
        )
        require(diversity(list(people.values())) == m["diversity"], "Changed profile snapshot")
        if token_budget is not None:
            require(
                token_budget > 0 and token_budget >= m["budget"]["used"] + m["budget"]["reserved"],
                "New token budget must cover spent and active work",
            )
            m["config"]["evaluation"]["token_budget"] = token_budget
        if capacity is not None:
            require(capacity > 0, "Use a positive capacity")
            m["capacity"] = min(
                capacity if m["kind"] != "single-agent" else 1,
                m.get("execution", {}).get("control_slots", capacity),
                m["config"]["evaluation"]["max_concurrent_agents"],
            )
            require(
                m["capacity"] >= len(queue(m)["active"]) + len(queue(m).get("review_active", [])),
                "Wait for active work before reducing capacity",
            )
        m["paused"] = None
    if action in ("pause", "resume"):
        if "admission" in m:
            info = m["admission"]
            if approve_estimate or token_budget is not None:
                info["approved"] = True
            info["events"].append(
                {
                    "action": action,
                    "reason": m["paused"],
                    "budget": m["config"]["evaluation"].get("token_budget"),
                    "approved": info["approved"],
                    "completed": m["counts"]["completed"],
                }
            )
        persist(p, m)
    return {
        **queue(m),
        **({"usage": tokens.usage(m)} if "admission" in m else {}),
        "completed_ids": [a["assignment_id"] for a in completed_jobs],
        "failed_ids": [a["id"] for a in m["assignments"] if a["status"] == "failed"],
        "saturation": saturation(m, completed_jobs, {"missing": []}),
    }


def record(p, m, a, person, result=None):
    agent = {
        "assignment_id": a["id"],
        "persona_id": person["id"],
        "type": person["type"],
        "revision": person["revision"],
        "status": a["status"],
        "attempts": a["attempts"],
        "errors": a["errors"],
        "result": result,
    }
    validate("agent", agent)
    if a["status"] == "skipped":
        atomic(p.run(m["run_id"], "agents", a["id"] + ".json"), agent)
        return
    journal = p.run(m["run_id"], ".transition.json")
    atomic(journal, {"manifest": m, "agent": agent})
    complete_pending_write(p, m["run_id"])


def transition(
    p,
    rid,
    action,
    assignment,
    *,
    body="",
    error=None,
    final=False,
    not_started=False,
    tokens_used=None,
):
    m = running(p, rid)
    a = unique(m["assignments"], "id").get(assignment)
    require(a, "Use an assignment ID from queue")
    person = unique(read(p.run(rid, "PERSONAS.json")), "id")[a["persona_id"]]
    response = {}
    if action == "start":
        require(
            a["id"] in queue(m)["queue"], "Start one of the available queue IDs, or wait for a slot"
        )
        ctx = read(p.run(rid, "context.json"))
        require(
            unchanged(p, m),
            "Evidence changed mid-run. Restore it or start a new run",
        )
        reserve_slot(m, a)
        response = payload(m, a, person, ctx)
        if "progressive" in m:
            m["progressive"]["records"][disclosure.key(a)] = []
            response["checkpoint"] = disclosure.reveal(p, m, a)
        if "target" in m.get("execution", {}):
            response["challenge"] = control.challenge(p, m, a)
            response["attempt"] = a["attempts"]
            if sessions.enabled(m):
                response["session"] = sessions.reserve(a)
                response["goal"] = m["config"]["product"]["task"]
    else:
        require(a["status"] == "active", "Reserve the assignment with start before submit or fail")
        if "progressive" in m and not_started:
            require(
                not m["progressive"]["records"][disclosure.key(a)], "Cannot erase a started attempt"
            )
        if sessions.enabled(m):
            sessions.before_transition(a, action, not_started)
        if action == "submit":
            require(
                unchanged(p, m),
                "Evidence changed while active. Record fail --final and start a new run",
            )
        result = None
        if action == "submit":
            try:
                worker = clean(parse(body))
                check_worker(m, a, person["type"], worker)
                result = worker
            except ValueError as exc:
                if sessions.enabled(m) or "progressive" in m:
                    raise
                error = str(exc)[:800]
        charge(a, not_started, tokens_used, body)
        if error:
            a["unstarted"] += int(not_started)
            a["errors"].append(clean(error))
            a["status"] = "failed" if final or a["attempts"] == 2 else "pending"
            response.update(error=a["errors"][-1], retry=a["status"] == "pending")
        else:
            require(result, "Provide an error reason for failures")
            a["status"] = "complete"
        if a["status"] != "pending":
            m["counts"] = counts(m)
            m["budget"] = budget(m)
            verify_schedule(m)
            validate("manifest", m)
            record(p, m, a, person, result)
            update_waves(p, m)
            return {**queue(m), **response}
    persist(p, m)
    return response if action == "start" else {**queue(m), **response}


def review_transition(
    p, rid, action, role, *, body="", tokens_used=None, not_started=False, error=None
):
    m = running(p, rid)
    job = unique(m.get("review_jobs", []), "role").get(role)
    require(job, "Select an adversarial reviewer role")
    if action == "review-start":
        require(
            role in queue(m)["review_queue"], "Reviewer unavailable. Check the queue and budget"
        )
        reserve_slot(m, job)
    else:
        require(job["status"] == "active", "Reserve this reviewer first")
        if action == "review-submit":
            result = clean(parse(body))
            require(result["role"] == role, "Reviewer role mismatch")
            job["result"] = result
            job["status"] = "complete"
            validate("review-job", job)
            check_review(m, {"reviewers": [j["result"] for j in m["review_jobs"] if "result" in j]})
        else:
            require(error and error.strip(), "Explain the failed review")
            job["errors"].append(clean(error))
            job["unstarted"] += int(not_started)
            job["status"] = "pending" if job["attempts"] < 2 else "failed"
        charge(job, not_started, tokens_used, body)
    persist(p, m)
    return queue(m)


def export(p, e):
    m = e["manifest"]
    options = m["config"]["output"]
    files = {}
    formats = options["formats"]
    for name, body in render(e).items():
        if (
            (name.endswith((".md", ".svg")))
            and "markdown" in formats
            and (name != "BACKLOG.md" or options["generate_backlog"])
        ):
            files[name] = body
        if name.endswith(".html") and "html" in formats and options["generate_dashboard"]:
            files[name] = body
    if "json" in formats:
        files["REPORT.json"] = e
    for name, body in files.items():
        atomic(p.run(m["run_id"], name), body)
    return {
        "path": str(p.run(m["run_id"])),
        "status": m["status"],
        "counts": m["counts"],
        "verdict": e["scorecard"]["verdict"],
        "exports": list(files),
    }


def comparison(p, old, new):
    before = old["manifest"]["created_at"]
    history = (
        load_run(p, rid)
        for rid in completed(p)
        if read(p.run(rid, "manifest.json"))["created_at"] < before
    )
    return validate("comparison", compare(old, new, list(history)))


def finish(p, rid, review, skip_reason=None):
    m = running(p, rid)
    review = validate("review", clean(review))
    if m.get("review_jobs"):
        require(
            not any(r["status"] == "active" for r in m["review_jobs"]),
            "Resolve active reviewers first",
        )
        require(
            all(r["status"] == "complete" for r in m["review_jobs"]),
            "Complete five reviewers using review-start and review-submit",
        )
        review.setdefault("reviewers", [j["result"] for j in m["review_jobs"] if "result" in j])
    check_review(m, review)
    people = read(p.run(rid, "PERSONAS.json"))
    scenarios = read(p.run(rid, "context.json"))["scenarios"]
    profiles = unique(people, "id")
    agents = []
    if "admission" in m:
        m["admission"]["stop"] = tokens.stop_reason(m)
    if (
        "adaptive" in m
        and not tokens.pending(m)
        and any(a["status"] == "pending" for a in m["assignments"])
    ):
        skip_reason = skip_reason or (
            "หยุดตามแผนปรับขนาดกลุ่ม"
            if m["config"]["evaluation"]["language"] == "th"
            else "Adaptive stop or locked cohort"
        )
    if skip_reason:
        m["limitations"].append(clean(skip_reason))
    for a in m["assignments"]:
        require(a["status"] != "active", "Submit or fail all active jobs first")
        if a["status"] == "pending":
            require(skip_reason, "Pending work. Continue the queue or explain with --skip-reason")
            a["status"] = "skipped"
            a["errors"].append(clean(skip_reason))
        if a["status"] == "skipped":
            record(p, m, a, profiles[a["persona_id"]])
        agents.append(read(p.run(rid, "agents", a["id"] + ".json")))
    waves.refresh(m, people, agents)
    m.update(counts=counts(m), finished_at=now().isoformat(), status=final_status(m))
    data = dict(
        schema_version=1,
        manifest=m,
        personas=people,
        scenarios=scenarios,
        agents=agents,
        review=review,
        comparison=None,
        **derive(m, people, scenarios, agents, review),
    )
    if "admission" in m:
        data["usage"] = tokens.usage(m)
    if m.get("behavioral"):
        from behavior import analyze_behavior

        data["behavior"] = analyze_behavior(m, agents)
    if m["baseline"]:
        data["comparison"] = comparison(p, load_run(p, m["baseline"]), data)
    audit(data)
    for leaf, key in (("FINDINGS", "findings"), ("SCORECARD", "scorecard")):
        atomic(p.run(rid, leaf + ".json"), data[key])
    atomic(p.run(rid, "evaluation.json"), data)
    result = export(p, data)
    atomic(p.run(rid, "manifest.json"), m)
    return result


def compare_runs(p, ids):
    require(len(ids) in (0, 2), "Pass two run IDs or omit both")
    if ids:
        require(ids[0] != ids[1], "Select two different runs")
        old, new = (load_run(p, rid) for rid in ids)
        require(
            all(x["manifest"]["status"] != "failed" for x in (old, new)),
            "Select two non-failed runs",
        )
        result = comparison(p, old, new)
    else:
        for later, earlier in combinations(completed(p), 2):
            old, new = load_run(p, earlier), load_run(p, later)
            result = comparison(p, old, new)
            if result["comparable"]:
                break
        else:
            raise ValueError(
                "No compatible completed pair. Specify two run IDs to inspect differences"
            )
    prefix = ("comparisons", result["baseline"] + "--" + result["current"])
    lang = new["manifest"]["config"]["evaluation"]["language"]
    atomic(p.path(*prefix, "comparison.json"), result)
    overlay = radar_svg(new["scorecard"], lang, result)
    if overlay:
        atomic(p.path(*prefix, "BEFORE-AFTER.svg"), overlay)
    atomic(p.path(*prefix, "COMPARISON.md"), comparison_md(result, lang, bool(overlay)))
    return dict(path=str(p.path(*prefix)), **result)


def review_draft(p, rid, body=None):
    """Operator-only draft from accepted results, including earlier immutable reports."""
    import citations
    from insights import check_aliases
    from signal_rules import Rules, candidates, tasks

    path = p.run(rid, "evaluation.json")
    if path.exists():
        saved = load_run(p, rid)
        m, agents, review = saved["manifest"], saved["agents"], saved["review"]
    else:
        m = running(p, rid)
        agents = []
        roles = {x["id"]: x["type"] for x in read(p.run(rid, "PERSONAS.json"))}
        for job in m["assignments"]:
            if job["status"] == "complete":
                agent = validate("agent", read(p.run(rid, "agents", job["id"] + ".json")))
                check_worker(m, job, roles[job["persona_id"]], agent["result"])
                require(
                    agent["assignment_id"] == job["id"]
                    and agent["persona_id"] == job["persona_id"]
                    and agent["type"] == roles[job["persona_id"]]
                    and agent["status"] == "complete",
                    "Draft worker identity mismatch",
                )
                agents.append(agent)
        review = {}
    if body is not None:
        review = validate("review", clean(parse(body)))
    rules = Rules(m["config"]["evaluation"], review)
    rules.verify_matches(agents)
    # A preview may apply the new rules to an older snapshot without upgrading it.
    preview = {**m, "analysis_revision": 2}
    filtered, quality = citations.assess(preview, agents, review, include_unreviewed=True)
    for _, task in tasks(filtered):
        check_aliases(task, rules)
    result = {
        "run_id": rid,
        "accepted": sum(x["status"] == "complete" for x in agents),
        "candidates": candidates(agents),
        "citations": quality["checks"],
        "counts": quality["counts"],
        "waves": waves.recount(m, agents, rules),
    }
    if m.get("business"):
        from business import analyze

        result["opportunities"] = analyze(preview, filtered, review)["opportunities"]
    return result
