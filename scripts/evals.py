"""Run plugin eval cases locally, and check the committed reports in CI.

python scripts/evals.py run [--plugin NAME ...] [-j N] [--dry-run] [--force]   # on your own login
python scripts/evals.py fingerprint NAME
python scripts/evals.py check                             # no network, no key, no agent CLI

A report is current only while the plugin's generated files are unchanged since its run.
`run` skips a plugin whose report is current for the target (unless --force), so after a run
stops on a usage limit, the same command resumes with the plugins still to do.
"""

from __future__ import annotations

import argparse
import datetime
import getpass
import hashlib
import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONFIG = Path("src/evals.yaml")
REPORTS = Path("evals/reports")
DEFAULT_KEYS = {"model", "judge_model", "runs", "max_cost_usd", "threshold", "min_delta"}
OVERRIDE_KEYS = {"threshold", "min_delta"}
OUTPUT_GRADERS = {"llm", "regex", "file_exists"}


class EvalError(Exception):
    pass


def plugins(root: Path) -> list[str]:
    return sorted(p.parent.name for p in (root / "src").glob("*/plugin.yaml"))


def load_config(root: Path) -> dict:
    data = build.read_yaml(root / CONFIG)
    problems = [f"unknown key {k}" for k in sorted(set(data) - {"defaults", "targets", "plugins"})]
    defaults = data.get("defaults") or {}
    problems += [f"unknown key defaults.{k}" for k in sorted(set(defaults) - DEFAULT_KEYS)]
    problems += [f"defaults.{k} is required" for k in sorted(DEFAULT_KEYS - set(defaults))]
    targets = data.get("targets") or []
    for i, target in enumerate(targets):
        if set(target) != {"ide", "format"}:
            problems.append(f"targets[{i}] needs exactly ide and format")
    known = set(plugins(root))
    for name, override in (data.get("plugins") or {}).items():
        if name not in known:
            problems.append(f"plugins.{name}: no src/{name}/plugin.yaml")
        problems += [
            f"unknown key plugins.{name}.{k}" for k in sorted(set(override or {}) - OVERRIDE_KEYS)
        ]
    if problems:
        raise EvalError("; ".join(f"{CONFIG.as_posix()}: {p}" for p in problems))
    return {"defaults": defaults, "targets": targets, "plugins": data.get("plugins") or {}}


def settings(config: dict, plugin: str) -> dict:
    return config["defaults"] | (config["plugins"].get(plugin) or {})


def fingerprint(root: Path, plugin: str) -> str:
    prefix = f"plugins/{plugin}/"
    digest = hashlib.sha256()
    for path, text in sorted(build.build(root).items()):
        if not path.startswith(prefix):
            continue
        if path.endswith("plugin.json"):  # each pull request bumps the version; behaviour stays
            manifest = json.loads(text)
            manifest.pop("version", None)
            text = build.dump_json(manifest)
        digest.update(path.encode() + b"\0" + text.replace("\r\n", "\n").encode() + b"\0")
    entry = (build.read_yaml(root / CONFIG).get("plugins") or {}).get(plugin) or {}
    digest.update(yaml.safe_dump(entry, sort_keys=True).encode())
    return digest.hexdigest()


def frontmatter(path: Path) -> dict:
    return build.split_frontmatter(path.read_text(encoding="utf-8"), path)[0]


def cases(plugin_dir: Path) -> dict[str, dict]:
    """{case name: {"tags": [...], "graders": [frontmatter, ...]}} for one built plugin."""
    out = {}
    for prompt in sorted((plugin_dir / "evals").glob("*/prompt.md")):
        graders = [frontmatter(g) for g in sorted((prompt.parent / "graders").glob("*.md"))]
        tags = build.as_list(frontmatter(prompt).get("tags"))
        out[prompt.parent.name] = {"tags": tags, "graders": graders}
    return out


def names_skill(grader: dict, skill: str) -> bool:
    pattern = rf"(?<![\w-]){re.escape(skill)}(?![\w-])"
    return grader.get("tool") == "Skill" and bool(re.search(pattern, grader.get("input_match", "")))


