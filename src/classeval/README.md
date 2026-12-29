# ClassEval → Harbor Adapter

## Overview

This adapter emits ClassEval's Python class-generation tasks for Harbor. It pins
upstream commit `eaeac44d0d5dcd8a95feec50726d66fedc73a98f` and verifies SHA-256
checksums before using its data or evaluator. This is a local contribution
prototype: the contribution is listed as working on the bench-pool board;
local model parity was completed on December 29, 2026; formal maintainer review and registry publication are pending.

## What is ClassEval?

[ClassEval](https://github.com/FudanSELab/ClassEval) contains 100 manually written
Python class-level tasks and 410 methods. Each task provides a skeleton,
reference implementation, original unit tests and a list of test classes.
[Paper](https://arxiv.org/abs/2308.01861).

Upstream software is MIT licensed. **The dataset is CC BY-NC 4.0**, as explicitly
stated in the upstream README. Using this converter does not grant broader data
rights. Confirm Harbor's acceptance of that data license before publication.

## Adapter Features

- Generates all 100 upstream tasks with `--split full` for diagnosis.
- Adapts the holistic class-generation setting only. Upstream incremental and
  compositional generation strategies are outside this adapter's scope.
- The default `verified` split excludes six documented upstream problem tasks,
  producing 94 tasks. `--split parity` selects the nine-task parity
  subset below; no additional tasks are removed from the default split.
- Preserves original skeletons, assertions, reference implementations and test
  class lists. Executes the pinned upstream `AutoTest` code for
  five-second test-class timeouts and success classification.
- Reward is binary class-level pass@1: every upstream-declared test class must
  be successful, including nonzero tests. Upstream-provided imports are available; a submitted
  Python module is compiled without rewriting its source.
- Keeps references and tests outside the agent build context. The agent sees
  only the skeleton, instructions and environment dependencies.
- Downloads only five checksum-pinned upstream files when no local checkout is
  supplied. No generated benchmark data is checked into the adapter repository.
- Pins Python runtime dependencies and four NLTK resources. No model API is
  used for conversion or Oracle verification.

## Generated Task Structure

```text
classeval-<id>/
├── task.toml
├── instruction.md
├── NOTICE.md
├── provenance.json
├── environment/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── install_nltk_data.py
│   ├── nltk_resources.json
│   └── solution.py             # original skeleton only
├── solution/
│   ├── solve.sh
│   └── solution.py             # original reference, mounted for oracle only
└── tests/
    ├── Dockerfile              # isolated verifier build
    ├── DATA_LICENSE.txt
    ├── test.sh
    ├── grade.py
    ├── task_data.json
    ├── test_code.txt           # original assertions
    └── upstream/              # original evaluator and MIT license
```

## Run Evaluation / Harness

**Registry status:** unpublished. No registry command is available until the
team accepts the license, approves the contribution and publishes the dataset.

From the adapter repository root, after generating tasks:

```bash
harbor run -c src/classeval/run_classeval.yaml
# One task:
harbor run -p datasets/classeval/classeval-1 -a oracle -n 1
# Negative control (unchanged skeletons must not pass):
harbor run -p datasets/classeval -a nop -n 2
```

Use Docker or a team-provided environment. The reference YAML defaults to
Oracle. No model credentials are needed for Oracle or nop.

## Usage: Create Task Directories

From `src/classeval/`:

```bash
uv sync --locked
uv run --locked pytest -q
uv run classeval --output-dir ../../datasets/classeval
# Offline generation using a checkout at the pinned commit:
uv run classeval --upstream-dir /path/to/ClassEval --output-dir ../../datasets/classeval
# Individual task/debugging:
uv run classeval --task-ids ClassEval_1 --output-dir /tmp/classeval-one
# Diagnostic conversion including excluded upstream tasks:
uv run classeval --split full --output-dir /tmp/classeval-all-100
# Nine-task parity subset:
uv run classeval --split parity --output-dir /tmp/classeval-parity
```

Use `--limit N` for a small development run, `--cache-dir PATH` to control
download storage, and `--overwrite` to replace selected generated task folders.
Unknown or excluded IDs cause an error. Existing output is preserved unless
overwrite is explicitly requested. Generation rejects existing output folders
containing tasks outside the selected set, even with overwrite. Use a distinct
output directory for every split/subset rather than accidentally including extra
tasks in a Harbor evaluation.

## Comparison with Original Benchmark (Parity)

**Completed locally on December 29, 2026.** All 54 valid trials (9 tasks ×
3 repeats × 2 sides) used OpenCode 1.19.6 and the requested
`deepseek-v4.1-flash` model, pinned to the provider-reported served ID
`deepseek-v4-1-flash-261214`. The same independent original-side file-generation
and Harbor-side settings were used. Formal reviewer acceptance is pending.

| Agent | Model | Metric | Runs per side | Dataset Size | Original (mean ± SEM) | Harbor (mean ± SEM) |
|-------|-------|--------|---------------|--------------|-----------------------|-----------------------|
| OpenCode 1.19.6 | DeepSeek V4.1 Flash 1214 | Class-level pass@1 | 3 | 9 | 51.85% ± 3.70% | 48.15% ± 3.70% |

Original run scores: 5/9, 4/9, 5/9. Harbor run scores: 4/9, 4/9, 5/9.
The ranges overlap (44.44–55.56% on both sides), meeting the numerical
range-overlap criterion. Paired-run MSE is 0.004115 (fraction scale);
26/27 task-level paired outcomes agree. This is a small predeclared subset,
not an equivalence claim for all 94 tasks. See [per-trial score and hash evidence](validation/parity-results-2026-12-29.json)
and [parity experiment metadata](parity_experiment.json). Dataset/parity
upload URLs and formal review remain pending. A [temporary public redacted results mirror](https://huggingface.co/datasets/adeleinwonderland/classeval-parity-experiments/tree/65fc3649c5130e40ffd2e547a95b9d9f1df553a8) is available for review; it is not a canonical Hugging Face parity PR. The official repository rejected the submission with HTTP 422 because its file count exceeded the limit.

Original scoring reproduction uses the pinned upstream
`classeval_evaluation/test_pipeline.py`. The file verifier uses the same upstream assertions and success criteria,
but does not apply chat-output extraction or implicit decorator rewriting to
an already-saved Python file. For the live-agent comparison, both sides must
use this same file handling. `scripts/score_original.py` accepts the upstream
JSON schema, but each `predict[0]` must contain the contents of a single Python
submission file, not a raw chat completion or Markdown-wrapped answer. Do not
use it to reproduce chat evaluation; use the pinned upstream chat evaluator
for that. The scorer stages test data directly from the pinned upstream JSON, without
invoking Harbor task generation or reading generated tasks, and uses the same
file-only scoring shim. It does not modify the upstream checkout; local
rescoring alone is not a live-agent parity experiment.

Saved-prediction scoring reproduction (this does not run an agent or constitute
an original-side parity experiment):

```bash
PYTHONPATH=src uv run python scripts/score_original.py \
  --predictions /path/to/predictions.json \
  --split parity \
  --upstream-dir /path/to/ClassEval \
  --output-dir /path/to/original-rescoring \
  --backend docker
```

The scorer checks the complete expected task set (`--split parity` by default,
`--split verified`, `--split full`, or explicit `--task-ids`), and rejects
missing/extra predictions rather than inflating the denominator. A missing
answer for a completed attempt must be represented by an empty file body, not
an absent task record.

The default Docker backend builds the same pinned offline evaluation image
from the verifier template, and stages task metadata/test code directly from
the upstream JSON. No host credentials or writable source directory are mounted.
Use `--backend trusted-local --python /path/to/evaluation-venv/bin/python`
only with trusted references, never arbitrary model-generated code. The
pinned evaluation dependencies and NLTK resources must match Docker in that
case.

Before any inference, prepare and compare the original and Harbor agent inputs
(no model credentials required):

```bash
PYTHONPATH=src uv run python scripts/prepare_parity.py \
  --upstream-dir /path/to/ClassEval --output /path/to/parity-preflight
```

This compares SHA-256 hashes of the prompts, skeletons, and environment inputs
for the 9 tasks, and leaves independently staged original agent workspaces
containing no hidden tests/reference files. The same independently staged inputs were used for the completed parity run.
After three completed independent runs on each side, the score-comparison
helper validates complete task sets and computes mean, sample SEM, range overlap
and paired-run MSE. It intentionally distinguishes numeric comparison from
verified experiment provenance:

```bash
PYTHONPATH=src uv run python scripts/compare_parity.py \
  --original original-1/summary.json original-2/summary.json original-3/summary.json \
  --harbor harbor-job-1 harbor-job-2 harbor-job-3
```

Original-side agent integration follows Scenario 2: the original project has LLM generation scripts but no native Codex/Claude-Code agent runner. For this local experiment, Harbor served only as the same CLI agent launcher on independent upstream inputs; the original scorer ran separately from authentic upstream JSON. This bridge approach remains subject to formal maintainer acceptance. Tell the agent on both sides that only the self-contained
`/app/solution.py` is graded and that any added helpers must live in that file.

**Predeclared sample (used in the completed experiment).** Select 9
of the 94 verified tasks (9.57%). The same 9 tasks are used on both sides:

| Task | Class | Upstream test classes |
|------|-------|-----------------------|
| ClassEval_12 | BlackjackGame | 4 |
| ClassEval_52 | Lemmatization | 4 |
| ClassEval_55 | Manacher | 3 |
| ClassEval_70 | PersonRequest | 4 |
| ClassEval_75 | ShoppingCart | 5 |
| ClassEval_77 | Snake | 5 |
| ClassEval_90 | URLHandler | 6 |
| ClassEval_94 | VendingMachine | 6 |
| ClassEval_95 | Warehouse | 7 |

Selection was made without observing any new model outputs. Start from
the 94 verified tasks; exclude from the *parity sample only* the
12 reproduced prompt/test conflicts, nine under-specified cases, additional
documented starter/description defects, and the CPU-sensitive task 35 (see
Notes & Caveats). This leaves 69 tasks ranked by test-class count, skeleton
character length, and numeric ID. Select midpoint ranks
`floor((2i+1)*69/18)` for `i=0..8` (zero-indexed). The sample covers varying
test complexity and applications but is not a claim about the defective
tasks' performance. The 94-task and diagnostic 100-task splits are unchanged.

The approved model and scope were DeepSeek V4.1 Flash, nine tasks and
three runs per side. Both sides used the same OpenCode 1.19.6 executable
(Linux ARM64 official npm package, SHA-256
`0dc19cfbfaa07fbde5a8b574aab2319e898e2215a138618d7a7bd41ae7dee567`).
The executable was copied as an identical local image layer in both task
environment inputs and installed-agent setup was skipped. All other agent-visible
inputs matched by SHA-256. The actual provider selector was
`ppapi/deepseek-v4.1-flash` with OpenAI Chat Completions; every accepted
stream reported served model `deepseek-v4-1-flash-261214`. Network access
was restricted to a local loopback relay reachable from Docker, which
forwarded only the authorized provider endpoint and exact model. The relay
retained the credential in memory and passed only a temporary dummy token
into Harbor. The real key must not be passed in command-line arguments,
config files, the repo or result logs.

The original and Harbor agent prompts, cwd (`/app`), 600 s agent limit,
tool policy (web search disabled), pinned environment and 4096-token per-response
cap matched. The paired smoke counted as the first two valid attempts;
remaining slots were completed without rerunning any valid result. Three
infrastructure-canceled task attempts were logged separately and replaced.
Two pretrial requests stopped on provider model-ID mismatch; a one-request
identity diagnostic established the exact 1214 release. Including these
requests and infra failures, 323 HTTP inference requests accounted for
2,599,352 input and 188,586 output tokens. Actual team charge is unavailable.

For reproduction, prepare the same pinned agent image layer and supply a
credential-safe approved relay. The examples below use dummy relay
credentials only; do not export a real team API key into Harbor/Docker argv.
Run independent generation on each side. For the original side use
Harbor solely as the agent launcher, on independently staged upstream
inputs without tests/references and with verification disabled. Collect
each independently generated file and score directly from pinned upstream
JSON. Merely rescoring Harbor predictions is not parity.

```bash
# Dry input preparation only:
PYTHONPATH=src uv run python scripts/prepare_parity.py \
  --upstream-dir /path/to/ClassEval --output /path/to/parity-bridge \
  --agent-only-bridge

# After adding the same verified OpenCode executable layer to both inputs,
# run only with an approved credential-safe local relay. Repeat separately.
harbor run -p /path/to/parity-bridge/harbor -a opencode \
  -m ppapi/deepseek-v4.1-flash --ak version=1.19.6 --ak skip_install=true \
  --base-url "$LOCAL_RELAY_BASE_URL" --api-key-name PARITY_RELAY_TOKEN \
  --api-format openai_chat_completions --allow-agent-host "$LOCAL_RELAY_HOST" \
  --ak disable_web_search=true -n 1 --job-name harbor-parity-run-1

# ONLY after approval: run a separate original generation job with the same
# options as the Harbor-side command, using the independent bridge input.
harbor run -p /path/to/parity-bridge/original-agent-bridge -a opencode \
  -m ppapi/deepseek-v4.1-flash --ak version=1.19.6 --ak skip_install=true \
  --base-url "$LOCAL_RELAY_BASE_URL" --api-key-name PARITY_RELAY_TOKEN \
  --api-format openai_chat_completions --allow-agent-host "$LOCAL_RELAY_HOST" \
  --ak disable_web_search=true --disable-verification -n 1 \
  --job-name original-parity-run-1

# Collect independent artifacts and verify exact coverage/agent configuration.
PYTHONPATH=src uv run python scripts/collect_original_predictions.py \
  --job /path/to/jobs/original-parity-run-1 --output /path/to/original-predictions-1 \
  --agent opencode --agent-version 1.19.6 --model ppapi/deepseek-v4.1-flash
PYTHONPATH=src uv run python scripts/score_original.py \
  --upstream-dir /path/to/ClassEval --split parity --backend docker \
  --predictions /path/to/original-predictions-1/predictions.json \
  --generation-manifest /path/to/original-predictions-1/generation_manifest.json \
  --output-dir /path/to/original-1
```

The collection step refuses unsuccessful or unverifiable artifact transfers;
investigate those errors rather than silently treating an infrastructure
failure as a wrong answer. The original scorer verifies the artifact hashes
before running the tests.

## Notes & Caveats

Exclusions are encoded in `src/classeval/exclusions.json`, with original tests
left unchanged:

| Task | Class | Reason |
|------|-------|--------|
| ClassEval_17 | CalendarUtil | A test expects a fixed January 2024 event to be in the future. |
| ClassEval_48 | IpUtil | An assertion expects an external hostname specific to the author's machine. |
| ClassEval_51 | KappaCalculator | Exact-float equality assertions differ at machine precision. |
| ClassEval_58 | MinesweeperGame | Random placement can put two mines in one cell; original reference failed one probe and passed another. |
| ClassEval_69 | PDFHandler | Declared base test class has zero tests; upstream classifies that as an error. |
| ClassEval_97 | Words2Numbers | A declared test-class name has leading whitespace. |

The full diagnostic split is convertible but is **not** claimed Oracle-clean.
This subset must be disclosed in every result; its scores are not the original
100-task benchmark score.

Original starter skeletons for tasks 5, 22, 43 and 46 have quote/syntax defects.
They remain unedited in the instruction and starter file; implementing the
described class includes correcting starter syntax. Reference code and test
assertions remain unedited.

A December 24 reviewer independently reproduced prompt/test discrepancies
in 12 otherwise Oracle-passing tasks. These are upstream benchmark issues;
the verified split preserves the tests and does not claim that every
original prompt is sufficient to infer the tested behavior. Pending team
decision, no additional task is excluded from the verified split:

| Task | Example discrepancy |
|------|---------------------|
| 23 | Overflow described as infinity; hidden test expects False. |
| 25 | Test calls an unspecified set_cookies method. |
| 38 | Prompt describes changing a column; test expects an appended uppercase copy. |
| 43 | Existing employee update described as True; hidden test rejects a new field. |
| 49 | matches_requirements argument meanings are not fully specified. |
| 53 | Case sensitivity described and tested differently. |
| 61 | set_volume described as returning True; test expects None. |
| 62 | Test retains a listed stop word. |
| 66 | Test removes a trailing semicolon as well as decoding entities. |
| 74 | Failed recv described as False; test expects -1. |
| 89 | answer described as bool; test expects a list of cards for pass. |
| 92 | Search described as list of tuples; test expects a tuple or None. |

Nine additional tasks were flagged as under-specified rather than directly
contradictory: 18, 39, 44, 46, 57, 67, 81, 82, 96. Task 40 also has a
documented example/test discrepancy. Independent reproduction details:
[review of 9b75706](https://github.com/harbor-index/adapters/pull/129#pullrequestreview-6492189480).
Task 35's EightPuzzleTestSolve is sensitive to CPU speed; preserve the
upstream five-second limit, record timeout class names, and run Oracle on
the intended parity machine before model experiments.

Python 3.11.13 and the pinned runtime dependencies differ from the historical
upstream recommendation of Python 3.8. Both parity sides must use the same
recorded environment. Four NLTK resources are installed at image-build time;
runtime evaluation is offline. In Docker, the trusted result controller runs
as root, stages the candidate read-only, and launches the upstream grader as
`nobody`, so upstream read-only file assertions retain their meaning. Both
parity sides must use the same privilege policy.
The unmodified ClassEval_52 reference is retained; its Oracle-only input
drops the three download calls that upstream chat extraction previously
removed, using the same resources already bundled in the offline image.
Submitted files do not go through this Oracle preparation.
The revised task runs verification in a separate, offline image; Harbor
transfers only the submitted `/app/solution.py`. Both images pin the
same Python base manifest and use identical grader dependency pins.
Generated tasks keep attribution in `NOTICE.md` and the verifier's
`tests/DATA_LICENSE.txt`, not in the agent image. A wrong or absent answer
writes a zero reward, including an isolated worker crash or a missing worker
report after trusted setup. Verifier setup or input failures exit with no
reward. Only the root controller writes the final reward; the worker cannot
write to its directory directly. The evaluator still imports candidate code
in the same Python process as unittest, so deliberate monkeypatching of the
worker or its report remains possible. This is hardening, not a comprehensive
adversarial sandbox. Local same-UID rescoring is not a security boundary; use
the separate Docker verifier for untrusted agent submissions.

The local authoring run uses Harbor 0.26.0 and adapter-contract checkout
`7b4df9deb2381ae32f26e6cebec06aaa2975dc56`. Local upstream probes are
separate from Harbor container Oracle evidence. Historical (before verifier separation) local Harbor container
Oracle: **94/94 passed, 0 exceptions, 2,102 original tests**. Final nop negative
control: **2/2 starters scored 0, 0 exceptions**. An earlier root-privileged
attempt scored 93/94 because root bypassed the read-only-file assertions in task
50; it is retained separately. The final complete regression uses ordinary-user
grading for every task. These results establish reference/verifier execution,
not agent parity. See the accompanying delivery report for raw job paths.

For the verifier-isolation revision, the grading entry point was retested
outside Harbor with pinned Python 3.11.13 and the exact runtime dependencies:
94/94 reference solutions passed (2,102 original tests), and both unchanged
skeleton controls scored zero. At that revision eight adapter regression tests passed,
including missing verifier inputs leaving no reward. Harbor 0.26.0 accepted
the separate-verifier configuration for all 94 generated tasks. A subsequent Docker run with the separate-verifier configuration at
`d3a8fafd17da456a16f2d32ed548d5ff4f6ae98a` (December 20, 2026) completed
**94/94 reference tasks with reward 1.0**, executing 2,102 upstream tests
with zero runtime exceptions or retries in 18m 47s. A separate ClassEval_1
nop control scored zero. See [validation](validation/README.md#december-20-separate-verifier-docker-regression)
for the run details. This establishes reference execution and artifact transfer
with the configured offline verifier, not an adversarial isolation test or model parity.
The prompt and local verification/score scripts were clarified in the later
`ff42637` revision; those changes were checked with 12 local tests rather
than attributed to the earlier Docker run. December 29 hardening and
correctness tests are recorded separately in [validation](validation/README.md).

## Installation / Prerequisites

- Python 3.11+ and uv for task conversion.
- Harbor CLI; authoring run used 0.26.0.
- Docker with Compose and Buildx, or an approved cloud environment, for Harbor.
- Internet access during dependency/image preparation and initial source
  download. Existing checksum-valid local sources work offline.
- Noncommercial-use compliance with upstream data terms.

The converter has no third-party runtime dependencies. The task environment
installs only pinned evaluation dependencies; no GPU or inference stack is
required.

From the adapter directory, run the regression tests with:

```bash
uv run --locked python -m unittest discover -s tests -v
```

The default test run fetches and checksum-verifies the pinned upstream inputs
on first use, then reuses the cache. An existing verified checkout can be
selected with `CLASSEVAL_UPSTREAM`; it is not required.

## Troubleshooting

- Checksum mismatch: obtain the exact pinned upstream commit; do not disable
  checks or silently accept changed upstream data.
- Existing task error: choose an empty output, or use `--overwrite` only for
  the same task set. Extra prior-split tasks require a new output path.
- Oracle failure: read `verifier/details.json` and `unittest.log`; a zero-test
  class is a failure, never a successful solution.
- Docker resolution/build failure: verify the container runtime's DNS and
  outbound access before interpreting benchmark scores. Docker Desktop older
  kernels lacking `CONFIG_NFT_FIB_INET` may not support Harbor's network
  policy; update/use a supported environment rather than disabling isolation.
- Cold-import five-second timeout: preserve the failure and check the exact
  environment; do not silently increase upstream test-class timeout.

## Citation

```bibtex
@misc{du2023classeval,
  title={ClassEval: A Manually-Crafted Benchmark for Evaluating LLMs on Class-level Code Generation},
  author={Xueying Du and Mingwei Liu and Kaixin Wang and Hanlin Wang and Junwei Liu and Yixuan Chen and Jiayi Feng and Chaofeng Sha and Xin Peng and Yiling Lou},
  year={2023},
  eprint={2308.01861},
  archivePrefix={arXiv},
  primaryClass={cs.CL}
}
```

## Authors & Contributions

Adapter: Wenyan LI (GitHub: @anonymousguestme-ctrl).

Original benchmark and task authors: Xueying Du, Mingwei Liu, Kaixin Wang,
Hanlin Wang, Junwei Liu, Yixuan Chen, Jiayi Feng, Chaofeng Sha, Xin Peng and
Yiling Lou. The adapter preserves their attribution in generated task metadata.
