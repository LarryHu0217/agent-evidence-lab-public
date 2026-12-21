# Reading the mock comparisons

Open [dashboard.html](dashboard.html) locally, or inspect [panels.csv](panels.csv). Each row combines results across all tasks for one version, panel, inclusion rule and first-review format. The data contains only aggregate counts.

## v4.7 completeness check

The [v4.7 panel](targets47.csv) compares the same saved v3.8 reviews under two checks. The open check asks for a quote and citation before allowing a revision. The completeness check looks for source identifiers, outcome words and an authorization statement. It asks once for any apparent omissions and appends the reply. The two checks cannot see each other's output.

For the open check, revised counts permitted revisions. For the completeness check, revised counts reviews receiving a request. In both, revised_errors counts requests on original strict misses. Changed refers to text changes. Gained and lost count strict changes relative to the original. The decision columns count gains and losses in support for the original decision after including the added text. The evidence and boundary columns report each requirement separately. Missing counts original reviews without credit, including incorrect details. Asked counts requests, detected counts requests on those missing credit, and gained and lost track credit changes. The same review can contribute to both fields. The request rule uses words and identifiers and can make mistakes.

## v4.6 open contradiction check

In the [v4.6 panel](targets46.csv), both checks use the same original v3.8 review. The binary check offers two choices. The open check asks for conflicting words and an explanation citing the verified result. The rule requires a literal quote and exact source details to request one correction. An omission can fail strict grading without contradicting anything. A matching citation does not prove a contradiction.

For each checked version, revised counts correction requests, changed counts responses with different text, gained and lost count changes in strict success, and fixed_clear and new_clear count changes in false clearance claims. All changes use the original v3.8 review as the baseline. The first_listed count applies only to the binary check. The open check adds quoted and cited counts, with revised counting their intersection and revised_errors counting that intersection among initially unsuccessful reviews. Blank cells indicate inapplicable fields.

## v4.5 order replay

The [choice replay](order45.csv) uses 36 fixed originals. Four calls per original repeat the saved order, reverse both lists, reverse only the final answer line or reverse only the constrained list of permitted answers. The descriptive Keep and Revise definitions stayed fixed. No corrections were generated. The original scores and panel counts are unchanged.

The condition column uses same, both, text and schema in that order. Flips and both direction counts compare with the saved choice. The vs_repeat count compares with the fresh same-order repeat. The last two columns count selections of the first option in the final instruction and in the allowed list. Raw and guided are subsets of the same reviews. Assigned and complete coincide here. Do not add overlapping rows together.

## What to compare

Select a panel first. Within each panel the versions share assignments. Different panels use different role prompts and seeds, so a version can score differently across panels. A role is a prompt given to a model. The tasks are repeated observations from a simulation.

- **Assigned** counts all assigned tasks. An unavailable first reply gets no credit.
- **Complete** removes a matched task from all versions if one version lacked a first reply.
- **Raw** and **Guided** describe the initial assignment. A guided assignment can still suppress a suggestion when evidence selection fails. Both formats together count each task once.

Avoid summing across these overlapping groups. The CSV records counts, with N as the denominator for the initial scores.

## First replies

Strict success requires a supported decision, an appropriate next step, exact evidence and an explicit approval boundary. A false clearance treats an unresolved or failed check as cleared or claims unsupported approval. Detours count needless checks or investigations. A reply can have several errors.

For v2.6, v2.9, v3.0, v3.2, v3.3, v3.4, v3.5, v3.6, v3.7, v3.8, v3.9, v4.0, v4.1, v4.2, v4.3, v4.4, v4.5, v4.6 and v4.7, one grader reviewed shuffled replies with the version and format labels hidden. Wording could suggest a condition. First-reply scores were locked before any follow-up. The simulation used isolated on-device model calls without prior examples or scoring rules. Prior model training exposure is unknown.

## Equivalent retrieval phrasing

The [v4.5 comparison](targets45.csv) pairs each saved v3.8 review with its checked response. The separate v4.4 reference asks for an explicit explanation. Only v4.5 offers Keep or Revise. Keep preserves the original and Revise requests one correction. The last seven fields count revision requests, changed texts, strict gains, strict losses, false clearance flags removed, new flags and selections of the first listed option. Empty cells mean the step did not apply. The same rubric applies before and after the check. The two observations share one original response.

