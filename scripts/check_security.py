"""Fail when a plugin source breaks the hook, secret, or hidden-text rules in AGENTS.md.

python scripts/check_security.py

Reads src/, prints one `<file>[:<line>]: <reason>` per finding, and exits 1 on any.
A tool a hook needs goes into ALLOW in a reviewed pull request; there are no inline exceptions.
"""

from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

ALLOW = {"python", "node", "ruff", "terraform", "npx"}
ON_EDIT = re.compile(r"^(python|node) \{root\}/scripts/on_edit\.(py|mjs) [^-]*-- ")
BANNED = re.compile(r"\b(curl|wget|nc|ssh|scp|Invoke-WebRequest|pip install|npm install)\b")

PY_NET = re.compile(
    r"^\s*(?:import|from)\s+(socket|urllib\.request|http\.client|ftplib|smtplib|requests|httpx"
    r"|aiohttp)\b",
    re.M,
)
JS_NET = re.compile(
    r"""(?:from\s+|require\(\s*|import\(\s*)['"](?:node:)?(https?|net)['"]|\bfetch\(""",
)
SECRET_NAME = re.compile(r"TOKEN|SECRET|KEY|PASSWORD|CREDENTIAL", re.I)
ENV_READ = re.compile(
    r"""os\.environ(?:\.get\(|\[)\s*['"](\w+)|os\.getenv\(\s*['"](\w+)"""
    r"""|process\.env(?:\.(\w+)|\[\s*['"](\w+))"""
)
CREDENTIAL = re.compile(
    r"AKIA[0-9A-Z]{16}|gh[pos]_[A-Za-z0-9]{36}|github_pat_\w{22,}|sk-(?:ant|proj)-[\w-]{20,}"
    r"|xox[abprs]-[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
HIDDEN = re.compile("[​-‏‪-‮⁠-⁤﻿\U000e0000-\U000e007f]")
VAR_REF = re.compile(r"\$\{[A-Za-z_]\w*\}")

PY = {".py"}
JS = {".js", ".mjs", ".cjs", ".ts"}
TEXT = {".md", ".yaml", ".yml"}


def files(root: Path, *patterns: str) -> list[Path]:
    found = {p for pat in patterns for p in root.glob(pat) if p.is_file()}
    return sorted(p for p in found if "__pycache__" not in p.parts)


def rel(root: Path, path: Path) -> str:
    return str(path.relative_to(root))


def line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def check_hooks(root: Path) -> list[str]:
    out = []
    for path in files(root, "src/*/hooks.yaml"):
        for entries in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).values():
            for entry in entries or []:
                command = entry["command"]
                tool = shlex.split(ON_EDIT.sub("", command))
                reason = None
                if BANNED.search(command):
                    reason = f"runs {BANNED.search(command).group(1)}"
                elif not tool or tool[0] not in ALLOW:
                    reason = f"{tool[0] if tool else 'nothing'} is not in the allowlist"
                elif tool[0] == "npx" and "--no-install" not in tool[1:2]:
                    reason = "npx needs --no-install"
                if reason:
                    out.append(f"{rel(root, path)}: {command}: {reason}")
    return out


def check_scripts(root: Path) -> list[str]:
    out = []
    dirs = ("src/*/scripts/**/*", "src/_shared/scripts/**/*", "src/*/skills/**/*")
    for path in files(root, *dirs):
        if path.suffix not in PY | JS:
            continue
        text = path.read_text(encoding="utf-8")
        net = PY_NET if path.suffix in PY else JS_NET
        for match in net.finditer(text):
            name = match.group(1) or "fetch("
            out.append(f"{rel(root, path)}:{line_of(text, match.start())}: network: {name}")
        for match in ENV_READ.finditer(text):
            name = next(g for g in match.groups() if g)
            if SECRET_NAME.search(name):
                line = line_of(text, match.start())
                out.append(f"{rel(root, path)}:{line}: reads secret environment variable {name}")
    return out


def check_credentials(root: Path) -> list[str]:
    out = []
    for path in files(root, "src/**/*"):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for match in CREDENTIAL.finditer(text):
            # never echo the value: the output lands in public CI logs
            out.append(f"{rel(root, path)}:{line_of(text, match.start())}: credential pattern")
    return out


def check_mcp(root: Path) -> list[str]:
    out = []
    for path in files(root, "src/*/mcp.yaml"):
        servers = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for server, config in servers.items():
            for field in ("env", "headers"):
                for key, value in ((config or {}).get(field) or {}).items():
                    if not VAR_REF.fullmatch(str(value)):
                        out.append(
                            f"{rel(root, path)}: {server}.{field}.{key}: "
                            "must be one ${NAME} reference"
                        )
    return out


def check_hidden(root: Path) -> list[str]:
    out = []
    for path in files(root, "src/**/*"):
        if path.suffix not in TEXT:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for char in HIDDEN.findall(line):
                out.append(f"{rel(root, path)}:{number}: hidden character U+{ord(char):04X}")
            if "<!--" in line:
                out.append(f"{rel(root, path)}:{number}: html comment")
    return out


def findings(root: Path) -> list[str]:
    checks = (check_hooks, check_scripts, check_credentials, check_mcp, check_hidden)
    return [line for check in checks for line in check(root)]


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    found = findings(root)
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
