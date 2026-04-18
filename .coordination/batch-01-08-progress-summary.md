# Batch 01–21 Progress Summary

## Purpose

This document consolidates the implementation-loop history from Batch 01 through Batch 21 and records the additional work that still remains after the latest accepted main-functionality batch.

The source of truth for detailed per-batch status remains the existing coordination artifacts under `.coordination/`. This file is a readable cross-batch summary.

## Loop model used so far

Across Batch 01–08, the working loop was:

1. write batch and lane plans,
2. critique plans before delegation,
3. launch parallel implementation lanes,
4. locally re-verify changed files with direct readback, diagnostics, targeted tests, and manual QA,
5. run adversarial review,
6. convert follow-up or rejected items into the next batch.

## Batch-by-batch summary

### Batch 01

**Focus**
- runtime guardrails
- surface parity
- regression gate
- learned-state pipeline

**What was done**
- established the first multi-lane execution structure for the implementation loop
- pushed the repo toward stricter runtime/surface/test discipline
- introduced the first learned-state and regression-oriented lanes that later batches refined

**Outcome**
- core lanes were accepted with follow-up themes carried into later batches
- docs-related work was deferred rather than mixed into the implementation lanes

**Key references**
- `.coordination/batch-01-review-staging.md`
- `.coordination/batch-01-decision-log.md`
- referenced lane plans: `01-agent-runtime-guardrails.md`, `02-agent-learned-state-pipeline.md`, `03-agent-surface-parity.md`, `04-agent-regression-gate.md`

### Batch 02

**Focus**
- CLI / explain contract closure
- runtime-run invariants
- replay determinism
- learned reviewed lifecycle

**What was done**
- tightened no-implicit-create and runtime-run behavior around the shipped surfaces
- continued turning earlier contract and replay ideas into executable constraints
- separated accepted execution guardrails from still-open replay/learning issues

**Outcome**
- runtime-run invariants were accepted
- CLI / explain work remained partially open
- replay determinism and learned reviewed lifecycle were pushed forward as unresolved work

**Key references**
- `.coordination/batch-02-review-staging.md`
- `.coordination/batch-02-decision-log.md`
- referenced lane plans: `08-agent-cli-explain-contract-closure.md`, `09-agent-runtime-run-invariants.md`, `10-agent-replay-determinism.md`, `11-agent-learned-reviewed-lifecycle.md`

### Batch 03

**Focus**
- explain error contract
- replay semantics
- candidate review contract

**What was done**
- closed the explain error contract gap
- refined replay and candidate-review behavior into narrower contract-facing questions
- created the next batch of follow-up work around deterministic replay semantics and candidate-review stability

**Outcome**
- explain error contract was accepted
- replay semantics and candidate review contract remained open and moved into Batch 04

**Key references**
- `.coordination/batch-03-review-staging.md`
- `.coordination/batch-03-decision-log.md`
- referenced lane plans: `13-agent-explain-error-contract.md`, `14-agent-replay-semantics.md`, `15-agent-candidate-review-contract.md`

### Batch 04

**Focus**
- replay determinism closure
- candidate review lifecycle closure

**What was done**
- tightened the replay determinism work from the previous batch
- narrowed candidate review lifecycle handling toward a more stable, reviewable contract
- converted broad semantic issues into smaller follow-up defects rather than reopening the whole design

**Outcome**
- both lanes still needed follow-up
- their unresolved parts fed directly into Batch 05

**Key references**
- `.coordination/batch-04-review-staging.md`
- `.coordination/batch-04-decision-log.md`
- referenced lane plans: `17-agent-replay-determinism-closure.md`, `18-agent-candidate-review-lifecycle-closure.md`

### Batch 05

**Focus**
- replay freeze discipline
- candidate review surface reconciliation

**What was done**
- moved replay work from broad determinism toward frozen-field discipline
- reconciled candidate-review API/core/storage behavior more tightly against the intended surface
- exposed the remaining edge-case mismatch points clearly enough for another narrower batch

**Outcome**
- both lanes still needed follow-up
- the remaining replay and candidate surface gaps fed into Batch 06