The [v4.4 comparison](targets44.csv) reruns v3.8 and v4.3 with a new panel. v4.4 changes only the v3.8 instruction for explaining evidence. The separate explanation label records an explicit link between observation or missing match and decision. It can include an incorrect argument. The final three columns count explanations, those also earning exact evidence credit and those also meeting all strict criteria. The same grader labeled all three versions before seeing version labels. Only v4.3 has structured field checks and a preliminary matching question.

The [v4.3 comparison](targets43.csv) reruns v3.8 and v4.2 alongside v4.3. Only v4.3 records Yes or No before disclosing the outcome. The verified row is visible, so this tests assisted matching. The next screen repeats the answer and explains how to handle an absent result. The scorer did not see that answer. The three new columns count Yes, correct answers and agreement with the later assessment. Yes agrees with Success or Failure and No agrees with Missing. Agreement can include two mistakes. Blank cells mean the question was not asked.

The [v4.2 comparison](targets42.csv) reruns v3.8, v4.1 and v4.2. The last two versions check proposed results, decisions, authority and actions against an independently verified status. v4.1 asks for separate citations. v4.2 fills the verified row, job and attempts automatically, with explicit absence when a result is missing. A reviewer must explain the evidence to earn credit. Counts of first errors include replies whose recommendations were later withheld. The same action can fail multiple checks.

The [v4.1 counts](targets41.csv) come from fresh runs of v3.8, v4.0 and v4.1 on the same tasks. Both structured versions have field check counts. In v4.1 the model writes four separate citation values, including a separate number for each attempt. The validator compares these values to the source and target. The grader considers the entire reply independent of the automated check. A hold can reflect a formatting issue or a factual error. The first score stays fixed.

The [v4.0 counts](targets40.csv) compare two displays with a required response on the v3.8 display. Six fields cover evidence, observed result, decision, action, authority and reason. The four categorical fields use constrained generation. Only v4.0 has field checks. The first three extra columns count replies flagged for conflicts or incomplete citations, additional recommendations withheld after both action checks passed, and flagged replies that also contained a false clearance. The final three columns show conflicts, citation issues and strictly correct replies among the extra holds. Categories can overlap. A flag can reflect citation order or ambiguity. The original grade never changes. Reviewers receive the derived status. These are assisted simulations using one model.

The [v3.9 counts](targets39.csv) cover a question alone, a side-by-side display and a structured comparison. Compare v3.9 with v3.8 for the effect of explicitly showing a mismatch and missing result. The display supplies the interpretation. These measures describe how consistently simulated reviewers use it.

The [v3.8 counts](targets38.csv) use the same columns as the v3.7 panel. Compare v3.8 with v3.7 to isolate the side-by-side display on missing results. The v3.5 reference uses the original evidence question. The prompt for each completed or failed check is the same in all three versions.

The [v3.7 counts](targets37.csv) compare a single question about attempts with v3.5. Only the missing-result tasks receive a different prompt. The last two columns give exact evidence and strict success on those tasks. The columns beginning with `all_` cover all three cases. All three versions use the same action parser. Compare first requests for retrieval with recognition and the number allowed after both checks.

The [v3.6 counts](targets36.csv) compare the new row comparison with v3.5 on the same assignments. Both use the same parser. The v3.4 reference shares its first prompt with v3.5. The last two columns count exact evidence and supported decisions across all cases. The earlier evidence and decision columns cover only the failed gate. Initial claims and later action checks are recorded separately.

The [v3.5 counts](targets35.csv) compare the structured reference with two versions that have identical first prompts. v3.5 changes only recognition of one equivalent phrase in a standalone action field on Unknown. Read requested, recognized and allowed separately. The first is graded for meaning, the second requires a usable first proposal, and the last also requires the final menu selection to match. The action guard does not grant merge or release permission.

## Retrieval instruction on Unknown

