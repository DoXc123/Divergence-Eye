"""Resumable model interview, architect draft and independent planning critique."""
import json
import subprocess
from tempfile import TemporaryDirectory
import time

from . import mission, project_measure
from .build_review import usd
from .llm_api import Reply, Usage
from .mission_plan import validate
from .project_review import IncompleteSavantResponse, model_json, usage_dict
from .watch_capture import redact

MAX_QUESTIONS = 24
REQUEST_TIMEOUT = 300
SOCKET_TIMEOUT = 90
OUTPUT_LIMIT = 20_000
RETRY_OUTPUT_LIMIT = 32_000
RESUME = "Run the same start command to resume from your saved progress."
PHASE_ACTIONS = {
    "interview": "choose the next interview question",
    "draft": "draft the plan",
    "critique": "review the plan",
    "revision": "revise the plan",
}
INTERVIEWER = (
    "Interview the project owner. Ask one specific follow-up at a time based on their answers. "
    "Explore user workflows, scope, architecture, constraints, failure cases and observable acceptance. "
    "Where a decision is missing, offer practical options. Once there is enough detail, return "
    '{"done":true}. Otherwise return {"question":"one question"}. Return JSON only.'
)
ARCHITECT = (
    "Produce a JSON project plan from the owner's interview and any independent critique. "
    "Do not invent owner decisions. Use printable single-line strings. The exact plan shape is "
    '{"version":1,"vision":"...","constraints":["..."],"outcomes":[{"id":"lowercase-id",'
    '"statement":"what the owner must be able to do","success":"one observable example",'
    '"counterexample":"a plausible rejected alternative","non_goals":["..."],"approver":"owner",'
    '"journey":"how to exercise it","visual":"exact/path"}],"milestones":[{"id":"lowercase-id",'
    '"title":"...","owner":"developer","goal":"observable result","requires":[],"files":["exact/path"],'
    '"checks":[],"commands":[{"argv":["tool","arg"],"inputs":["exact/path"]}],"outcomes":["outcome-id"]}]}. '
    "Each outcome is one owner-visible result with a stable ID. Link every milestone to the outcomes it serves. "
    "Keep binding constraints separate from preferences. "
    "Milestones must have project-relative deliverables and a real verification command with declared inputs. "
    "Use requires only for real dependencies: shared files, an output another milestone produces, or verification "
    "that must come first. Independent milestones run in parallel, so do not chain them by default. If two "
    "milestones change the same file, one must require the other. "
    "Commands may refer to future deliverables. Choose test or build invocations that fit the project. "
    "You may include a registry with project and entries. Each entry has id (REQ-1 etc.), seq, "
    "rule, kind (requirement), text, authority (human only for explicit owner answers), "
    "source (interview answer number), scope (exact paths, directory with trailing / or *), and supersedes []. "
    "The owner will inspect and approve the proposal. Omit policy. Return the plan object only."
)
CRITIC = (
    "Review this proposed implementation plan independently against the project owner's answers. "
    "Flag missed requirements, ungrounded assumptions, missing dependencies, needless serial dependencies "
    "that would prevent parallel work, and weak acceptance checks. "
    'Return JSON {"issues":["one concrete issue", "..."]}. Return an empty issues array for a sound draft.'
)


class PlanningTimeout(TimeoutError):
    pass


class PlanningResponseError(RuntimeError):
    pass