**Key references**
- `.coordination/batch-05-review-staging.md`
- `.coordination/batch-05-decision-log.md`
- referenced lane plans: `20-agent-replay-freeze-discipline.md`, `21-agent-candidate-surface-reconciliation.md`

### Batch 06

**Focus**
- replay error/freeze closure
- candidate error/surface closure

**What was done**
- fixed replay malformed-fixture handling and tightened replay freeze validation behavior
- adjusted candidate-review error shaping and filtered-list semantics
- ran local verification, then used Oracle to separate what was correct from what was still contract-drifting

**Outcome**
- replay lane: needs follow-up
- candidate lane: rejected
- Batch 07 was constrained to only the Oracle-identified gaps

**Key references**
- `.coordination/batch-06-review-staging.md`
- `.coordination/batch-06-decision-log.md`
- referenced lane plans: `23-agent-replay-error-freeze.md`, `24-agent-candidate-error-surface.md`

### Batch 07

**Focus**
- sidecar candidate contract alignment
- replay freeze enforcement / resume regression

**What was done**
- aligned `candidates.review` back to the documented stable error surface
- removed the main success-path replay input-echo loophole and added resume-path regression coverage
- locally re-verified both lanes, then used Oracle to identify the two remaining tiny edge gaps

**Outcome**
- both lanes needed follow-up
- the remaining gaps were narrow enough to become a final cleanup batch:
  - boolean `revision` handling at the sidecar edge
  - replay expected-error frozen validation on `resume_not_available`

**Key references**
- `.coordination/batch-07-review-staging.md`
- `.coordination/batch-07-decision-log.md`
- referenced lane plans: `26-agent-sidecar-candidate-contract.md`, `27-agent-replay-freeze-regression.md`

### Batch 08

**Focus**
- sidecar candidate review shape closure
- replay resume-not-available freeze closure

**What was done**
- rejected boolean/non-integer `revision` shapes at the sidecar edge while preserving the stable `candidate_revision_conflict` surface
- removed the remaining expected-error replay fallback to `fixture["input_refs"]`
- added regression coverage for both cleanup paths
- reran local verification and passed the final Oracle adversarial check for this cleanup scope

**Outcome**
- both lanes accepted
- no immediate follow-up batch remained for the Batch 07/08 cleanup chain

**Key references**
- `.coordination/batch-08-review-staging.md`
- `.coordination/batch-08-decision-log.md`
- referenced lane plans: `28-agent-sidecar-candidate-review-shape-closure.md`, `29-agent-replay-resume-not-available-freeze-closure.md`

### Batch 09

**Focus**
- Session A / thin execution loop kickoff
- Pi runtime execution realism
- submit / resume visibility for real Pi outcomes
- contract guards preserving CLI-led scope

**What was done**
- wrote a master post-Batch-08 roadmap plus Batch 09 and lane plan files before implementation began
- turned the Pi execution path from synthetic success-only completion into a task-coupled durable artifact workflow under `.sapling/pi-executions/`
- propagated Pi execution outcomes through CLI `submit` and typed `resume` visibility using `latest_pi_execution`
- preserved the current contract boundary by keeping sidecar `task.submit` unsupported and Grove/OMO routed-but-unstarted
- ran the documented review loop through local verification, Oracle round 1, a narrow supplement, local re-verification, and Oracle round 2

**Outcome**
- all Batch 09 lanes accepted
- Workstream A is advanced, but not finished: Batch 09 establishes a real thin Pi execution/reporting loop without yet claiming real workspace-edit execution

**Key references**
- `.coordination/batch-09-review-staging.md`
- `.coordination/batch-09-decision-log.md`
- referenced lane plans: `32-agent-pi-execution-core.md`, `33-agent-submit-lifecycle-visibility.md`, `34-agent-contract-guards-and-regression.md`
- supplement plans: `35-batch-09-round-1-supplement.md`, `36-batch-09-pi-runtime-follow-up.md`, `37-batch-09-lifecycle-typed-outcome-follow-up.md`

### Batch 10

**Focus**
- Session A / real single-file Pi execution
- resume-visible file activity from real execution
- Session A boundary preservation during deeper execution realism

