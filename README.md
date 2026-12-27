# Agent Evidence Lab

**One commit, three CI runs, and a failure on the wrong run.** Can you tell which result belongs to the review? Try the fictional Atlas Docs case, then see how the order of two words changed a model’s choices.

Checking a real pull request? [Start with oss-triage](https://larryhu0217.github.io/LarryHu0217/oss-triage/). If you still can’t tell which CI run or attempt applies, [practice matching the evidence in Lab](https://larryhu0217.github.io/agent-evidence-lab-public/#review), then return to your PR. The exercise uses fictional data.

[**Try the browser demo**](https://larryhu0217.github.io/agent-evidence-lab-public/) · [Explore option-order bias](https://larryhu0217.github.io/agent-evidence-lab-public/#order) · [Read the experiments](EXPERIMENTS.md)

The demo runs in your browser with no sign-in, model calls or live CI access. It never submits a review or approves a merge.

## Different developers, different agents, one main branch

One developer uses Codex, another Claude Code, and a third Copilot. Can their branches merge cleanly even when all three CI checks pass? [Try the team walkthrough](docs/index.html#team) locally or run `python3 team_demo.py conflict` with Git 2.38+. The [team guide](TEAM.md) explains how to preview changes, prepare a separate integration branch and check its combined commit before human review.

For a GitHub project, [collect live CI](TEAM.md#collect-live-github-ci) with `python3 live_review.py /path/to/team.json --repo /path/to/clone`. The command checks each branch against GitHub, finds its exact push workflow and job, and requires a separate result for the combined commit before recommending human review. It uses read-only GitHub requests.

## Same totals, 36 different choices

We asked one local model to **Keep** or **Revise** each of 36 saved synthetic reviews. We replayed each review with its seed and option definitions fixed. The written instruction and the list of answers allowed by the software could each be reversed independently.

| What we reversed | Keep | Revise | Choices that changed |
|---|---:|---:|---:|
| Neither, an exact repeat | 18 | 18 | 0/36 |
| **Written order only** | **18** | **18** | **36/36** |
| Allowed list only | 18 | 18 | 0/36 |
| Both | 18 | 18 | 36/36 |

The model always picked the first option in the final written instruction. The totals hid the effect because 18 choices changed in each direction. **Compare each answer with its original when testing order sensitivity.**

This finding applies to one model and prompt. The experiment measured choices, with no human reviewers or timing claims. [Inspect the counts](reports/order45.csv) or [read the method](reports/README.md#v45-order-replay).

## Run the demo locally

Open [docs/index.html](docs/index.html) from a local checkout, or use Python 3.9+ with no third-party dependencies.

```sh
git clone https://github.com/LarryHu0217/agent-evidence-lab-public.git
cd agent-evidence-lab-public
python3 replay.py demo/atlas.json --choose Inspect
python3 replay.py demo/atlas.json --choose Retrieve
```

The [example packet](demo/atlas.json) has no result for run 730. Inspect is held. Retrieve is allowed. Both leave the status **Unknown**. The replay matches repository, commit, run and attempt. It checks consistency within a trusted local file and cannot verify its origin.

## Reproduce the reports

With Git 2.38+ installed, run `make report` to rebuild the browser demo and [offline dashboard](reports/dashboard.html), then `make check` to test both. The [aggregate data](reports/panels.csv) covers 41 synthetic panels. Original sessions and the model runner are excluded.

[Give feedback or contribute a test](CONTRIBUTING.md) · [MIT License](LICENSE)