class CodexPlanner:
    provider = "Codex"

    def __init__(self, executable, model):
        self.executable = executable
        self.model = model

    def __call__(self, messages, *, limit):
        # Codex manages its model's output limit. Keep the planning session outside the project.
        command = [self.executable, "-a", "never", "exec", "--json", "--color", "never",
                   "--ephemeral", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check",
                   "--sandbox", "read-only", "-c", 'web_search="disabled"', "-c", "mcp_servers={}"]
        for feature in ("shell_tool", "hooks", "plugins", "apps", "multi_agent", "multi_agent_v2",
                        "view_image", "image_generation", "computer_use", "browser_use"):
            command.extend(("--disable", feature))
        if self.model:
            command.extend(("--model", self.model))
        prompt = "\n\n".join(message["content"] for message in messages)
        try:
            with TemporaryDirectory(prefix="eye-codex-plan-") as cwd:
                result = subprocess.run(command + ["-"], cwd=cwd, env=mission.check_env(), input=prompt,
                                        text=True, capture_output=True, timeout=REQUEST_TIMEOUT)
        except subprocess.TimeoutExpired as error:
            raise TimeoutError("Codex planning request timed out") from error
        if result.returncode:
            raise PlanningResponseError(f"Codex planning exited with status {result.returncode}. "
                                        f"Check your Codex login and model access. {RESUME}")
        answer = ""
        usage = None
        try:
            for line in result.stdout.splitlines():
                if not line.strip():
                    continue
                match json.loads(line):
                    case {"type": "item.completed", "item": {"type": "agent_message", "text": str(text)}}:
                        answer = text
                    case {"type": "turn.completed", "usage": dict(counts)}:
                        usage = counts
                    case {"type": "turn.completed"}:
                        usage = {}
        except json.JSONDecodeError as error:
            raise PlanningResponseError(f"Codex returned invalid planning events. {RESUME}") from error
        if usage is None or not answer.strip():
            raise PlanningResponseError(f"Codex did not complete a planning answer. {RESUME}")
        return Reply(text=answer, finish="stop", model=self.model,
                     usage=Usage(in_tok=usage.get("input_tokens", 0), out_tok=usage.get("output_tokens", 0),
                                 cached_tok=usage.get("cached_input_tokens", 0),
                                 reason_tok=usage.get("reasoning_output_tokens", 0)))


def ask(client, role, content, folder, phase, write):
    action = PHASE_ACTIONS[phase]
    provider = getattr(client, "provider", "Savant")
    messages = [{"role": "system", "content": role},
                {"role": "user", "content": mission.canonical(redact(content))}]
    write(f"Waiting for {provider} to {action}…")
    limit = OUTPUT_LIMIT
    for attempt in range(2):
        started = time.monotonic()
        incomplete = None
        try:
            reply = client(messages, limit=limit)
        except TimeoutError as error:
            if attempt:
                raise PlanningTimeout(f"{provider} timed out while trying to {action}. {RESUME}") from error
            write(f"{provider} timed out while trying to {action}. Retrying once…")
            continue
        except IncompleteSavantResponse as error:
            incomplete = error
            reply = error.reply
        if reply.usage.in_tok or reply.usage.out_tok:
            billing = {}
            if provider == "Savant":
                billing = dict(output_limit=limit, estimated_microusd=round(usd(usage_dict(reply.usage)) * 1e6))
            project_measure.record(folder, "planning_model", phase=phase, provider=provider, model=reply.model,
                                   seconds=round(time.monotonic() - started, 3), input_tokens=reply.usage.in_tok,
                                   output_tokens=reply.usage.out_tok, cached_tokens=reply.usage.cached_tok,
                                   outcome="incomplete" if incomplete else "complete",
                                   finish_reason=reply.finish, **billing)
        if incomplete is None:
            return model_json(reply.text)
        if attempt or not incomplete.retryable:
            raise PlanningResponseError(f"{incomplete} while trying to {action}. {RESUME}") from incomplete
        if reply.finish == "length":
            limit = RETRY_OUTPUT_LIMIT
            write(f"{incomplete}. Retrying with a {limit:,}-token limit…")
        else:
            write(f"{incomplete}. Retrying once…")


def saved_interview(path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"answers": [], "question": "What do you want to build, and who will use it?", "complete": False}