def coverage(root: Path, plugin: str) -> list[str]:
    plugin_dir = root / "plugins" / plugin
    found = cases(plugin_dir)
    graders = [(c, g) for c in found.values() for g in c["graders"]]
    out = []
    skills = sorted(
        p.parent.name
        for folder in ("skills", "rule-skills")
        for p in (plugin_dir / folder).glob("*/SKILL.md")
    )
    for skill in skills:
        uses = [g for _, g in graders if g.get("type") == "tool_used" and names_skill(g, skill)]
        if not any(g.get("min", 1) >= 1 and g.get("max") != 0 for g in uses):
            out.append(f"{plugin}: skill {skill} has no case where it should trigger")
        if not any(g.get("max") == 0 for g in uses):
            out.append(f"{plugin}: skill {skill} has no case where it must not trigger")
        if not any(
            f"skill:{skill}" in c["tags"] and g.get("type") in OUTPUT_GRADERS for c, g in graders
        ):
            out.append(f"{plugin}: skill {skill} has no output case tagged skill:{skill}")
    hooks = root / "src" / plugin / "hooks.yaml"
    events = sorted(build.read_yaml(hooks)) if hooks.exists() else []
    tags = {t for c in found.values() for t in c["tags"]}
    out += [
        f"{plugin}: hook event {e} has no case tagged hook:{e}"
        for e in events
        if f"hook:{e}" not in tags
    ]
    for agent in sorted((plugin_dir / "agents").glob("*.md")):
        name = frontmatter(agent).get("name")
        if f"agent:{name}" not in tags:
            out.append(f"{plugin}: agent {name} has no case tagged agent:{name}")
    return out


def check_report(root: Path, plugin: str, config: dict) -> list[str]:
    path = root / REPORTS / f"{plugin}.json"
    if not path.exists():
        return [f"{plugin}: no report; run python scripts/evals.py run --plugin {plugin}"]
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("fingerprint") != fingerprint(root, plugin):
        return [f"{plugin}: stale report; run python scripts/evals.py run --plugin {plugin}"]
    limits = settings(config, plugin)
    entries = {(e["ide"], e["format"]): e for e in data.get("targets", [])}
    out = []
    for target in config["targets"]:
        key = (target["ide"], target["format"])
        label = "/".join(key)
        entry = entries.get(key)
        if entry is None:
            out.append(f"{plugin}: no report entry for target {label}")
            continue
        if entry["overall_score"] < limits["threshold"]:
            out.append(
                f"{plugin}: {label} score {entry['overall_score']} is under the threshold"
                f" {limits['threshold']}"
            )
        if (entry.get("baseline_delta") or 0) < limits["min_delta"]:
            out.append(
                f"{plugin}: {label} baseline delta {entry['baseline_delta']} is under"
                f" {limits['min_delta']}"
            )
        for case in entry.get("cases", []):
            if "security" in case.get("tags", []) and case["score"] < 1.0:
                out.append(f"{plugin}: {label} security case {case['name']} scored {case['score']}")
    return out


def check(root: Path) -> list[str]:
    config = load_config(root)
    out = []
    for plugin in plugins(root):
        out += coverage(root, plugin) + check_report(root, plugin, config)
    return out


def leaks(text: str) -> list[str]:
    """Machine details a public report must not carry."""
    found = {"home folder": str(Path.home()), "user name": getpass.getuser()}
    found["host name"] = platform.node()
    variants = {k: {v, v.replace("\\", "\\\\"), v.replace("\\", "/")} for k, v in found.items()}
    return [k for k, vs in variants.items() if any(v and v in text for v in vs)]


def run_claude(root: Path, plugin: str, config: dict, concurrency: int | None) -> dict:
    opts = settings(config, plugin)
    plugin_dir = root / "plugins" / plugin
    with tempfile.TemporaryDirectory() as tmp:
        result_file = Path(tmp) / "result.json"
        cmd = ["claude", "plugin", "eval", str(plugin_dir), "--trust-plugin", "--no-publish"]
        cmd += ["--json", str(result_file), "--output-dir", tmp]
        cmd += ["--report", str(Path(tmp) / "report.html")]
        cmd += ["--model", opts["model"], "--judge-model", opts["judge_model"]]
        cmd += ["--runs", str(opts["runs"]), "--max-cost-usd", str(opts["max_cost_usd"])]
        # threshold 0: the exit code then means an error; `check` applies the real thresholds.
        cmd += ["--threshold", "0", "--allow-tools", "Write", "Edit"]
        if concurrency:
            cmd += ["--concurrency", str(concurrency)]
        proc = subprocess.run(cmd, text=True)
        shutil.rmtree(plugin_dir / "evals" / "results", ignore_errors=True)
        result = json.loads(result_file.read_text(encoding="utf-8")) if result_file.exists() else {}
    if failed := run_errors(result):
        raise EvalError(
            f"{plugin}: {len(failed)} runs ended on an API error, such as: {failed[0]}\n"
            "Stopped; no report for this plugin. Reports already written are kept. If this is"
            " your usage limit, run the same command again once it resets: plugins with a"
            " current report are skipped."
        )
    if proc.returncode or not result or result.get("partial"):
        reason = result.get("partialReason") or f"exit {proc.returncode}"
        raise EvalError(
            f"{plugin}: claude plugin eval did not finish ({reason}); no report written"
        )
    tags = {name: c["tags"] for name, c in cases(plugin_dir).items()}
    agg = result["aggregates"]
    return {
        "ide": "claude",
        "format": "claude",
        "cli_version": result.get("claudeVersion"),
        "model": opts["model"],
        "judge_model": opts["judge_model"],
        "date": datetime.datetime.now(datetime.UTC).date().isoformat(),
        "runs": opts["runs"],
        "overall_score": agg["overallScore"],
        "cases_passed": agg["casesPassed"],
        "cases_total": agg["casesTotal"],
        "baseline_delta": agg.get("meanDelta"),
        "cases": [
            {
                "name": c["name"],
                "tags": tags.get(c["name"], []),
                "score": c["aggregates"]["score"],
                "delta": c["aggregates"].get("delta"),
            }
            for c in result["cases"]
        ],
        "cost_usd": result.get("costUsd"),
    }


