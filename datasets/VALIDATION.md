# Miragent v2 validation

This release contains **2,173 tasks**. All 526 original tasks and 1,647 admitted variants are in the main evaluation. The two suites have separate scores. These are validation runs with evaluator-held controls. No repair model was evaluated.

| Suite | Original tasks | Variants | Denominator | Scoring families | Qualified reference controls |
| --- | ---: | ---: | ---: | ---: | ---: |
| Miri | 407 | 708 | 1,115 | 406 | 1,115 |
| Real-world | 119 | 939 | 1,058 | 111 | 1,052 |

Every variant has a qualifying repair. Six original Real-world tasks lack a qualifying repair for the pinned source and edit scope. They remain in the denominator. The full [data guide](README.md), [construction methods](METHODS.md) and [evaluation protocol](../evaluation/combined/) explain how to use the release.

## Checking a checkout

From the repository root, run the following offline checks with Python 3.9 or later.

```sh
python3 -IB dataset.py verify --deep
python3 -IB evaluation/combined/test_release.py
python3 -IB dataset.py summary --original-only
```

The SHA-256 of [manifest.json](manifest.json) is `e9d758e67250c5d27eed55402d5ec22dca94e0035f0730c123c62c0a72526cb7`. The parent commit is [`c66c50b734d7`](https://github.com/jiuxiyan/Miragent-Dataset/tree/c66c50b734d74ba6a2aee55873878037c3f329d7). The release was assembled in a separate checkout. All 6,463 parent files were hashed. The repository home page was updated. The other 6,462 files, including both original datasets and both original evaluators, were preserved byte for byte.

The public verification rebuilds configuration identities, checks all 26,875 input files, compares originals, verifies the evaluation contracts and checks split constraints. Full, original-only, single-task, multi-task and five-fold exports were compared to the registered bytes. The original-only exports match the original input trees. The publication check allowed only registered inputs, catalogs, documentation and evaluator code. Reference overlays, private clients, raw trials, adjudication records and intermediate proposals remain separate.

## Admission history

| Suite | Registered proposals | Measured | Inapplicable | Duplicate status | Other rejections | Admitted | Admitted / registered | Admitted / measured |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Miri | 809 | 808 | 1 | 0 | 100 | 708 | 87.52% | 87.62% |
| Real-world | 1,059 | 1,023 | 16 | 23 | 81 | 939 | 88.67% | 91.79% |

Registered proposals include unsuccessful attempts and revisions. They exclude sites discarded before registration. The measured column intersects the status columns. Of the 37 unmeasured proposals, 17 were inapplicable and 20 were identified as duplicates. Three further proposals received duplicate status after measurement. Other rejections include edits of little structural value, nonunique transformations, build failures and changed input or repair observations.

The following entries count **pass / fail** decisions across registered proposals. A proposal can fail several checks. Skipped, unclaimed and unreached checks count in neither column. Exclusions at admission are recorded as non-admissions. The duplicate status above is narrower than all failures of G3.

| Gate | Check | Miri | Real-world |
| --- | --- | ---: | ---: |
| G0 | Parent qualification | 809 / 0 | 1,059 / 0 |
| G1 | Applicable operation | 754 / 55 | 973 / 60 |
| G2 | Edit scope and interface | 802 / 2 | 1,013 / 10 |
| G3 | Duplication and structural distinctness | 792 / 12 | 984 / 48 |
| G4 | Compilation and project contract | 787 / 17 | 1,006 / 3 |
| G5 | Preservation of the registered input observation | 786 / 18 | 1,008 / 1 |
| G6 | Qualified repair passes target checks | 780 / 24 | 1,007 / 2 |
| G7 | Required semantic behavior | 770 / 33 | 1,007 / 2 |
| G8 | Controls and independent review | 776 / 32 | 1,008 / 15 |
| G9 | Reproducibility and admission | 708 / 0 | 939 / 0 |

All 1,647 accepted records have ten passes, two rounds of execution, independent review records and bound evidence. The two rounds include 10,836 task-level trials for admitted variants. Miri used five roles per task per round. Real-world used two. Four additional comparison trials on one proposal do not count toward this total. Independent review included a separate read-only check of recorded evidence. It did not supply the executions or an external certification.

### Duplication and splitting

The screen covered 1,831 measured proposals, including rejections, alongside original programs and intermediate edits. Of the high-similarity comparisons, 305 involved at least one of the 312 proposals measured in the final expansion. Within this subset, 261 comparisons remained when restricted to admitted candidates and relevant controls. A proposal can appear in several comparisons. A high similarity score alone does not establish that two tasks are duplicates.

All 543 Miri and 23 Real-world grouping links are contained within their assigned folds. Parent, family, split unit, isolation group and identical input group each map to a single fold. Two Miri pairs and seven Real-world pairs deliberately share visible input while retaining distinct test obligations. Use the [published folds](README.md#splitting) and report family-level results alongside task-level results.

## Final execution checks

The final regression used new working directories and one frozen selection per suite. Each successful task required its own measured source, all of its registered tests and its own trial identity. We reconstructed observations and recomputed the scores from recorded evidence. The counts below are separate from the two admission rounds.

For each of 5,418 variant and control-role pairs, the final controlled source matched both of its admission records. The final regression used 10,800 distinct task-level trial IDs across the controlled evaluator and the public entry point. This count includes incomplete measurements and the full original-only repeat. None of these IDs appeared in the previous ledger or the earlier draft runs.

### Miri

For each of 1,115 tasks the controlled evaluator ran the following five roles. Each role used all 1,260 target configurations and 12,765 semantic executions, including repetitions. The 5,575 trials comprised **70,125 executions**. Each role reproduced the corresponding parent observations under the registered comparison.

| Role | Required outcome | Confirmed tasks |
| --- | --- | ---: |
| Presented input | Target rejected | 1,115 |
| Qualified repair | Pass | 1,115 |
| Alternative repair | Pass | 1,115 |
| Behavior-changing control | Behavior changed | 1,115 |
| Missing operation | Entry requirement violated | 1,115 |

Across the 708 variants, 1,430 of 2,124 auxiliary controls used different source bytes from the corresponding parent control. The changed controls comprised 536 alternatives, 428 behavior-changing controls and 466 omissions. The other 694 reran the original control under the inherited contract. They check the evaluator's behavior. They provide less evidence about the transformed context than a paired auxiliary edit.

The effective entry rule uses dynamic evidence. On `M-292-v01` the static hint differs for the reference, alternative and behavior-changing control. The effective entry checks passed and the missing-operation control was rejected. For 25 presented inputs the effective entry check was already negative, in agreement with the parent observation. A target rejection alone does not determine every component of a task's observation.

A separate execution using `dataset.py` and the same reference sources reproduced all 1,115 successful decisions through eight waves. The public checkout includes the checks needed for this measurement. Repeating the positive-control run requires the reference sources, which are withheld.

The first separate original-only Miri check produced 406 passes and one invalid measurement. In `M-212` the inner observation ended 56.305 ms after the enclosing timestamp. The scorer withheld the rate. We retained this run and repeated the entire 407-task original-only selection with the same sources, fresh trial identities and the same timing checks. The repeat passed in full. The combined run already had a complete independent observation for this task. No results were spliced across runs.

### Real-world

| Controlled selection | Tasks | Target configurations | Semantic components |
| --- | ---: | ---: | ---: |
| Presented inputs | 1,058 | 4,071 | 2,250 |
| Qualified repairs | 1,052 | 4,050 | 2,238 |

Of the 1,058 input trials, 91 were completed by workers that had finished their own batches. Each transferred record was rechecked under its original selection and contributed exactly one trial.

The input check matched all 119 original sources to the active records from construction. It then compared the target and semantic outcomes for each original and variant against those records. All presented inputs retained the registered target failures. There were 4,038 Miri error observations and 33 expected program terminations. The termination counts by parent group were `R-031` (15), `R-035` (13), `R-088` (5).

At the task level, 1,030 inputs passed the semantic checks. The 23 incorrect results for `R-096`, `R-097` and their variants and the 5 behavior changes for `R-061` and its variants matched their registered correction requirements.

All 4,050 target checks and 2,238 semantic components on qualified repairs passed. For each of the 4,050 passing target records, an additional check rejected a deliberately unsatisfied postcondition. These checks and the negative tests on recorded semantic values exercise the scorer without running the programs again.

The 113 qualified original controls were measured as legal edits to the exact release presented for repair. For 94 of these tasks the resulting source tree differs from the historical reference tree. Both the controlled and public runs used the same qualified edits. A separate release of the upstream package cannot stand in for a measured submission.

The six original tasks `R-032`, `R-042`, `R-052`, `R-083`, `R-086` and `R-089` retained input observations but had no qualified same-release repair. Their 21 targets and 12 semantic components are outside the positive-control run. We recorded an explicit `no_patch` for these six slots in that selection. The original `R-016` has a qualified repair but no accepted variant because the remaining transformation sites were protected.

**Controlled environments.** Standard evaluation accounted for 1,016 tasks. The local evaluator used a rebuilt target standard library for four tasks derived from `R-006` and `R-051`, and an isolated test compatibility projection for 38 tasks derived from `R-029`, `R-076` and `R-084`, counting the originals in both groups. The latter retain unprojected sources for semantic checks. These 54 adapted target observations per full input selection have separate execution identities. They cannot be imported as historical public fr-8 receipts. `R-076-v04` retains a known whole-file parsing limitation in the construction tools. Its changed function parses and the registered executions completed.

**Public-only execution.** A separate run of the same qualified sources used all 23 public waves. All 2,238 selected semantic components and all 102 in-package targets passed. This established 17 complete outcomes for `R-105` and its variants. The other 1,035 delivered tasks had 3,948 missing external target measurements, so the overall rate and family macro-average were withheld. The entire suite requires **3,969 external measurements**, including the 21 targets on the six originals outside the positive controls.

The public fr-8 runner preserved the 4,680 scored output streams in this run. For 2,933 auxiliary streams from successful Cargo commands it retained digests only. The controlled remeasurement stored the underlying command streams separately.

### Submission and scoring checks

A separate read-only review covered 15 public CLI selections, 42 waves and 3,115 distinct measured trials, including the incomplete original-only run. It checked file digests and recomputed task, stratum and family results. The public runner code is included here. These private control receipts are withheld.

- All 2,173 unmodified inputs received zero credit. Reverting a variant to the parent received zero credit for all 1,647 variants, both with the full parent view and with only the changed file supplied. This includes cases where display names differ from archived names.
- Mixed live selections distinguished positive, drift, omission, timeout, unchanged and reverted submissions. A rejected Real-world edit left a valid submission for the same parent eligible for evaluation.
- Fresh target-only handoffs checked exact request matching, successful and failing targets, a deliberately omitted wave and rejection of foreign plans and waves. Missing observations remained unresolved. Raw results and receipt pins were checked by offline replay.
- Independent original-only runs retained the denominators 407 and 119. The 407 Miri and 113 qualified Real-world sources received fresh trials. The task decisions, missing checks and family statistics matched the original stratum of each combined run. Partial submissions keep the full chosen denominator. Task and family bounds were recomputed independently for the recorded selections.

## Composition by source category

Miri categories follow the source directory labels. `_root` denotes inputs from the top level of the source collection. Real-world A and L follow the original cohorts.

| Miri category | Originals | Variants | Total |
| --- | ---: | ---: | ---: |
| `intrinsics` | 89 | 121 | 210 |
| `tree_borrows` | 46 | 88 | 134 |
| `stacked_borrows` | 39 | 68 | 107 |
| `data_race` | 30 | 76 | 106 |
| `both_borrows` | 33 | 65 | 98 |
| `validity` | 40 | 51 | 91 |
| `_root` | 25 | 43 | 68 |
| `dangling_pointers` | 21 | 34 | 55 |
| `unaligned_pointers` | 14 | 36 | 50 |
| `provenance` | 13 | 29 | 42 |
| `uninit` | 11 | 30 | 41 |
| `function_pointers` | 14 | 15 | 29 |
| `match` | 8 | 18 | 26 |
| `function_calls` | 9 | 11 | 20 |
| `alloc` | 8 | 11 | 19 |
| `concurrency` | 3 | 5 | 8 |
| `tail_calls` | 3 | 3 | 6 |
| `weak_memory` | 1 | 4 | 5 |

| Real-world cohort | Originals | Variants | Total |
| --- | ---: | ---: | ---: |
| A | 90 | 709 | 799 |
| L | 29 | 230 | 259 |

Miri has one to seven variants per original. The 112 covered Real-world parents have one to 22 variants each. These related examples do not represent independent bugs. Validation concerns the recorded execution paths and the stated split checks. It does not establish equivalence on untested paths, rule out prior training exposure or measure a model's repair ability.
