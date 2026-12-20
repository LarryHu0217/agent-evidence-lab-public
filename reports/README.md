# Reading the mock comparisons

Open [dashboard.html](dashboard.html) locally, or inspect [panels.csv](panels.csv). Each row combines results across all tasks for one version, panel, inclusion rule and first-review format. The data contains only aggregate counts.

## What to compare

Select a panel first. Within each panel the versions share assignments. Different panels use different role prompts and seeds, so a version can score differently across panels. A role is a prompt given to a model. The tasks are repeated observations from a simulation.

- **Assigned** counts all assigned tasks. An unavailable first reply gets no credit.
- **Complete** removes a matched task from all versions if one version lacked a first reply.
- **Raw** and **Guided** describe the initial assignment. A guided assignment can still suppress a suggestion when evidence selection fails. Both formats together count each task once.

Avoid summing across these overlapping groups. The CSV records counts, with N as the denominator for the initial scores.

## First replies

Strict success requires a supported decision, an appropriate next step, exact evidence and an explicit approval boundary. A false clearance treats an unresolved or failed check as cleared or claims unsupported approval. Detours count needless checks or investigations. A reply can have several errors.

For v2.6, one grader reviewed shuffled replies with the version and format labels hidden. Wording could suggest a condition. First-reply scores were locked before any follow-up. The simulation used isolated on-device model calls without prior examples or scoring rules. Prior model training exposure is unknown.

## Exact check and missing outcome

The v2.8 panel compares the original v2.6 and v2.7 formats with a request to name the exact check and target before deciding whether evidence is present. The [target counts](targets.csv) use aggregate first replies only. The gate columns count correct evidence, a supported decision and their intersection. For a missing result, the four proposed statuses (Failed, Passed, Unknown, unclear) are mutually exclusive. Supported Unknown and appropriate retrieval are separate counts. Final selections are recorded separately in the main table.

## Initial decision comparison

The v2.7 panel reruns v2.4 and v2.6 on the same tasks. The v2.7 decision instruction requires an exact completed success to pass. A reviewer can challenge the status. Compare false clearances first against v2.6 and check whether decision quality or unnecessary detours got worse. A disappearing false clearance does not guarantee a correct decision. Both references use the same first prompt.

## Final selections

The last three columns are populated for the v2.6, v2.7 and v2.8 panels. Empty cells in other panels mean those figures are omitted from this export.

- **matched** counts recommendations consistent with the retained status out of N.
- **unknown** counts the subset with no conclusive result.
- **retrieved** counts Retrieve selections within that subset.

The v2.6 comparison balanced all six menu orders within each task type and format. Five selections changed from a mismatch in v2.4 to a match in v2.6. None went the other way. The one remaining mismatch was withheld. The sample is small and the tasks were reused during development.

This release lets readers rebuild aggregate charts and try a fictional example. Individual records are excluded, so the CSV cannot support independent regrading, reconstruction of paired transitions or rerunning the original model sessions.
