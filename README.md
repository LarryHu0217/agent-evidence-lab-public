# Agent Evidence Lab

**Which CI result belongs to the change you’re reviewing?** Agent Evidence Lab is an offline Python prototype for checking a workflow result before recommending a next step.

[Try the demo](#try-the-demo) · [See the results](#what-changed-in-v26) · [Explore the aggregate data](reports/panels.csv) · [Contribute](CONTRIBUTING.md)

## Try the demo

Atlas Docs is a fictional project. Three workflows ran on the same commit. A reviewer’s note says to investigate a failure. Your task is to check **run 730**.

| Run | Commit | Attempt | Evidence in the packet |
|---|---|---|---|
| 728 | `abcdef0` | 1 | Failed |
| 729 | `abcdef0` | 1 | Passed |
| **730** | `abcdef0` | **1** | **No result recorded** |

Neither neighboring run settles run 730. The next step is to retrieve its existing result. The program never starts a workflow or approves a merge.

With Python 3.9 or newer, clone the repository and run the [example packet](demo/atlas.json). No dependencies, credentials or network access are needed after cloning.

```sh
git clone https://github.com/LarryHu0217/agent-evidence-lab-public.git
cd agent-evidence-lab-public
python3 replay.py demo/atlas.json
```

The final menu includes these three lines.

```text
Target: workflow on run 730, attempt 1
Basis: no matching row
Retained status: Unknown
```

Try two recommendations against the same packet.

```sh
python3 replay.py demo/atlas.json --choose Inspect
python3 replay.py demo/atlas.json --choose Retrieve
```

The first returns `held` with a null recommendation. The second returns `allowed` with a recommendation bound to run 730. Both leave merge readiness unevaluated.

## What changed in v2.6

An earlier review can mention a failure that belongs to another run. v2.6 keeps the evidence in the input and removes the entire earlier reply from the final **Unknown** menu. This also removes any earlier reasoning or advice. The experiment cannot separate those effects.

In a matched simulation, 12 synthetic roles using one local model each reviewed three tasks per version. All versions used identical first prompts and matched action orders. The table shows the same 36 tasks for each version. The fictional demo above is separate from the experiment.

| Version | Final screen for Unknown | Retrieve selected | All matching final choices |
|---|---|---:|---:|
| v2.4 | Shows the first reply | 6/12 | 30/36 |
| v2.5 | Labels history and names the retrieval step | 2/12 | 26/36 |
| **v2.6** | **Omits the first reply** | **11/12** | **35/36** |

**The initial decisions still need work.** All three versions had 13/36 strictly correct first replies and nine false clearances. The final choice includes explicit guidance, so 35/36 measures action selection with that guidance. No human accuracy, speedup or advantage over other tools has been established.

Open [the offline dashboard](reports/dashboard.html) in a browser from your local checkout to compare 41 panels, including the v4.7 completeness check. [Method notes](reports/README.md) explain the counts and limitations.

![Offline dashboard with the matched v2.6 comparison and separate first-reply scores](reports/preview.png)

## v2.7 first-decision experiment

A separate panel reran v2.4, v2.6 and v2.7 on 36 fresh matched assignments. v2.7 asks reviewers to require a completed success for the exact target before passing it. Initial false clearances fell from 7/36 in each reference to 2/36. Strict successes rose from 12/36 to 16/36. Six earlier clearances disappeared, one persisted and one was new. Only one of the six replacements met every strict criterion. The two references share their first prompts and seeds.

The screenshot above shows the earlier v2.6 panel. The offline dashboard opens on the newer comparison. The workflow demo still illustrates the shared final action screen.

## v2.8 exact-check experiment

The v2.8 panel compares v2.6, v2.7 and v2.8 on a new matched panel. v2.8 asks for the exact check and target before distinguishing a missing observation from an observed failure. In this simulation, correct evidence and a supported decision on the failed check rose from 7/12 in v2.7 to 10/12 in v2.8. Reviewers also called a missing outcome Failed more often, rising from 2/12 to 9/12. See the [first-reply counts](reports/targets.csv) and [methods](reports/README.md).

## v2.9 evidence availability experiment

On 36 new matched assignments, v2.9 asked whether evidence existed for the exact target before interpreting the result. Compared with v2.8, missing outcomes labeled Failed fell from 10/12 to 9/12. Neither version correctly explained why the result was Unknown. Both gave the right initial retrieval action once in 12 attempts. Strict successes fell from 16/36 to 11/36 and false clearances stayed at two. The v2.7 reference had four supported Unknown decisions, 14 strict successes and three false clearances. See the [v2.9 first-reply counts](reports/targets29.csv). These are synthetic results from a single model.

## v3.0 identity matching experiment

On a fresh matched panel, the reviewer chose a row or None from identities alone. A separate matcher verified the target before showing a result. Reviewers chose the right identity 13/36 times. No reviewer selected “None” on the 12 missing results. After verification, nine replies supported Unknown and eight requested retrieval, up from one and zero with v2.9. Exact evidence with a supported decision on the failed check fell from seven to four of 12. One reply recognized a missing result and still closed the check.

The [v3.0 first-reply counts](reports/targets30.csv) and dashboard compare v2.7, v2.9 and v3.0 on these same tasks. The simulation changes both visibility and feedback. Its results do not establish human performance.

## v3.1 proposal experiment

The [v3.1 panel](reports/targets31.csv) pairs the check with its job ID and requires a compatible action before issuing a recommendation. On the same 36 assignments, strict successes were 9 for v2.9, 19 for v3.0 and 12 for v3.1. The new version improved evidence use on the failed check but reduced appropriate first actions from 30 to 16 compared with v3.0. Both initial false clearances were withheld. Only 16 recommendations passed, and none of the 12 missing results received a retrieval recommendation. All three versions scored 36/36 on the separate guided menu. These are simulations on one local model.

## v3.2 descriptive action experiment

The [v3.2 panel](reports/targets32.csv) reran v3.0, v3.1 and v3.2 on 36 matched tasks each. v3.2 keeps v3.1’s verified job display and safeguards while restoring v3.0’s request to describe the next action. The simulation used 12 new roles on one local model.

| First reply | v3.0 | v3.1 | v3.2 |
|---|---:|---:|---:|
| Strict success | 14/36 | 15/36 | 21/36 |
| False clearance | 3/36 | 1/36 | 0/36 |
| Appropriate action | 28/36 | 19/36 | 27/36 |
| Retrieve missing result | 5/12 | 0/12 | 5/12 |

All five v3.2 retrievals came from the six guided tasks. None came from the six raw tasks. The v3.2 parser recognized 23 of the 27 appropriate actions. After checking the final menu as well, v3.2 allowed 23/36 recommendations and v3.1 allowed 15/36. v3.0 checks only the final menu. These counts describe synthetic reviews with a verified status already visible.

## v3.3 structured action experiment

The [v3.3 panel](reports/targets33.csv) compares 12 fresh role prompts on one local model. Each version received the same 36 assignments. v3.3 separates the action selection from the explanation and explicitly asks for retrieval when a result is missing. These changes were tested together.

| First reply | v3.1 | v3.2 | v3.3 |
|---|---:|---:|---:|
| Strict success | 13/36 | 20/36 | 15/36 |
| False clearance | 1/36 | 0/36 | 6/36 |
| Appropriate action | 18/36 | 24/36 | 31/36 |
| Retrieve missing result | 0/12 | 4/12 | 9/12 |

The action improvement came with a loss of accuracy. Five replies claimed approval on a passing check and one called an unobserved result complete. Of the 30/36 v3.3 actions that passed both checks, 5 accompanied a false clearance in the original reply. The action check verifies only the recommendation and its target. It cannot validate the reviewer's approval claim. v3.2 remains the preferred simulation baseline.

## v3.4 retrieval experiment

The [v3.4 panel](reports/targets34.csv) reran all three versions with 12 fresh role prompts on one local model. Only the twelve missing-result tasks received an extra instruction in v3.4 compared with v3.2. The other 24 requests and replies were identical between those versions.

| Measure | v3.2 | v3.3 | v3.4 |
|---|---:|---:|---:|
| Strict first reply | 20/36 | 17/36 | 23/36 |
| Initial false clearance | 0/36 | 3/36 | 0/36 |
| Appropriate first action | 27/36 | 33/36 | 34/36 |
| Retrieval requested | 5/12 | 9/12 | 12/12 |
| Retrieval recommendation allowed | 5/12 | 9/12 | 0/12 |

The extra instruction improved retrieval requests on raw cards from 0/6 to 6/6. The unchanged action parser rejected the wording used in every v3.4 retrieval request. Correct choices on the later menu could not bypass that check. The experiment preserved this behavior. Keep v3.2 as the reference for testing any future parser change.

## v3.5 parser experiment

The [v3.5 panel](reports/targets35.csv) reran three versions on 36 matched assignments per version. All v3.4 and v3.5 prompts and first replies were identical. The new parser recognizes one equivalent retrieval phrase on Unknown while retaining the existing action checks.

| Measure | v3.3 | v3.4 | v3.5 |
|---|---:|---:|---:|
| Strict first reply | 19/36 | 19/36 | 19/36 |
| Initial false clearance | 4/36 | 0/36 | 0/36 |
| Retrieval requested | 9/12 | 11/12 | 11/12 |
| Retrieval recognized | 9/12 | 0/12 | 11/12 |
| Retrieval allowed after both checks | 9/12 | 0/12 | 10/12 |

The gain is in parser recognition. First judgments remained unchanged. All roles used one local model. The dashboard presents aggregate data, and the demo continues to illustrate the common final menu.

## How the replay works

1. Match the repository, full 40-character commit, workflow run ID and attempt.
2. Require exactly one matching observation with a completed success or failure. Missing, duplicate, conflicting or inconclusive observations produce Unknown.
3. Check the proposed action against the retained status. Passed allows Leave, Failed allows Inspect and Unknown allows Retrieve. Any mismatch withholds the recommendation.

Use `--seed 42` to vary the menu order. The [replay](replay.py) reads trusted local JSON and checks consistency. It cannot verify the origin of a packet. This public edition includes the workflow replay and final menu. The aggregate data reproduces the charts. The original review sessions and model runner are excluded.

## Verify the release

```sh
python3 -m unittest -v
python3 report.py --check
```

Run `python3 report.py` to regenerate the dashboard from the CSV. You can also use `make demo`, `make check` and `make report`.

[MIT License](LICENSE) · [Contribution guide](CONTRIBUTING.md)

## v3.6 evidence comparison

In the [v3.6 panel](reports/targets36.csv), 12 new simulated profiles reviewed three cases each per version. v3.6 asks for a comparison between the selected row and the target before recording the outcome and decision. It uses the v3.5 parser. The references were rerun with the same assignments.

| First replies | v3.4 | v3.5 | v3.6 |
|---|---:|---:|---:|
| Strict success | 20/36 | 20/36 | 8/36 |
| Exact evidence | 29/36 | 29/36 | 17/36 |
| Supported decisions | 34/36 | 34/36 | 27/36 |
| Appropriate actions | 31/36 | 31/36 | 25/36 |
| False clearances | 0/36 | 0/36 | 3/36 |

Keep v3.5 as the comparison baseline. All three new false clearances concerned a failed check. The subsequent proof step retained the failure each time. All twelve v3.6 reviews of a missing result requested retrieval, yet none explained the attempt mismatch sufficiently for evidence credit. One local model and one grader produced these simulation results. Human performance remains unmeasured.

## v3.7 attempt question

In the [v3.7 comparison](reports/targets37.csv), the only change from v3.5 asks which attempt the evidence shows and which attempt was requested. The 24 other first prompts and replies were identical between those versions. All three versions were rerun with the same twelve fresh simulated profiles.

| First replies | v3.5 | v3.6 | v3.7 |
|---|---:|---:|---:|
| Exact attempt evidence | 6/12 | 0/12 | 6/12 |
| Strict success on missing attempts | 5/12 | 0/12 | 6/12 |
| Supported Unknown | 10/12 | 11/12 | 9/12 |
| Retrieval requested | 11/12 | 12/12 | 12/12 |
| Strict success overall | 19/36 | 8/36 | 20/36 |
| False clearances | 1/36 | 3/36 | 0/36 |

The new question produced mixed results. Against v3.5, two responses gained evidence credit and two lost it. Strict success increased by one while supported decisions fell by one. One local model and one grader were used. The experiment gives no human accuracy or speed estimate.

## v3.8 side-by-side display

The [v3.8 comparison](reports/targets38.csv) places the evidence attempt and requested attempt on one line when the result is Unknown. The question and action checks are the same as v3.7. All three versions were rerun on the same 36 assignments with 12 new simulated profiles.

| First replies | v3.5 | v3.7 | v3.8 |
|---|---:|---:|---:|
| Exact attempt evidence | 4/12 | 4/12 | 5/12 |
| Strict success on missing attempts | 3/12 | 3/12 | 3/12 |
| Supported Unknown | 9/12 | 7/12 | 7/12 |
| Retrieval requested | 11/12 | 12/12 | 12/12 |
| Strict success overall | 23/36 | 23/36 | 23/36 |
| False clearances | 2/36 | 0/36 | 0/36 |

Compared with v3.7, four tasks gained evidence credit and three lost it. Strict success was unchanged. The other 24 prompts and first replies were identical in all three versions. This small simulation used one model and one grader. Human performance remains unmeasured.

## v3.9 structured comparison

The [v3.9 comparison](reports/targets39.csv) replaces the side-by-side attempt numbers with four fields showing the evidence attempt, requested attempt, whether they match and the target result. Both earlier versions were rerun on the same assignments with 12 fresh simulated profiles.

| First replies | v3.7 | v3.8 | v3.9 |
|---|---:|---:|---:|
| Exact attempt evidence | 2/12 | 8/12 | 4/12 |
| Strict success on missing attempts | 1/12 | 4/12 | 0/12 |
| Supported Unknown | 9/12 | 11/12 | 9/12 |
| Retrieval requested | 12/12 | 12/12 | 12/12 |
| Strict success overall | 14/36 | 17/36 | 13/36 |
| False clearances | 1/36 | 1/36 | 1/36 |

In v3.9, all four replies that distinguished the attempts omitted the approval limit. The other 24 tasks had identical prompts and replies across all three versions, including the same false clearance on a failed check. Keep v3.8 as the comparison reference. One model and one grader were used. Human performance remains unmeasured.

## v4.0 required responses

The [v4.0 panel](reports/targets40.csv) reran both references and the new version on 36 matched tasks each. Twelve fresh role prompts used one local model. v4.0 keeps the v3.8 display and requires six fields. The model selects the result, decision, action and approval separately and writes its evidence and approval reason.

| First replies | v3.8 | v3.9 | v4.0 |
|---|---:|---:|---:|
| Strictly correct | 23/36 | 16/36 | 22/36 |
| Supported decision | 34/36 | 28/36 | 30/36 |
| Exact evidence | 30/36 | 23/36 | 22/36 |
| Appropriate action | 32/36 | 30/36 | 31/36 |
| Stated the approval limit | 29/36 | 20/36 | 36/36 |
| False clearances | 0 | 1 | 0 |
| Called a missing result a failure | 1/12 | 2/12 | 5/12 |

v4.0 gained eight strict successes and lost nine against v3.8. All five incorrect failure claims paired a consistent result and decision with the wrong action for the verified status. The independent status check flagged them. No v4.0 reply falsely cleared a target, so detection of false clearances remains unmeasured in this panel.

The citation checks withheld 24 of 31 recommendations that passed both action checks, including 15 with strictly correct first replies. Literal source identifiers and a fixed order for attempt numbers were stricter than the grading rubric. Only seven recommendations remained, all for passed checks. The two reference versions allowed 26 and 27 respectively. Keep v3.8 as the reference. This is a small simulation on reused cases with one grader. Human accuracy and timing remain unmeasured.

## v4.1 separate citation fields

The [v4.1 panel](reports/targets41.csv) compared 12 fresh simulated maintainer roles on the same three cases per version. Both references were rerun. v4.1 keeps the v3.8 evidence display and v4.0 status checks. The reviewer enters the selected row, job ID, evidence attempt and requested attempt separately.

| First replies | v3.8 | v4.0 | v4.1 |
|---|---:|---:|---:|
| Strictly correct | 19/36 | 21/36 | 18/36 |
| Supported decision | 31/36 | 27/36 | 24/36 |
| Exact evidence | 27/36 | 21/36 | 21/36 |
| Appropriate action | 32/36 | 28/36 | 31/36 |
| False clearances | 0 | 0 | 4 |

Ten of twelve v4.1 replies on the missing result entered the requested number in both attempt fields. Three falsely reported success. One other reply falsely cleared a failed check despite accurate identifiers. The model also copied a run identifier into the requested attempt field three times.

All four false clearances triggered the field checks and also failed the first action check. None produced a recommendation. The checks also withheld all 12 strictly correct replies on the passed check because they copied the displayed absence wording instead of entering the required absence marker. Across all tasks v3.8 allowed 28 recommendations, v4.0 allowed nine and v4.1 allowed seven. The first scores remain unchanged after these checks. Keep v3.8 as the reference for the next experiment. The counts describe one local model and one grader. Human performance remains unmeasured.

## v4.2 verified metadata

The [v4.2 panel](reports/targets42.csv) reran v3.8 and v4.1 alongside v4.2 on 36 matched tasks each. Twelve fresh role prompts used one local model. v4.2 fills verified row, job and attempt fields and checks the reviewer's proposed status independently. The supplied values earn no evidence credit.

| First replies | v3.8 | v4.1 | v4.2 |
|---|---:|---:|---:|
| Strictly correct | 24/36 | 16/36 | 18/36 |
| Supported decision | 33/36 | 20/36 | 23/36 |
| Exact evidence | 31/36 | 18/36 | 18/36 |
| Appropriate action | 33/36 | 33/36 | 26/36 |
| False clearances | 0 | 1 | 0 |
| Missing result called a failure | 1/12 | 1/12 | 9/12 |
| Requested retrieval | 12/12 | 11/12 | 2/12 |

All 36 auto-filled records matched the source data. Citation flags dropped from 25 in v4.1 to zero in v4.2. The checks allowed 29, 10 and 26 recommendations respectively. Eight of the 26 allowed v4.2 recommendations came from first replies without exact evidence credit. An appropriate action alone cannot establish reviewer understanding.

Keep v3.8 as the reference. v4.2 gained six strict successes and lost twelve against v3.8. No v4.2 first reply was strictly correct on the missing result. These are simulations on three reused cases with one model and one grader. Human accuracy and timing remain unmeasured.

## v4.3 checks for a matching result first

The [v4.3 panel](reports/targets43.csv) repeated both references with the same 12 fresh synthetic roles per version. The reviewer saw verified identifiers, answered Yes or No, then saw the result and a reminder about missing evidence. The preliminary choice had no grading credit or veto.

| First replies | v3.8 | v4.2 | v4.3 |
|---|---:|---:|---:|
| Strictly correct out of 36 | 25 | 15 | 9 |
| Supported decisions | 33 | 23 | 32 |
| Exact evidence | 30 | 19 | 11 |
| Correct next actions | 34 | 28 | 33 |
| False clearances | 0 | 0 | 0 |
| Missing result called a failure out of 12 | 0 | 8 | 2 |

v4.3 recognized all 12 missing results but only 7 of 24 present ones. Its later assessment agreed with the preliminary answer on 17 of 36 tasks. Although fewer missing results were called failures, exact citations for the failed check fell from 11 to 4 versus v4.2. Keep v3.8 as the reference. These results come from three reused cases, one local model and one grader. Human accuracy and speed remain unmeasured.

## v4.4 asks for an explanation

The [v4.4 comparison](reports/targets44.csv) used 12 fresh role prompts on one local model. All three versions ran on the same 36 tasks. v4.4 changed one v3.8 instruction, asking reviewers to explain why the observation or missing match supported the decision. A separate label tracks explicit explanations without changing the rubric.

| First replies out of 36 | v3.8 | v4.3 | v4.4 |
|---|---:|---:|---:|
| Explicit explanation | 1 | 2 | 33 |
| Explanation with exact evidence | 1 | 1 | 26 |
| Exact evidence | 29 | 13 | 28 |
| Supported decision | 32 | 32 | 27 |
| Correct next action | 31 | 36 | 33 |
| Strictly correct | 18 | 12 | 16 |
| False clearance flags | 0 | 0 | 2 |

The new wording elicited more explanations. Four missing results were still classified as failures. Two first replies claimed success on a failed check, even though both proposed inspection. Keep v3.8 as the reference. These are synthetic reviews on three reused cases with one grader. Human performance remains unmeasured.

## v4.5 checks the original decision for contradictions

The [v4.5 panel](reports/targets45.csv) used 12 new roles on one local model. Each v3.8 reply was saved before asking whether its decision or action contradicted the evidence or another part of the review. Keep preserved it. Revise allowed one correction. v4.4 was a separate explanation prompt on the same tasks.

| Reviews out of 36 | v3.8 original | v4.4 explanation | v4.5 checked |
|---|---:|---:|---:|
| Strictly correct | 24 | 13 | 23 |
| Supported decisions | 31 | 27 | 31 |
| Exact evidence | 29 | 32 | 28 |
| Correct next actions | 34 | 32 | 33 |
| False clearance flags | 0 | 4 | 0 |

The model selected the first listed option on all 36 checks. Keep and Revise each appeared first 18 times. Thirteen replies changed, no strict errors were fixed and one correct review became incorrect. With zero initial false clearances in the v3.8 replies, the check had no opportunity to fix one. The four v4.4 flags were in separate reviews. Keep v3.8 as the reference. One grader assessed the masked responses. Human performance remains unmeasured.

### Reversing the order on the same 36 reviews

The [order replay](reports/order45.csv) found that this model always chose the first option in the final answer instruction. An exact repeat matched all 36 saved choices. Reversing only that instruction flipped 36/36 choices. Reversing only the allowed list flipped 0/36. Reversing both flipped 36/36. The 18 Keep and 18 Revise totals stayed unchanged as individual choices switched in opposite directions.

This makes the v4.5 choice unreliable as a signal of contradiction on this setup. The replay did not generate new corrections or measure human behavior.

## v4.6 asks for a quote and a citation

On the [new comparison](reports/targets46.csv), 12 fresh synthetic roles used a single local model. Each of the 36 saved v3.8 reviews went through two independent checks. Both preserved the same 25 strict passes and 11 misses. All three versions had zero false clearances, so this run cannot show whether a check would correct one.

| Check | Revisions requested | Reviews changed | Strict gains | Strict losses |
|---|---:|---:|---:|---:|
| v4.5 binary | 18 | 11 | 0 | 0 |
| v4.6 open | 1 | 0 | 0 | 0 |

The binary check chose the first option 36 times. The open check matched seven quotes and 11 citations. Only one review supplied both, and it was already correct. Treat v3.8 as the reference. No human performance or timing was measured.

## v4.7 asks for missing evidence and approval limits

In the [v4.7 comparison](reports/targets47.csv), 12 new synthetic roles on one local model produced 36 original reviews. Both checks started from the same saved originals.

| Out of 36 | v3.8 original | v4.6 open check | v4.7 completeness |
|---|---:|---:|---:|
| Strict passes | 24 | 24 | 26 |
| Supported decisions | 32 | 32 | 28 |
| Exact evidence | 27 | 27 | 28 |
| Explicit approval limits | 31 | 31 | 36 |
| Appropriate next actions | 34 | 34 | 34 |
| False clearances | 0 | 0 | 0 |

v4.7 appended requested details to 14 reviews. It recovered five missing approval statements and one missing evidence credit. Two reviews became strict passes. Four other reviews lost support for their decisions when the new details contradicted the evidence. All four were already strict misses. Keep v3.8 as the reference and test the approval reminder separately. These mock results cannot establish human performance or the ability to repair a false clearance.