**What was done**
- turned the accepted Batch 09 descriptive Pi execution path into one real single-file workspace edit lane for low-risk append tasks
- made `append "..." to relative/path.txt` perform an actual in-workspace file change through the existing CLI-led Pi path
- surfaced the changed file through `resume.last_active_files` while preserving stable `latest_pi_execution` and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file work routed to pending Grove/OMO runs
- closed two Oracle follow-up loops: first for symlink/workspace-boundary safety and typed changed-file persistence, then for the migration/contract tail documenting and testing durable `changed_files`

**Outcome**
- all Batch 10 lanes accepted
- Workstream A is advanced again: Sapling now supports one real single-file Pi workspace edit path with durable typed changed-file persistence, while still keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-10-review-staging.md`
- `.coordination/batch-10-decision-log.md`
- referenced lane plans: `39-agent-pi-single-file-execution-core.md`, `40-agent-submit-resume-file-visibility.md`, `41-agent-session-a-boundary-guards.md`
- supplement plans: `42-batch-10-round-1-supplement.md`, `43-agent-pi-runtime-boundary-hardening.md`, `44-agent-typed-changed-file-persistence.md`, `45-batch-10-final-storage-contract-tail.md`

### Batch 11

**Focus**
- Session A / exact-replace Pi execution
- replace-run visibility coherence
- boundary preservation while deepening single-file edit semantics

**What was done**
- extended the accepted Batch 10 single-file Pi edit baseline with one additional explicit Pi task family: exact string replacement in one existing UTF-8 workspace file
- made `replace "old" with "new" in relative/path.txt` perform a real in-workspace file edit when exactly one match exists
- preserved `changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file replace requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop for a parser hole where a valid filename containing literal ` and ` had been rejected incorrectly

**Outcome**
- all Batch 11 lanes accepted
- Workstream A is advanced again: Sapling now supports two accepted real single-file Pi edit lanes, append and exact replace, while still keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-11-review-staging.md`
- `.coordination/batch-11-decision-log.md`
- referenced lane plans: `47-agent-exact-replace-runtime-core.md`, `48-agent-replace-visibility-coherence.md`, `49-agent-replace-boundary-guards.md`
- supplement plan: `50-batch-11-round-1-supplement.md`

### Batch 12

**Focus**
- Session A / safe single-file write-create Pi execution
- create-run visibility coherence
- boundary preservation while extending single-file Pi semantics beyond existing-file edits

**What was done**
- extended the accepted Batch 11 append/replace Pi baseline with one additional explicit Pi task family: single-file new-file creation through `write "..." to relative/path.txt`
- made Pi create one new UTF-8 file in an existing workspace directory while rejecting overwrite, missing-parent, and workspace-escape cases with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file create requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop around quoted conjunction filenames vs unquoted explicit multi-file create intent

**Outcome**
- all Batch 12 lanes accepted
- Workstream A is advanced again: Sapling now supports three accepted real single-file Pi execution families — append, exact replace, and safe write-create — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-12-review-staging.md`
- `.coordination/batch-12-decision-log.md`
- referenced lane plans: `52-agent-write-create-runtime-core.md`, `53-agent-create-visibility-coherence.md`, `54-agent-create-boundary-guards.md`

### Batch 13

**Focus**
- Session A / safe single-file overwrite Pi execution
- overwrite-run visibility coherence
- boundary preservation while extending single-file Pi semantics to full-file replacement

**What was done**
- extended the accepted Batch 12 append/replace/write-create Pi baseline with one additional explicit Pi task family: `overwrite relative/path.txt with "..."`
- made Pi rewrite one existing in-workspace UTF-8 file while rejecting missing-target and non-file targets with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file overwrite requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop around quoted conjunction overwrite paths vs unquoted explicit multi-file overwrite intent

