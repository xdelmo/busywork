#!/usr/bin/env python3
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile

OUTCOMES = ("known", "teaches", "hurts", "missed")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 600
JUDGE_MODEL = "sonnet"


def outcome(without_ok, with_ok):
    if without_ok and with_ok:
        return "known"
    if with_ok:
        return "teaches"
    if without_ok:
        return "hurts"
    return "missed"


def drop_leaky(items):
    return [i for i in items if i["answer"].strip().lower() not in i["question"].lower()]


def parse_json_block(text):
    fence = re.search(r"```(?:json)?\s*\n(.*?)```", text, re.S)
    candidates = [fence.group(1)] if fence else []
    decoder = json.JSONDecoder()
    for start in [m.start() for m in re.finditer(r"[\[{]", text)]:
        candidates.append(text[start:])
    for c in candidates:
        try:
            return decoder.raw_decode(c.strip())[0]
        except ValueError:
            continue
    return None


def _strict(judgments, item_id, arm):
    vote = judgments.get(item_id)
    vote = vote.get(arm) if isinstance(vote, dict) else None
    return isinstance(vote, dict) and bool(vote.get("strict"))


def summary(items, judgments):
    counts = dict.fromkeys(OUTCOMES, 0)
    for i in items:
        counts[outcome(_strict(judgments, i["id"], "without"), _strict(judgments, i["id"], "with"))] += 1
    return counts


def build_items_prompt(skill_text):
    numbered = "\n".join(f"{n:4} {line}" for n, line in enumerate(skill_text.splitlines(), 1))
    return (
        "Here is a skill for a coding agent, with line numbers.\n\n"
        f"{numbered}\n\n"
        "Split it into 25-30 checkable claims, one per rule or fact in the skill. "
        "For each, write a question about a concrete situation an agent without the skill could meet: "
        "do not name the skill or say 'the skill' or similar, and do not put the answer in the question. "
        "Then write the short expected answer according to the skill. "
        'kind is "concept" for a general principle, "detail" for an exact value, name or command. '
        "Reply only with a JSON array of objects "
        '{"id": "q1", "lines": "12-14", "question": "...", "answer": "...", "kind": "concept"}.'
    )


def build_arm_prompt(items):
    qs = "\n".join(f'{i["id"]}: {i["question"]}' for i in items)
    return (
        "Answer each question in one or two sentences, with exact values and commands where they matter. "
        "If you do not know a specific rule, answer with what you would do: do not say a document is missing. "
        "Do not use tools. Reply only with a JSON object {id: answer}.\n\n" + qs
    )


def build_judge_prompt(items, without, with_):
    blocks = []
    for i in items:
        a = (without or {}).get(i["id"]) or "(no answer)"
        b = (with_ or {}).get(i["id"]) or "(no answer)"
        blocks.append(
            f'## {i["id"]}\nQuestion: {i["question"]}\nExpected answer: {i["answer"]}\n'
            f"Answer without: {a}\nAnswer with: {b}"
        )
    return (
        "You are a judge. For each question compare the two answers (without and with) to the expected answer. "
        "loose is true if the answer points the same way as the expected one; strict is true only if it contains "
        "the exact point of the expected answer (value, name, command or rule) without contradicting it. "
        "Do not use tools. Reply only with a JSON object "
        '{id: {"without": {"loose": bool, "strict": bool}, "with": {"loose": bool, "strict": bool}}}.\n\n'
        + "\n\n".join(blocks)
    )


def _load(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def run_claude(prompt, system_file=None, model=None):
    cmd = [shutil.which("claude") or "claude", "-p", "--setting-sources", "", "--disable-slash-commands",
           "--tools", "", "--output-format", "json"]
    if system_file:
        cmd += ["--append-system-prompt-file", system_file]
    if model:
        cmd += ["--model", model]
    cwd = tempfile.mkdtemp(prefix="novelty-")
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                           cwd=cwd, timeout=TIMEOUT)
        data = json.loads(r.stdout)
        if data.get("is_error"):
            raise RuntimeError(data.get("result"))
        return parse_json_block(data.get("result") or "")
    finally:
        shutil.rmtree(cwd, ignore_errors=True)


