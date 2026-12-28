"""Try project and user installs for multiple clients in disposable directories."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
NAME = "academic-skill"
CLIENTS = {
    "codex": "Codex",
    "claude-code": "Claude Code",
    "gemini-cli": "Gemini CLI",
    "opencode": "OpenCode",
    "cursor": "Cursor",
    "github-copilot": "GitHub Copilot",
    "kimi-code-cli": "Kimi Code CLI",
}


def check_installation(destination, resources):
    actual = {p.parent.name for p in destination.parent.glob("*/SKILL.md")}
    if actual != {NAME}:
        raise ValueError(f"{destination.parent}: expected {NAME}, found {sorted(actual)}")
    for path in resources:
        if not (destination / path).is_file():
            raise ValueError(f"{destination}: missing {path}")


def smoke(cli, source, agents=tuple(CLIENTS)):
    skill = ROOT / "skills" / NAME
    resources = [
        path.relative_to(skill)
        for folder in ("references", "scripts", "assets", "evals")
        for path in (skill / folder).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    ]
    resources.extend(map(Path, ("SKILL.md", "VERSION", "agents/openai.yaml")))
    with TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        home = tmp / "user"
        home.mkdir()
        env = {
            **os.environ, "CI": "1", "HOME": str(home), "USERPROFILE": str(home),
            "CODEX_HOME": str(home / ".codex"), "XDG_CONFIG_HOME": str(home / ".config"),
            "XDG_DATA_HOME": str(home / ".local/share"), "APPDATA": str(home / "AppData/Roaming"),
            "LOCALAPPDATA": str(home / "AppData/Local"),
        }
        for scope in ("project", "user"):
            project = tmp / f"{scope}-install"
            project.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)
            flags = ["-g"] if scope == "user" else []
            result = subprocess.run(
                [*cli, "add", source, "--skill", NAME, *flags, "-a", *agents, "--copy", "-y", "--json"],
                cwd=project, check=True, env=env, stdout=subprocess.PIPE, encoding="utf-8",
            )
            entries = json.loads(result.stdout)
            expected = {CLIENTS[agent] for agent in agents}
            if len(entries) != 1 or entries[0]["name"] != NAME or set(entries[0]["agents"]) != expected:
                raise ValueError(f"{scope}: unexpected client installation: {entries}")
            install_root = home if scope == "user" else project
            installed = Path(entries[0]["path"]).resolve()
            if not installed.is_relative_to(install_root.resolve()):
                raise ValueError(f"{scope}: installer used an unexpected directory: {installed}")
            check_installation(installed, resources)
            if "claude-code" in agents:
                check_installation(install_root / ".claude/skills" / NAME, resources)
            print(f"{scope}: installed one {NAME} for {', '.join(sorted(expected))}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", help="Use an already installed skills executable")
    parser.add_argument("--source", default=str(ROOT), help="Checkout path or remote repository URL")
    parser.add_argument("--agents", nargs="+", choices=CLIENTS, default=list(CLIENTS), help="Clients to test")
    args = parser.parse_args()
    if args.cli:
        executable = shutil.which(args.cli) or args.cli
        runner = [str(Path(executable).resolve())]
    else:
        runner = [shutil.which("npx") or "npx", "--yes", "skills@1.9.0"]
    source_path = Path(args.source)
    source = str(source_path.resolve()) if source_path.exists() else args.source
    smoke(runner, source, args.agents)