**Outcome**
- all Batch 13 lanes accepted
- Workstream A is advanced again: Sapling now supports four accepted real single-file Pi execution families — append, exact replace, safe write-create, and safe overwrite — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-13-review-staging.md`
- `.coordination/batch-13-decision-log.md`
- referenced lane plans: `56-agent-overwrite-runtime-core.md`, `57-agent-overwrite-visibility-coherence.md`, `58-agent-overwrite-boundary-guards.md`

### Batch 14

**Focus**
- Session A / safe single-file delete Pi execution
- delete-run visibility coherence
- boundary preservation while extending single-file Pi semantics to destructive file removal

**What was done**
- extended the accepted Batch 13 append/replace/write-create/overwrite Pi baseline with one additional explicit Pi task family: `delete relative/path.txt`
- made Pi remove one existing in-workspace file while rejecting missing-target and directory-target cases with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file delete requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop around quoted conjunction delete paths vs unquoted explicit multi-file delete intent

**Outcome**
- all Batch 14 lanes accepted
- Workstream A is advanced again: Sapling now supports five accepted real single-file Pi execution families — append, exact replace, safe write-create, safe overwrite, and safe delete — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-14-review-staging.md`
- `.coordination/batch-14-decision-log.md`
- referenced lane plans: `60-agent-delete-runtime-core.md`, `61-agent-delete-visibility-coherence.md`, `62-agent-delete-boundary-guards.md`

### Batch 15

**Focus**
- Session A / safe single-file rename Pi execution
- rename-run visibility coherence
- boundary preservation while extending single-file Pi semantics to path identity change

**What was done**
- extended the accepted Batch 14 append/replace/write-create/overwrite/delete Pi baseline with one additional explicit Pi task family: `rename relative/old.txt to relative/new.txt`
- made Pi rename one existing in-workspace file within the same parent directory while rejecting missing-source, existing-destination, and cross-directory cases with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file rename requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop around quote-aware rename parsing for conjunctions and literal ` to ` inside quoted filenames

**Outcome**
- all Batch 15 lanes accepted
- Workstream A is advanced again: Sapling now supports six accepted real single-file Pi execution families — append, exact replace, safe write-create, safe overwrite, safe delete, and safe rename — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-15-review-staging.md`
- `.coordination/batch-15-decision-log.md`
- referenced lane plans: `64-agent-rename-runtime-core.md`, `65-agent-rename-visibility-coherence.md`, `66-agent-rename-boundary-guards.md`

### Batch 16

**Focus**
- Session A / safe single-file move Pi execution
- move-run visibility coherence
- boundary preservation while extending single-file Pi semantics to cross-directory relocation

**What was done**
- extended the accepted Batch 15 append/replace/write-create/overwrite/delete/rename Pi baseline with one additional explicit Pi task family: `move relative/source.txt to relative/destination.txt`
- made Pi relocate one existing in-workspace file into an existing destination directory while rejecting missing-source, missing-parent, existing-destination, and boundary-escape cases with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file move requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop for the move runtime’s missing failure-path regressions

**Outcome**
- all Batch 16 lanes accepted
- Workstream A is advanced again: Sapling now supports seven accepted real single-file Pi execution families — append, exact replace, safe write-create, safe overwrite, safe delete, safe rename, and safe move — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-16-review-staging.md`
- `.coordination/batch-16-decision-log.md`
- referenced lane plans: `68-agent-move-runtime-core.md`, `69-agent-move-visibility-coherence.md`, `70-agent-move-boundary-guards.md`

### Batch 17

**Focus**
- Session A / safe single-file copy Pi execution
- copy-run visibility coherence
- boundary preservation while extending single-file Pi semantics to duplication

**What was done**
- extended the accepted Batch 16 append/replace/write-create/overwrite/delete/rename/move Pi baseline with one additional explicit Pi task family: `copy relative/source.txt to relative/destination.txt`
- made Pi duplicate one existing in-workspace UTF-8 file into one new destination file while rejecting missing-source, non-UTF-8 source, existing-destination, missing-parent, and boundary-escape cases with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file copy requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop for the copy runtime’s missing failure-path regressions