def save(path, data):
    mission.atomic(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def _base_key(base):
    return mission.digest(base) if base else None


def interview(folder, interviewer, architect, critic, *, read=input, write=print, base=None, seed=None):
    path = folder / "interview.json"
    state = saved_interview(path)
    key = _base_key(base)
    if state.get("base") and state["base"] != key:
        raise ValueError("The active plan changed since this planning session started. "
                         "Restart the planning session against the current revision.")
    if key and not state.get("base"):
        state["base"] = key
        save(path, state)
    if seed is not None:
        if state.get("seed") is not None and state["seed"] != seed:
            raise ValueError("This planning session is already seeded from another finding. "
                             "Finish or clear it before starting again.")
        if state.get("seed") is None:
            state["seed"] = seed
            save(path, state)
    while not state["complete"]:
        if not state["question"]:
            if len(state["answers"]) >= MAX_QUESTIONS:
                state["complete"] = True
            else:
                reply = ask(interviewer, INTERVIEWER, state["answers"], folder, "interview", write)
                question = reply.get("question")
                if reply.get("done") is True:
                    state["complete"] = True
                elif isinstance(question, str) and question.strip() and question.isprintable():
                    state["question"] = question[:600]
                else:
                    raise ValueError("The interviewer did not produce a usable question. Restart to resume.")
            save(path, state)
            continue
        write(state["question"])
        answer = read("> ").strip()
        if answer == "/quit":
            return None
        if answer == "/draft" and state["answers"]:
            state["complete"] = True
        elif answer:
            state["answers"].append(dict(question=state["question"], answer=answer))
            state["question"] = None
            project_measure.record(folder, "interview_answer", count=len(state["answers"]))
        save(path, state)

    proposal = state.get("draft")
    if proposal is None:
        proposal = draft(architect, state["answers"], folder, base=base, seed=state.get("seed"), write=write)
        state["draft"] = proposal
        save(path, state)
        project_measure.record(folder, "plan_draft", milestones=len(proposal["milestones"]))
    if "issues" not in state:
        issues = ask(critic, CRITIC, dict(answers=state["answers"], plan=proposal, base=base,
                                         replan_seed=state.get("seed")),
                     folder, "critique", write).get("issues")
        if not isinstance(issues, list) or not all(isinstance(item, str) for item in issues):
            raise ValueError("The planning reviewer did not return an issues list. Restart to resume.")
        state["issues"] = issues
        save(path, state)
        project_measure.record(folder, "plan_critique", issues=len(issues))
    if state["issues"] and not state.get("revised"):
        proposal = draft(architect, state["answers"], folder, state["issues"], proposal,
                         base=base, seed=state.get("seed"), write=write)
        state.update(draft=proposal, revised=True)
        save(path, state)
    for issue in state["issues"]:
        write("Planning review: " + "".join(char for char in issue if char.isprintable()))
    return proposal


def revision(proposal, base):
    """Host code assigns the version and keeps approved policy and registry history."""
    if not isinstance(proposal, dict):
        raise ValueError("The architect did not return a plan object")
    proposal = dict(proposal, version=base["version"] + 1)
    proposal.pop("policy", None)
    if "policy" in base:
        proposal["policy"] = base["policy"]
    previous = base.get("registry")
    if previous:
        records = proposal.get("registry")
        if (not isinstance(records, dict) or records.get("project") != previous["project"]
                or records.get("entries", [])[:len(previous["entries"])] != previous["entries"]):
            raise ValueError("Preserve approved registry history. Append decisions to the existing registry")
    return validate(proposal)


def draft(client, answers, folder, critique=(), previous=None, *, base=None, seed=None, write=print):
    prompt = dict(answers=answers, critique=critique, previous=previous)
    if base:
        prompt["base_plan"] = base
    if seed:
        prompt["replan_seed"] = seed
    for _ in range(2):
        try:
            proposal = ask(client, ARCHITECT, prompt, folder, "revision" if previous else "draft", write)
            if base:
                return revision(proposal, base)
            if proposal.get("version") != 1 or "policy" in proposal:
                raise ValueError("Draft version 1 without a remote spend policy")
            return validate(proposal)
        except ValueError as error:
            prompt["validation_error"] = str(error)
    raise ValueError(f"The architect's proposal did not validate: {prompt['validation_error']}")
