# Proposed supplemental ClassEval parity: offline preparation only

**Not run; team scope approval pending.** This is a reviewable proposal and
disabled configuration package, not new model results. The previously
completed 54 valid model trials and 94/94 Oracle evidence are unchanged.
No supplemental inference, API calls, provider credits, or Harbor jobs have
been started. Neither benchmark task bodies nor candidate code, traces,
credentials, or private machine paths are published here.

## Predeclared alternatives

| Proposed experiment | Tasks | Repeats per side | Valid paired slots |
|---|---:|---:|---:|
| Primary: all verified tasks | 94 | 3 | 564 |
| Fallback: stratified subset | 24 | 3 | 144 |

The [machine-readable plan](supplement-plan.json) preserves all task IDs,
strata, exact 708 slot orders, six logical repeats per alternative and
eight-task paired sanity selections. These are **alternatives**, not a
combined request for 708 paid attempts. The primary contains every task in the
unchanged 94-task verified split. The fallback sample is selected without
using earlier model outcomes: within each known upstream caveat stratum,
rank by upstream test-class count, skeleton character length and numeric ID,
then take midpoint quantiles `floor((2i+1)n/(2k))`.

| Fallback stratum | Pool | Selected |
|---|---:|---:|
| Documented contradiction | 13 | 4 |
| Documented under-specification | 13 | 4 |
| Other starter/example/CPU caveat | 4 | 2 |
| Not previously flagged | 64 | 14 |

The fallback is a stratified sample, not a claim of population equivalence.
Report its aggregate and stratum-specific results; do not delete or replace
tasks after observing outcomes. The six historical ClassEval_77 unchanged
starters ended at the 4,096-token limit; a separate targeted higher-cap paired
diagnostic could be approved if the fallback is chosen (77 is not selected
in this predeclared fallback). Do not silently pool that diagnostic with the
fallback aggregate.

The schedule is repeat 1, 2, 3, each with deterministic seed 20261230,
shuffled task order and shuffled original/Harbor side order within each
task pair. The first eight pairs of repeat 1 form the proposed sanity
check; report infrastructure/artifact validity on both sides before
continuing. Team guidance is needed on whether those valid sanity slots
count toward repeat 1 or require a separately budgeted 16 slots.
Do not repeat valid slots; only documented infrastructure-invalid slots
may be replaced, subject to the agreed retry/credit policy.

## Portable, disabled configs

From the adapter directory, materialize the exact proposed configs in a
**new** local directory:

```sh
python scripts/prepare_supplement_configs.py --output /tmp/classeval-supplement
```

This pure standard-library generator reads the [plan](supplement-plan.json)
and [template](supplement-config-template.yaml), verifies the schedule and
fallback quantiles, and writes:
- 564 and 144 unique per-slot configs respectively, one attempt per job;
- six whole-logical-run **alternative** configs per scenario (do not run both
  the slot jobs and their whole-run alternatives);
- per-scenario exact-selection copies of the reviewed offline original-file
  collector and comparison helper, plus expected-task IDs;
- SHA-256 manifest of the generated configs and offline tools.

The configs use relative input and future-job paths. `--input-root` accepts
a non-traversing relative path. The generator does not create task inputs or
future job directories, invoke Harbor, contact a model, download anything, or
read credentials. The endpoint is **deliberately unusable** at
`http://127.0.0.1:1/v1`; no relay is configured, no provider key is present.
Do not run these configs as model jobs. After approval, a separately reviewed,
guarded relay and orchestrator must be prepared; the previous runner is
hardcoded to nine tasks and 4,096 tokens and is not suitable unchanged.

The local-only input preparation (not published as task bodies) generated
94 independent original agent workspaces from the pinned upstream rows
and 94 corresponding Harbor tasks using the verified adapter split. The
agent-visible task.toml, prompt, skeleton and environment bytes were matched
and the same verified 1.19.6 executable layer installed in both input
contexts. Fallback input contexts were byte-identical copies of the selected
primary task inputs. Original workspaces contain no reference/tests; the
Harbor verifier is separate. Keep benchmark data local and retain its
CC BY-NC 4.0 license; no registry redistribution is authorized here.

For reproduction after approval, derive these two independent input sets
from the pinned upstream revision and adapter base commit in the plan,
using the same template and original-side staging rules described in the
adapter README. Use the exact task ID lists in the plan, not the historical
nine-task parity helper unchanged. Verify hashes and no hidden source in
agent-visible inputs before launch. The original offline Docker scorer
accepts explicit `--task-ids`; use each generated tool's exact-selection
list and assemble three independent, complete logical job directories per
side from validated slot results. Never mix historic or canceled results
into a new run, and never treat infrastructure failure as candidate zero.

### Offline checks

[Preflight evidence](supplement-preflight-summary.json) records 94 and 24
paired input checks; all 708 local per-slot configs resolved exactly one
intended task in Harbor 0.26.0. The portable generator's 708 per-slot plus
12 logical-alternative configs were parsed against that installed JobConfig
schema, representative configs checked via Harbor's print-only
`--print-config` with a synthetic placeholder, and specialized offline
tools checked with synthetic fixtures. No job was run.

### Remaining decisions before live experiments

1. Team approves full 94 or fallback 24, whether a targeted 77 diagnostic
   is separate, and the sanity accounting/retry policy.
2. Confirm exact requested model/served dated release and identical agent,
   environment, prompt and tools. Proposed cap is **8,192 per response**
   (both sides), not enforced by these files. It must be enforced by an
   approved memory-only relay; the real credential must never enter Docker
   argv, config files, logs or the repo.
3. Freeze an actual runtime revision; the historical installed Harbor
   0.26.0 was used only for offline preflight. If team requires current
   upstream main, revalidate against a pinned revision. Run full Oracle on
   the intended execution machine before generation (task 35 CPU sensitivity).
4. Confirm provider quota/rates, total request/token ceilings, execution
   window and bounded infrastructure retry policy. Only then adapt and
   validate the live orchestrator.

## Budget reference, not a new experiment estimate

Historical 54 valid trials accounted for 323 HTTP requests (including
pretrial diagnostic and aborted calls), 2,599,352 input and 188,586 output
tokens. Linear projections using those old settings and direct-provider
retail reference rates, not the actual team provider charge:

| Scope | Previous-setting input projection | Output projection | Requests | Retail reference |
|---|---:|---:|---:|---:|
| 564 slots | 27.15M | 1.97M | ~3,374 | ~$10.51 |
| 144 slots | 6.93M | 0.503M | ~861 | ~$2.68 |

The reviewer estimated roughly $11 for full 94 at the previous settings.
These numbers include historical conservative accounting and are not a
quote or a precise higher-cap cost/time prediction. Actual usage, provider
charge and duration may differ materially under the proposed 8,192 cap.
Official publication and license-compatible dataset registration remain
separate unresolved steps; this plan does not change either canonical PR
field or historical results.