**Outcome**
- all Batch 17 lanes accepted
- Workstream A is advanced again: Sapling now supports eight accepted real single-file Pi execution families — append, exact replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, and safe copy — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-17-review-staging.md`
- `.coordination/batch-17-decision-log.md`
- referenced lane plans: `72-agent-copy-runtime-core.md`, `73-agent-copy-visibility-coherence.md`, `74-agent-copy-boundary-guards.md`

### Batch 18

**Focus**
- Session A / anchored single-file insert-after Pi execution
- insert-after-run visibility coherence
- boundary preservation while extending single-file Pi semantics to contextual in-file editing

**What was done**
- extended the accepted Batch 17 append/replace/write-create/overwrite/delete/rename/move/copy Pi baseline with one additional explicit Pi task family: `insert "..." after "anchor" in relative/path.txt`
- made Pi mutate one existing in-workspace UTF-8 file when the anchor text matches exactly once, while rejecting missing-anchor, duplicate-anchor, missing-target, directory-target, non-UTF-8, and boundary-escape cases with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file insert requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop around missing insert-after-specific failure regressions in the runtime test surface

**Outcome**
- all Batch 18 lanes accepted
- Workstream A is advanced again: Sapling now supports nine accepted real single-file Pi execution families — append, exact replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, and anchored insert-after — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-18-review-staging.md`
- `.coordination/batch-18-decision-log.md`
- referenced lane plans: `76-agent-insert-after-runtime-core.md`, `77-agent-insert-after-visibility-coherence.md`, `78-agent-insert-after-boundary-guards.md`

### Batch 19

**Focus**
- Session A / anchored single-file insert-before Pi execution
- insert-before-run visibility coherence
- boundary preservation while extending contextual in-file edit semantics symmetrically to Batch 18

**What was done**
- extended the accepted Batch 18 append/replace/write-create/overwrite/delete/rename/move/copy/insert-after Pi baseline with one additional explicit Pi task family: `insert "..." before "anchor" in relative/path.txt`
- made Pi mutate one existing in-workspace UTF-8 file when the anchor text matches exactly once, while rejecting missing-anchor, duplicate-anchor, target-missing, target-directory, non-UTF-8, and boundary-escape cases with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file insert-before requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop around missing insert-before-specific runtime failure regressions

**Outcome**
- all Batch 19 lanes accepted
- Workstream A is advanced again: Sapling now supports ten accepted real single-file Pi execution families — append, exact replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, anchored insert-after, and anchored insert-before — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-19-review-staging.md`
- `.coordination/batch-19-decision-log.md`
- referenced lane plans: `80-agent-insert-before-runtime-core.md`, `81-agent-insert-before-visibility-coherence.md`, `82-agent-insert-before-boundary-guards.md`

### Batch 20

**Focus**
- Session A / explicit single-file replace-all Pi execution
- replace-all-run visibility coherence
- boundary preservation while extending single-file text-replacement semantics beyond exact-one-match replace

**What was done**
- extended the accepted Batch 19 append/replace/write-create/overwrite/delete/rename/move/copy/insert-after/insert-before Pi baseline with one additional explicit Pi task family: `replace all "old" with "new" in relative/path.txt`
- made Pi mutate one existing in-workspace UTF-8 file by replacing all occurrences of the old text, while rejecting zero-match, target-missing, target-directory, non-UTF-8, boundary-escape, and empty-needle cases with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file replace-all requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop around the empty-needle replace-all semantics hole

**Outcome**
- all Batch 20 lanes accepted
- Workstream A is advanced again: Sapling now supports eleven accepted real single-file Pi execution families — append, exact replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, anchored insert-after, anchored insert-before, and explicit replace-all — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-20-review-staging.md`
- `.coordination/batch-20-decision-log.md`
- referenced lane plans: `84-agent-replace-all-runtime-core.md`, `85-agent-replace-all-visibility-coherence.md`, `86-agent-replace-all-boundary-guards.md`

### Batch 21

**Focus**
- Session A / explicit single-file prepend Pi execution
- prepend-run visibility coherence
- boundary preservation while extending single-file text-edit semantics symmetrically to append

**What was done**
- extended the accepted Batch 20 append/replace/write-create/overwrite/delete/rename/move/copy/insert-after/insert-before/replace-all Pi baseline with one additional explicit Pi task family: `prepend "..." to relative/path.txt`
- made Pi mutate one existing in-workspace UTF-8 file by prepending the provided text verbatim, while rejecting missing-target, directory-target, non-UTF-8, and boundary-escape cases with typed durable outcomes
- preserved `runtime_runs.changed_files`, `resume.last_active_files`, stable `latest_pi_execution`, and contract-shaped `explain`
- preserved sidecar submit as unsupported and kept explicit multi-file prepend requests routed to pending Grove/OMO work
- closed one narrow Oracle follow-up loop around quoted conjunction filenames in the prepend target parser

