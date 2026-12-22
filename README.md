# Task ID crosswalk

These tables connect the [previous release](https://github.com/jiuxiyan/Miragent-Dataset/tree/7263f400b5c5fc0feeae75f309666c53f2055cdd) to the [English release](https://github.com/jiuxiyan/Miragent-Dataset/tree/c66c50b734d74ba6a2aee55873878037c3f329d7). They are maintained separately from the benchmark checkout.

| Dataset | Crosswalk | Current range | Matching evidence |
| --- | --- | --- | --- |
| Miri | [407 rows](miri.csv) | M-001 through M-407 | Upstream path and SHA-256 of the Rust entry file |
| Real-world | [119 rows](realworld.csv) | R-001 through R-119 | Package name, version and SHA-256 of the upstream archive |

Look up a task in the current checkout using the current_id column. Use previous_id to trace the corresponding task in the previous release. Group columns identify scoring groups, which may have more than one task. Group membership and the Real-world folds have been preserved.

Each dataset is numbered in ascending order of the previous IDs. Real-world cohort A precedes cohort L. The model-facing inputs have English requirements and comments. Some original identifiers have been reused for different tasks, so always record the source commit.

These labels support provenance only. Use the submission protocol and input files for the selected release. A new submission requires measurements bound to that release.