def skill_md(skill):
    return os.path.join(ROOT, "skills", skill, "SKILL.md")


def items_path(skill):
    return os.path.join(ROOT, "evals", "novelty", skill + ".json")


def cmd_items(skill, out):
    if os.path.exists(items_path(skill)):
        return
    with open(skill_md(skill), encoding="utf-8") as f:
        raw = run_claude(build_items_prompt(f.read()))
    keys = ("id", "lines", "question", "answer", "kind")
    items = [i for i in (raw or []) if isinstance(i, dict) and all(isinstance(i.get(k), str) for k in keys)]
    if not items:
        raise RuntimeError(f"{skill}: no valid claims")
    _save(items_path(skill), drop_leaky(items))


def cmd_arms(skill, out):
    items = _load(items_path(skill))
    for arm, system in (("without", None), ("with", skill_md(skill))):
        path = os.path.join(out, arm + ".json")
        if os.path.exists(path):
            continue
        answers = run_claude(build_arm_prompt(items), system_file=system)
        if not isinstance(answers, dict):
            raise RuntimeError(f"{skill}: no JSON from the {arm} arm, nothing saved")
        _save(path, answers)


def cmd_judge(skill, out):
    path = os.path.join(out, "judge.json")
    if os.path.exists(path):
        return
    items = _load(items_path(skill))
    prompt = build_judge_prompt(items, _load(os.path.join(out, "without.json")), _load(os.path.join(out, "with.json")))
    votes = run_claude(prompt, model=JUDGE_MODEL)
    if not isinstance(votes, dict):
        raise RuntimeError(f"{skill}: no JSON from the judge, nothing saved")
    _save(path, {"judge": "claude " + JUDGE_MODEL, "votes": votes})


def cmd_report(skill, out):
    items = _load(items_path(skill))
    j = _load(os.path.join(out, "judge.json"))
    if not j:
        raise RuntimeError(f"{skill}: judge.json is missing, run judge first")
    counts = summary(items, j["votes"])
    size = os.path.getsize(skill_md(skill))
    print(f"| {skill} | {size} | " + " | ".join(str(counts[o]) for o in OUTCOMES) + f" | {j['judge']} |")
    for o in OUTCOMES:
        ids = [f'{i["id"]} (l. {i["lines"]})' for i in items
               if outcome(_strict(j["votes"], i["id"], "without"), _strict(j["votes"], i["id"], "with")) == o]
        print(f"- {o}: {', '.join(ids) or '-'}")
    prev = _load(os.path.join(out, "judge.prev.json"))
    if prev:
        lost = [i["id"] for i in items
                if outcome(_strict(prev["votes"], i["id"], "without"), _strict(prev["votes"], i["id"], "with")) == "teaches"
                and not _strict(j["votes"], i["id"], "with")]
        print(f"- lost after the edit: {', '.join(lost) or 'none'}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="skill_novelty.py")
    ap.add_argument("command", choices=("items", "arms", "judge", "report", "all"))
    ap.add_argument("skill")
    ap.add_argument("--out")
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args(argv)
    out = a.out or os.path.join(ROOT, ".skill-novelty", a.skill)
    if a.fresh:
        if os.path.exists(os.path.join(out, "judge.json")):
            os.replace(os.path.join(out, "judge.json"), os.path.join(out, "judge.prev.json"))
        if os.path.exists(os.path.join(out, "with.json")):
            os.remove(os.path.join(out, "with.json"))
    steps = {"items": [cmd_items], "arms": [cmd_arms], "judge": [cmd_judge], "report": [cmd_report],
             "all": [cmd_items, cmd_arms, cmd_judge, cmd_report]}[a.command]
    for step in steps:
        step(a.skill, out)


if __name__ == "__main__":
    main()