**Outcome**
- all Batch 21 lanes accepted
- Workstream A is advanced again: Sapling now supports twelve accepted real single-file Pi execution families — append, explicit prepend, exact replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, anchored insert-after, anchored insert-before, and explicit replace-all — while keeping transport and Grove scope closed

**Key references**
- `.coordination/batch-21-review-staging.md`
- `.coordination/batch-21-decision-log.md`
- referenced lane plans: `88-agent-prepend-runtime-core.md`, `89-agent-prepend-visibility-coherence.md`, `90-agent-prepend-boundary-guards.md`

## What the Batch 01–21 loop accomplished overall

The first twenty-one batches first hardened the repo’s contract and verification surfaces, then opened the main-functionality phase with accepted Session A execution-loop batches. In practical terms, the loop:

- made CLI/API/review/replay behavior more stable and testable,
- progressively narrowed replay determinism and frozen-field issues into accepted fixes,
- aligned candidate review behavior with the documented stable error surface,
- established a repeatable plan -> delegate -> verify -> adversarial-review loop with coordination artifacts for each batch,
- closed the cleanup chain with Batch 08 acceptance,
- landed the first accepted real thin Pi execution/reporting path in Batch 09,
- extended that into one accepted real single-file Pi workspace edit path in Batch 10,
- deepened it into one additional accepted single-file exact-replace Pi path in Batch 11,
- then extended it into one accepted safe single-file write-create Pi path in Batch 12,
- then extended it into one accepted safe single-file overwrite Pi path in Batch 13,
- then extended it into one accepted safe single-file delete Pi path in Batch 14,
- then extended it into one accepted safe single-file rename Pi path in Batch 15,
- then extended it into one accepted safe single-file move Pi path in Batch 16,
- then extended it into one accepted safe single-file copy Pi path in Batch 17,
- then extended it into one accepted anchored single-file insert-after Pi path in Batch 18,
- then extended it into one accepted anchored single-file insert-before Pi path in Batch 19,
- then extended it into one accepted explicit single-file replace-all Pi path in Batch 20,
- and then extended it into one accepted explicit single-file prepend Pi path in Batch 21.

## Additional work still required

Batch 21 materially advances the product, but it still does **not** complete the broader project-level DoD. The main remaining work is below.

### 1. Ship the real thin execution loop

**Why it still matters**

The spec still requires a user-facing one-thin real execution path:

`user input -> task submission -> route_task -> runtime execution -> durable outcome capture -> explain/resume visibility`

**Current evidence**
- `sapling-spec-bundle/parts/part_09_session_a_execution_loop.md`
- `sapling/core/sessions/lifecycle.py`
- `sapling/core/runtime/pi_runtime.py`

**Current repo reality**
- `submit_task()` now routes work, records a run, and can execute twelve accepted real single-file Pi task families through the CLI-led path: append, explicit prepend, exact replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, anchored insert-after, anchored insert-before, and explicit replace-all
- `run_pi_task()` now performs constrained real workspace file edits/creation/deletion/rename/move/copy, anchored insertion, replace-all mutation, and explicit prepend while recording both the durable execution artifact and typed changed-file data
- non-Pi paths still stop with `Execution not started because routed runtime is ...`

**Next work**
- decide what the next level of “real” Pi execution means beyond append, explicit prepend, exact replace, safe write-create, safe overwrite, safe delete, safe rename, safe move, safe copy, anchored insert-after, anchored insert-before, and explicit replace-all while staying inside Workstream A
- preserve the now-stable durable outcome, typed changed-file persistence, and resume visibility surfaces while extending execution realism
- write the next Session A batch against the accepted Batch 21 baseline rather than re-opening transport boundaries

### 2. Finish operational hardening around the real loop

**Why it still matters**

The spec’s operational-hardening slice depends on a stabilized execution loop and still expects replay/recovery/workflow verification beyond current fixture-level checks.

**Current evidence**
- `sapling-spec-bundle/parts/part_10_session_b_operational_hardening.md`
- `tests/evals/test_replay.py`

