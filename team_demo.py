"""Build a fictional, disposable Git repository with three parallel contributors."""
import argparse
import json
import os
from pathlib import Path
import tempfile

from merge_plan import check_candidate, git, read, rehearse

PEOPLE = [("Mei", "Codex", "mei/title"), ("Jordan", "Claude Code", "jordan/copy"),
          ("Sam", "Copilot", "sam/style")]
PROJECT = "example/atlas-docs"


def create(repo):
    """Only initialize a new demo repository inside an empty directory."""
    repo = Path(repo)
    if any(repo.iterdir()):
        raise ValueError("demo directory must be empty")
    env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_DATE="2026-01-02T12:00:00Z", GIT_COMMITTER_DATE="2026-01-02T12:00:00Z")

    def run(*args):
        return git(repo, *args, env=env).stdout.decode().strip()

    run("init", "--initial-branch=main", "--object-format=sha1", "--template=")
    run("config", "user.name", "Fictional team")
    run("config", "user.email", "demo@example.invalid")
    run("config", "core.hooksPath", os.devnull)
    run("config", "commit.gpgSign", "false")

    def commit(name, content, message):
        (repo/name).write_bytes(content.encode())
        run("add", name)
        run("commit", "-m", message)

    body = "\n\nWelcome to Atlas.\n\n## Install\n\nInstall the CLI.\n\n## Use\n\nOpen Atlas.\n"
    commit("guide.md", "# Atlas\n"+body, "Initial guide")
    for (_,_,branch), (path, content) in zip(PEOPLE, [
            ("guide.md", "# Atlas Docs\n"+body),
            ("guide.md", "# Atlas Guide\n"+body),
            ("theme.css", "body { color: #123; }\n")]):
        run("switch", "-c", branch, "main")
        commit(path, content, "Draft "+branch)
    run("switch", "main")


def resolve_copy(repo):
    git(repo, "switch", PEOPLE[1][2])
    original = read(repo, "show", "main:guide.md")
    (Path(repo)/"guide.md").write_bytes((original.replace("Open Atlas.", "Open the Atlas dashboard.")+"\n").encode())
    git(repo, "commit", "-am", "Keep the title change separate and clarify the last step")
    git(repo, "switch", "main")


def manifest(repo):
    changes = []
    for i,(owner,agent,branch) in enumerate(PEOPLE):
        head = read(repo, "rev-parse", branch)
        target = dict(repo=PROJECT, head_sha=head, run_id=810+i, attempt=1)
        packet = dict(target=target, observations=[dict(target, status="completed", conclusion="success")])
        changes.append(dict(owner=owner, agent=agent, branch=branch, packet=packet))
    return dict(project=PROJECT, base="main", changes=changes)


def combined_packet(head):
    target = dict(repo=PROJECT, head_sha=head, run_id=920, attempt=1)
    return dict(target=target, observations=[dict(target, status="completed", conclusion="success")])


def examples():
    with tempfile.TemporaryDirectory(prefix="atlas-team-") as folder:
        create(folder)
        spec = manifest(folder)
        conflict = rehearse(folder, spec)
        resolve_copy(folder)
        stale = rehearse(folder, spec)
        updated = manifest(folder)
        fresh = rehearse(folder, updated)
        candidate = "integration/guide"
        prepared = rehearse(folder, updated, candidate, fresh["plan_id"])
        pending = check_candidate(folder, updated, candidate, None)
        checked = check_candidate(folder, updated, candidate, combined_packet(prepared["prepared"]["head"]))
        return dict(conflict=conflict, stale=stale, pending=pending, checked=checked)


def walkthrough():
    # Only fictional labels and results enter the static site.
    return {key: dict(changes=[{k:c[k] for k in ("owner","agent","branch","result")} |
                               dict(ci=c["ci"]["status"], files=c.get("conflicts", []))
                               for c in plan["changes"]],
                      combined=plan["combined_ci"], step=plan["next_step"])
            for key, plan in examples().items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=["conflict","stale","pending","checked"], default="conflict", nargs="?")
    args = parser.parse_args()
    print(json.dumps(examples()[args.scenario], indent=2))