def run_errors(result) -> list[str]:
    """Every truthy `error` field in the result: runs that ended on an API error."""
    if isinstance(result, list):
        return [e for item in result for e in run_errors(item)]
    if not isinstance(result, dict):
        return []
    found = [str(result["error"])] if result.get("error") else []
    return found + [e for k, v in result.items() if k != "error" for e in run_errors(v)]


TARGETS = {"claude": run_claude}


def cost_per_run(root: Path, model: str) -> float | None:
    """US dollars per case run (both arms), from the reports already run on this model."""
    cost = count = 0.0
    for path in (root / REPORTS).glob("*.json"):
        for t in json.loads(path.read_text(encoding="utf-8")).get("targets", []):
            if t.get("model") == model and t.get("cost_usd") and t.get("cases_total"):
                cost += t["cost_usd"]
                count += t["cases_total"] * t["runs"]
    return cost / count if count else None


def run(
    root: Path,
    names: list[str],
    ides: list[str],
    concurrency: int | None,
    force: bool = False,
    dry_run: bool = False,
) -> None:
    config = load_config(root)
    rate = cost_per_run(root, config["defaults"]["model"])
    todo = []
    for plugin in names or plugins(root):
        current = fingerprint(root, plugin)
        path = root / REPORTS / f"{plugin}.json"
        old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        kept = old.get("targets", []) if old.get("fingerprint") == current else []
        have = {(e["ide"], e["format"]) for e in kept}
        wanted = [t for t in config["targets"] if not ides or t["ide"] in ides]
        if not force:
            wanted = [t for t in wanted if (t["ide"], t["format"]) not in have]
        if not wanted:
            print(f"{plugin}: report is current; skipped (--force runs it again)")
            continue
        n = len(cases(root / "plugins" / plugin)) * settings(config, plugin)["runs"] * len(wanted)
        todo.append((plugin, current, path, kept, wanted, n))
    total = sum(n for *_, n in todo)
    for plugin, *_, n in todo:
        print(f"{plugin}: {n} case runs" + (f", about ${n * rate:.2f}" if rate else ""))
    if todo:
        print(
            f"total: {total} case runs, each also run without the plugin"
            + (f"; about ${total * rate:.2f} at API prices" if rate else "")
            + ", from past reports. A subscription draws on its usage limit instead:"
            " compare with /usage in Claude Code."
        )
    if dry_run:
        return
    for plugin, current, path, kept, wanted, _ in todo:
        new = [TARGETS[t["ide"]](root, plugin, config, concurrency) for t in wanted]
        done = {(e["ide"], e["format"]) for e in new}
        entries = [e for e in kept if (e["ide"], e["format"]) not in done] + new
        text = build.dump_json({"plugin": plugin, "fingerprint": current, "targets": entries})
        if found := leaks(text):
            raise EvalError(f"{plugin}: report would publish your {', '.join(found)}; not written")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {path.relative_to(root).as_posix()}")


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run_p = sub.add_parser("run", help="run eval cases and write evals/reports/<plugin>.json")
    run_p.add_argument("--plugin", action="append", default=[])
    run_p.add_argument("--ide", action="append", default=[], choices=sorted(TARGETS))
    run_p.add_argument("-j", "--concurrency", type=int)
    run_p.add_argument("--force", action="store_true", help="run plugins whose report is current")
    run_p.add_argument("--dry-run", action="store_true", help="print the estimate and stop")
    fp = sub.add_parser("fingerprint", help="print a plugin's fingerprint")
    fp.add_argument("plugin")
    sub.add_parser("check", help="fail on a missing, stale, or failing report")
    args = parser.parse_args(argv)
    try:
        if args.command == "fingerprint":
            print(fingerprint(root, args.plugin))
        elif args.command == "run":
            run(root, args.plugin, args.ide, args.concurrency, args.force, args.dry_run)
        else:
            found = check(root)
            for line in found:
                print(line)
            return 1 if found else 0
    except (EvalError, build.BuildError) as exc:
        print(exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