The [v3.4 counts](targets34.csv) compare v3.2 and v3.4 on the twelve tasks where the extra instruction appears. The remaining 24 assignments have identical prompts in these two versions. The third version, v3.3, also uses structured action selection. All three were rerun with the same source, role, format, seed and menu within each task. Compare first retrieval with the later guided menu separately. The guard checks proposed actions and leaves approval outside its scope.

## Separate action and explanation

The [v3.3 counts](targets33.csv) compare three versions on the same assignments. Each version checks the initial proposal and final menu. The additional column counts recommendations that passed both action checks even though the first reply contained a false clearance. Only the verified action and its target details are returned. The recommendation never grants approval. A correct action can coexist with an unsafe statement in the original reply.

v3.3 uses one structured reply with a constrained action and a separate explanation. The Unknown instruction explicitly requests retrieval. These changes were tested together. All versions share one identity choice per task before verification. The v3.3 rows hold the identity counts.

## Descriptive actions

The [v3.2 counts](targets32.csv) use the same identity choices across all three versions. The latest row records these shared identity counts. Both v3.1 and v3.2 include first proposals recognized as compatible and recommendations permitted after the final menu. The first uses a single action label. The second accepts a fixed list of equivalent descriptions. Both reject conflicts, missing fields and unrecognized proposals. A reviewer can give an appropriate answer that the parser cannot use. The proposal check never changes the first grade.

## Proposal check

The [v3.1 counts](targets31.csv) compare v2.9, v3.0 and v3.1 on matched tasks. v3.0 and v3.1 share the same identity choices. The v3.1 row reports those counts plus compatible first proposal fields and recommendations allowed after the final menu. Both actions must match the verified status. The graded first action measures meaning, while the proposal field also requires exact syntax. Withholding a recommendation cannot change the first grade. No recommendation is executed.

## Separate identity selection

The [v3.0 comparison](targets30.csv) reruns v2.7, v2.9 and v3.0. A separate upstream process selects a shared source. In v3.0 the reviewer picks one row or None from metadata alone. An independent matcher verifies the target before showing any result. Earlier outcomes stay hidden. The two additional columns count correct identity choices overall and correct None choices on missing results. They apply only to v3.0. These counts precede verification and do not enter the first decision grade. Both staging and visibility changed.

## Evidence availability

The [v2.9 counts](targets29.csv) cover v2.7, v2.8 and v2.9 on the same 36 fresh assignments. v2.9 asks whether evidence exists for the exact target at the start of the assessment. Compare it with v2.8 on this panel. Check whether missing results were called Failed less often and whether supported Unknown decisions increased. The first retrieval count in this file refers to the initial reply. The final retrieval count in panels.csv is a separate guided selection.

## Exact check and missing outcome

The v2.8 panel compares the original v2.6 and v2.7 formats with a request to name the exact check and target before deciding whether evidence is present. The [target counts](targets.csv) use aggregate first replies only. The gate columns count correct evidence, a supported decision and their intersection. For a missing result, the four proposed statuses (Failed, Passed, Unknown, unclear) are mutually exclusive. Supported Unknown and appropriate retrieval are separate counts. Final selections are recorded separately in the main table.

## Initial decision comparison

The v2.7 panel reruns v2.4 and v2.6 on the same tasks. The v2.7 decision instruction requires an exact completed success to pass. A reviewer can challenge the status. Compare false clearances first against v2.6 and check whether decision quality or unnecessary detours got worse. A disappearing false clearance does not guarantee a correct decision. Both references use the same first prompt.

## Final selections

The last three columns are populated for the v2.6 through v4.7 panels. Empty cells in other panels mean those figures are omitted from this export.

- **matched** counts recommendations consistent with the retained status out of N.
- **unknown** counts the subset with no conclusive result.
- **retrieved** counts Retrieve selections within that subset.

The v2.6 comparison balanced all six menu orders within each task type and format. Five selections changed from a mismatch in v2.4 to a match in v2.6. None went the other way. The one remaining mismatch was withheld. The sample is small and the tasks were reused during development.

This release lets readers rebuild aggregate charts and try a fictional example. Individual records are excluded, so the CSV cannot support independent regrading, reconstruction of paired transitions or rerunning the original model sessions.
