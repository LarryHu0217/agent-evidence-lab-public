# Integrating work from different coding agents

Each person works on a separate branch. The tool reads the commits and rehearses the proposed merge order in Git. Owners and agents are labels supplied by the team. No agent credentials, session transcripts or vendor integrations are needed.

## Try it locally

Open [the browser walkthrough](docs/index.html#team) from a local checkout, or run these examples with Python 3.9+ and Git 2.38+.

```sh
python3 team_demo.py conflict
python3 team_demo.py stale
python3 team_demo.py pending
python3 team_demo.py checked
```

The example builds a temporary Git repository. The branches are real Git commits with fictional content, contributors and CI records.

| Stage | What the team sees | Next step |
|---|---|---|
| Conflict | Two changes edit the same title in guide.md. The third branch has yet to be checked. | Coordinate the edits, commit the fix and rerun the preview. |
| Stale | The edits now combine, but the old passing check belongs to another commit. | Get CI evidence for Jordan’s new head. |
| Pending | The individual branches passed. The integration commit has no matching result. | Check the exact combined commit. |
| Checked | The example has matching results for all branches and the candidate. | Request human review and check the repository’s merge requirements. |

## Use a team repository

Start from a trusted full clone with current local refs. Each contributor should commit their changes on their own branch or fork. The integrator needs all chosen commits in one clone. The planner never fetches or pushes. Fetch the intended branches through your usual workflow before previewing. Uncommitted files are excluded.

1. Copy [team.json](demo/team.json) into a private working folder. Set the repository slug, base and ordered changes. Use local branch names or full remote-tracking refs such as `refs/remotes/origin/main` and `refs/remotes/mei/topic`. Use separate branches for separate changes.
2. Optionally put a `packet` object on each change using the [Atlas format](demo/atlas.json). Use the actual project, full branch head, run and attempt. A missing or stale packet leaves that check Unknown. Supply trusted results only. The checker cannot authenticate the input or determine whether you selected the right workflow.
3. Preview the merge in manifest order. Run these commands from the lab checkout, replacing the sample paths with yours.

```sh
python3 merge_plan.py /path/to/team.json --repo /path/to/clone
```

The preview uses disposable Git objects. Exit code 0 means the Git calculation finished without conflicts, 1 means a conflict, and 2 means the input or Git operation failed. Stop at the first conflict and inspect its file list. Later changes remain unchecked. Resolve the issue on a contributor branch, then preview again. A branch already included through a previous merge is identified separately.

4. If you want a local review branch, use the exact `plan_id` from the clean preview.

```sh
python3 merge_plan.py /path/to/team.json --repo /path/to/clone \
  --prepare integration/guide --expect PLAN_ID
```

This explicit step creates new unsigned merge commits using your local Git identity and a **new** branch under `integration/`. Existing branches, the current checkout and the index stay in place. The final Git transaction checks the base and input heads before creating the branch. If anything moves, preview again. No remote branch or pull request is created.

5. Review the diff and run your normal tests on the candidate. If your team uses a pull request, use the integration branch as its source and the intended base as its target. Supply a workflow packet bound to the candidate commit itself.

```sh
python3 merge_plan.py /path/to/team.json --repo /path/to/clone \
  --candidate integration/guide --combined-ci /path/to/combined.json
```

The checker verifies the candidate’s tree, ordered source parents and base. A result for an individual branch or a platform-generated test merge with a different SHA cannot settle the candidate. Rerun after changes to the base or any source branch. The final recommendation can request human review. It never approves a PR or updates main.

## Limits

The preview uses Git’s built-in merge behavior in a temporary bare repository. Project-specific merge drivers, custom hooks, signing policies, merge queues and branch protections may give different results. Clean text merges can still have semantic conflicts. The tool checks one supplied workflow result per commit and cannot certify that every required CI job ran. Keep real manifests and reports out of the public demo.
