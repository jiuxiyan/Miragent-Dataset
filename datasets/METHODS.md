# How Miragent variants were constructed

A variant is a new presentation of a registered repair task. It keeps the parent program's repair objective and evaluation contract. The release admits one program per new ID. Proposals, intermediate code for composite edits and replicated runs receive no additional task IDs.

## Paired construction

1. Freeze the parent inputs, supported files, entry points, visible line permissions, target configurations and semantic requirements. Qualify a repair on the same release of the project before admitting a variant.
2. Select a permitted source location in both the input and the qualified repair. Apply corresponding changes. A repair may change the shape of the code, so matching is by the operation and its use in context.
3. Reconstruct the submitted view. For Real-world, restore protected bytes from the pinned archive and transfer editable lines to the changed input. Check that the repaired source can be obtained by a legal submission. Each accepted variant changes exactly one visible Rust file. The repair itself can involve several files.
4. Check duplication and observable behavior on both sides. Retain the parent failure for the input and require the repair to pass every registered check. Review related examples together and repeat execution in separate working directories before admission.
5. Assign the variant ID, preserve family and split constraints, then export the input independently of all reference files and trial data.

These checks establish outcomes on registered executions. They do not establish equivalence for every program input or for arbitrary executions with undefined behavior.

## Operators

The `operator` field gives the primary operator or indicates a composition. Each task is counted once.

| Code | Change | Miri | Real-world |
| --- | --- | ---: | ---: |
| VR | Rename bound variables or parameters and the uses that resolve to them | 61 | 29 |
| FR | Rename an internal function together with its references | 0 | 10 |
| SS | Split an expression, statement, binding or dependency declaration | 448 | 351 |
| SM | Merge compatible statements while retaining their evaluation order | 25 | 70 |
| CF | Restructure a branch or equivalent control path | 39 | 289 |
| XF | Move a closed computation into a function and update its call site | 47 | 98 |
| IC | Insert a small independent context related to existing types | 29 | 7 |
| COMB | Combine compatible changes on both program versions | 59 | 85 |
| **Total** | | **708** | **939** |

An operator label alone does not quantify difficulty or indicate where the repair belongs. In particular, SS includes declaration splitting and a small number of import reorganizations. Import and context changes can preserve an opaque operation without restructuring its body.

### Miri coverage

Classifying each original by the strongest change among its variants, 238 have a structural change beyond declaration splitting. Another 141 reach a declaration and assignment split. The remaining 28 have import-only changes (11) or independent context (17). Thus 407 parents have a variant, 379 have a structural variant under the broader definition, and 238 meet the stricter definition.

### Real-world repair proximity

Proximity was measured against the qualified repair, with input-side and repair-side changes aligned to their respective unmodified coordinates. Production function matches must be unambiguous. Comparisons exclude comments and insignificant whitespace. A changed line in the same function as a repair can be far from the repair itself.

| Criterion | Of 939 variants | Distinct parents |
| --- | ---: | ---: |
| In a function changed by the repair | 239 | 74 |
| Touches repair lines on both sides | 71 | 44 |
| Changes aligned repair lines on both sides | 51 | 33 |
| Changes matched token positions on both sides | 20 | 17 |
| Changes matched non-punctuation tokens on both sides | 17 | 14 |

The aligned-line measure is 51/939 (5.43%). The broader same-function measure is 239/939 (25.45%). Contextual transformations account for much of the dataset. These aggregate measurements use controlled material and are not supplied to the method.

## Screening and repeated measurements

The screening process checked exact contents, normalized tokens, syntax and structural similarity. It included both program sides and the intermediate steps of compositions. Exact shared inputs retained from the original protocol keep their distinct obligations. Review of near matches distinguishes common edits and shared code from repeated program pairs. Closely related tasks are linked for splitting. The [data guide](README.md#splitting) explains how to use these links.

Miri controls include the input, a qualified repair, a valid alternative, a behavior-changing control and a missing-operation control. Where an auxiliary control could not be transformed safely, the original control was re-executed under the same inherited contract. The runner checks its effective entry condition using the registered dynamic observations. Static entry hints can differ.

Real-world uses the fr-8 target configurations and all semantic components. Some original behaviors require correction. A control must reproduce the registered original observation, including any specified correction failure. A qualifying repair must satisfy the corrected result. Negative parser tests on measured transcripts are counted separately from actual program executions.

See [validation](VALIDATION.md) for the admission counts, controls, limitations and public verification scope.