**Current repo reality**
- replay coverage exists and is now much stronger, but it is still mostly fixture-driven rather than full workflow/crash-restart integration against the final shipped execution path

**Next work**
- add workflow-level replay / recovery coverage for the actual execution loop
- extend operational visibility once the thin execution path is stable
- finish the repo-managed verification baseline that the ops slice expects

### 3. Connect real outcomes into the growth loop

**Why it still matters**

The growth path is still bootstrap-level compared to the spec’s required outcome -> growth -> routing/explain loop.

**Current evidence**
- `sapling-spec-bundle/parts/part_12_session_d_growth_feedback_loop.md`
- `sapling/core/learning/distill.py`
- `sapling/core/policy/router.py`

**Current repo reality**
- `distill.py` still centers on narrow fallback-approval and successful-Pi count triggers
- `router.py` consumes only a limited learned convention path and does not yet reflect the fuller real-outcome feedback loop described in the spec

**Next work**
- consume real execution outcomes as growth evidence
- make that evidence update candidate/convention lifecycle more directly
- expose the learned signal in routing and/or explain without letting it override config-owned defaults

### 4. Run a final docs-alignment pass after the shipped surfaces stabilize

**Why it still matters**

The docs pass deliberately left planned-vs-shipped cleanup that depends on the final execution and growth surfaces.

**Current evidence**
- `.coordination/agent-c-handoff.md`
- `sapling-spec-bundle/parts/part_11_session_c_docs_alignment.md`
- `README.md`

**Current repo reality**
- the current docs already separate planned and shipped material better than before,
- but Agent C’s handoff explicitly says the final user-facing execution workflow, final explain/output wording, and final growth-loop visible behavior were still moving outside its scope

**Next work**
- after execution-loop and growth surfaces stabilize, run one more narrow docs-alignment pass
- update the explanatory docs and handoff guidance without rewriting `docs/12` or `docs/13`

### 5. Treat Grove execution as deferred, not closed

**Why it still matters**

Grove is still present in routing/planning discussions, but current evidence shows that only the handoff/payload side exists; shipped execution does not.

**Current evidence**
- `sapling-spec-bundle/docs/13_v1_implementation_plan.md`
- `sapling/core/orchestration/grove_handoff.py`
- `sapling/core/policy/router.py`

**Current repo reality**
- escalation can still be selected in routing,
- but the implemented work so far does not ship a real Grove execution path,
- and `docs/13` continues to frame Grove as optional/deferred work rather than finished behavior

**Next work**
- keep Grove explicitly deferred unless the project decides to implement it as a later slice
- do not treat current handoff/payload support as shipped Grove execution

## Recommended next sequencing

The most sensible next order after Batch 21 is:

1. **Session A / execution loop completion**
   - extend the accepted Batch 21 single-file Pi lanes toward the next level of real execution behavior without widening transport or Grove scope
2. **Session B / operational hardening on that workflow**
   - replay, recovery, doctor, and workflow-level verification
3. **Session D / growth feedback loop**
   - connect real outcomes to candidate/convention/routing influence
4. **Session C follow-up / docs alignment**
   - reconcile the newly stabilized shipped surfaces into explanatory docs
5. **Optional later Grove work**
   - only if the project decides to move beyond the thin v1 execution path

## Summary

Batch 01–21 did not finish the entire product, but they did build and validate a disciplined implementation loop, close a long chain of contract/replay/candidate-review cleanup work, and then land thirteen consecutive accepted Session A execution batches: first a real thin Pi execution/reporting loop, then a real single-file Pi append lane, then a real single-file exact-replace lane, then a real single-file safe write-create lane, then a real single-file safe overwrite lane, then a real single-file safe delete lane, then a real single-file safe rename lane, then a real single-file safe move lane, then a real single-file safe copy lane, then an anchored single-file insert-after lane, then an anchored single-file insert-before lane, then an explicit single-file replace-all lane, then an explicit single-file prepend lane. After Batch 21, the repo is in a stronger verified state, and the next meaningful milestone is no longer “can Pi do any real workspace file mutation at all?” The next meaningful milestone is deciding and implementing the next deeper level of real execution inside Session A without widening transport or Grove scope.
