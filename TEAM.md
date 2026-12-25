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

## Collect live GitHub CI

Use a full clone, Python 3.9+, Git 2.38+ and an authenticated GitHub CLI (`gh auth status`). The CLI needs read access to repository contents and Actions metadata on github.com. The [test workflow](.github/workflows/team-ci.yml) runs `make check` on pushes to `codex/**` and `integration/**` and on pull requests targeting `main`. Every push to `main` also runs the suite on the resulting commit, including after a merge. The live planner checks the push runs. PR runs and Pages deployments cannot replace them.

1. Copy [the manifest](demo/team.json) outside the repository. Use the exact GitHub owner/repository, base and at least two named branches in merge order. For example, set the branches to `codex/live-collector` and `codex/live-planner`. Fill in each human owner and agent label. Each branch must exist in the same GitHub repository and in your clone. Use a local name or `refs/remotes/origin/NAME`. Fetch updates through your usual Git workflow. Live mode ignores manually supplied packets.
2. Run a preview from a trusted checkout of the complete tool. The optional `--refs-only` mode just verifies branch tips. For another workflow, pass `--workflow .github/workflows/tests.yml --job 'Exact job name'` consistently on every command.

```sh
python3 live_review.py /path/to/team.json --repo /path/to/clone
```

3. Inspect the changes, exact commits and GitHub run links. Only after all branch checks pass and the preview is clean, use its `plan_id` to create a **local** candidate.

```sh
python3 live_review.py /path/to/team.json --repo /path/to/clone \
  --prepare integration/live-review --expect PLAN_ID
```

4. Review the combined diff and test it. Once authorized, publish that exact integration branch through your normal Git workflow. After CI runs, collect the combined result.

```sh
python3 live_review.py /path/to/team.json --repo /path/to/clone \
  --candidate integration/live-review
```

Each check requires one matching push run for the exact repository, source repository, branch, SHA and workflow path, then one named job from that run and attempt. The workflow and job must both succeed. A definitive failure alongside another definitive result counts as Failed. Missing, pending, skipped, ambiguous or incomplete evidence stays Unknown. Before proceeding on passing results, the planner collects the exact workflow and job again for every source and the candidate, then rereads the branch tips. A changed attempt, even a passing one, or lost evidence stops the review. Retry with a fresh preview. These sequential reads are a snapshot. CI may change again after a check. It stops on changed refs or a partial response and never downloads CI logs. The current limit is 100 runs per head and 100 jobs per attempt.

Exit 0 indicates that the requested step completed. Inspect `next_step` to distinguish a preview, branch preparation and a review recommendation. Exit 1 means the plan is held or has nothing to integrate. Exit 2 means the command could not validate the request or complete preparation. A snapshot can become stale. Recheck before merging and review the workflow definition, required checks, and branch protections separately. The command never pushes, approves or merges to main.

## Use a team repository offline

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

The checker verifies the base, ordered source parents and the tree produced by every merge, including intermediate commits. A result for an individual branch or a platform-generated test merge with a different SHA cannot settle the candidate. Rerun after changes to the base or any source branch. In candidate mode, exit code 0 means the command recommends human review. Exit code 1 means required CI evidence is missing or failed. The JSON still reports the reason. Exit code 2 means the input or Git operation failed. The command stops at the recommendation for human review.

## Limits

The preview uses Git’s built-in merge behavior in a temporary bare repository. Project-specific merge drivers, custom hooks, signing policies, merge queues and branch protections may give different results. Clean text merges can still have semantic conflicts. The tool checks one supplied workflow result per commit and cannot certify that every required CI job ran. Keep real manifests and reports out of the public demo.
