"""Create independently staged original and Harbor inputs; no model calls."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil

from classeval.adapter import AUTHORS, ClassEvalAdapter, PARITY_IDS, REVISION, get_upstream


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream-dir", type=Path)
    parser.add_argument("--output", type=Path, required=True,
                        help="New directory; never overwrites prior results")
    parser.add_argument("--agent-only-bridge", action="store_true",
                        help="Draft Scenario 2 launcher using Harbor solely to run the same agent; "
                             "requires maintainer approval before any model calls")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    upstream = get_upstream(args.upstream_dir)
    template = Path(__file__).resolve().parents[1] / "src/classeval/task-template"
    harbor = output / "harbor"
    original = output / "original"
    ClassEvalAdapter(harbor, upstream_dir=upstream, split="parity").run()
    rows = json.loads((upstream / "data/ClassEval_data.json").read_text(encoding="utf-8"))

    records = []
    for row in sorted(rows, key=lambda r: int(r["task_id"].split("_")[-1])):
        if row["task_id"] not in PARITY_IDS:
            continue
        name = row["task_id"].lower().replace("_", "-")
        destination = original / name
        destination.mkdir(parents=True)
        # Independent upstream staging; no Harbor task generation, hidden
        # tests, references, grader, upstream benchmark metadata or scores in
        # the original agent workspace.
        shutil.copytree(template / "environment", destination / "environment")
        (destination / "environment/solution.py").write_text(row["skeleton"] + "\n", encoding="utf-8")
        instruction = ((template / "instruction.md").read_text(encoding="utf-8")
                       .replace("{{class_name}}", row["class_name"])
                       .replace("{{skeleton}}", row["skeleton"]))
        (destination / "instruction.md").write_text(instruction, encoding="utf-8")

        paths = ["instruction.md"] + [
            str(p.relative_to(destination)) for p in sorted((destination / "environment").rglob("*")) if p.is_file()
        ]
        agent_hashes = {}
        for relative in paths:
            a, b = digest(destination / relative), digest(harbor / name / relative)
            if a != b:
                raise ValueError(f"Original/Harbor agent input mismatch: {name}/{relative}")
            agent_hashes[relative] = a
        if args.agent_only_bridge:
            bridge = output / "original-agent-bridge" / name
            shutil.copytree(destination, bridge)
            config = ((template / "task.toml").read_text(encoding="utf-8")
                      .replace("{{task_name}}", f"fudanselab/{name}")
                      .replace("{{authors}}", ", ".join("{ name = " + json.dumps(a) + " }" for a in AUTHORS)))
            (bridge / "task.toml").write_text(config, encoding="utf-8")
            # No verifier/tests/reference is included; use --disable-verification
            # and collect the independent solution artifact, then score from
            # authentic upstream JSON, not a generated Harbor task.
        records.append({"task_id": row["task_id"], "agent_input_sha256": agent_hashes})
    if {r["task_id"] for r in records} != PARITY_IDS:
        raise RuntimeError("Incomplete original or Harbor task set")
    manifest = {
        "kind": "draft-parity-input-preflight",
        "upstream_revision": REVISION,
        "model_inference": False,
        "planned_runs_per_side": 3,
        "planned_attempts": len(records) * 6,
        "agent_version": None,
        "model_id": None,
        "provider_base_url": "https://app.ppapi.ai/v1",
        "maintainer_approval": False,
        "draft_agent_only_bridge": args.agent_only_bridge,
        "task_count": len(records),
        "tasks": records,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k != "tasks"}))


if __name__ == "__main__":
    main()
