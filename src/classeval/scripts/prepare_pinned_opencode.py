"""Add the exact historical pinned agent binary to newly generated parity inputs.

No model calls or downloads. Supply the verified official npm binary; the
README documents extraction and verification. Never use on completed jobs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil

from classeval.adapter import PARITY_IDS

VERSION = "1.19.6"
BINARY_SHA256 = "0dc19cfbfaa07fbde5a8b574aab2319e898e2215a138618d7a7bd41ae7dee567"
PREFIX = "COPY --chmod=0755 opencode /usr/local/bin/opencode\n"
TARGET = "COPY solution.py /app/solution.py"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def prepare(root, binary):
    if sha(binary) != BINARY_SHA256:
        raise ValueError("OpenCode binary SHA-256 mismatch")
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (manifest.get("model_inference") is not False
            or manifest.get("agent_version") is not None
            or manifest.get("draft_agent_only_bridge") is not True
            or {row["task_id"] for row in manifest["tasks"]} != PARITY_IDS):
        raise ValueError("Use only a fresh, agent-only parity bridge input")
    sides = ("original", "original-agent-bridge", "harbor")
    # Verify all existing input hashes and destination conditions before modifying.
    planned = []
    for row in manifest["tasks"]:
        name = row["task_id"].lower().replace("_", "-")
        for side in sides:
            task = root / side / name
            for relative, digest in row["agent_input_sha256"].items():
                if sha(task / relative) != digest:
                    raise ValueError(f"Changed input: {side}/{name}/{relative}")
            env = task / "environment"
            text = (env / "Dockerfile").read_text(encoding="utf-8")
            if (env / "opencode").exists() or text.count(TARGET) != 1 or PREFIX in text:
                raise ValueError(f"Not a fresh environment: {side}/{name}")
            planned.append((row, env, text.replace(TARGET, PREFIX + TARGET)))
    for row, env, text in planned:
        destination = env / "opencode"
        try:
            os.link(binary, destination)
        except OSError:
            shutil.copyfile(binary, destination)
        # Docker COPY --chmod sets the executable permission inside the image.
        (env / "Dockerfile").write_text(text, encoding="utf-8")
        row["agent_input_sha256"].update({
            "environment/opencode": sha(destination),
            "environment/Dockerfile": sha(env / "Dockerfile"),
        })
    for row in manifest["tasks"]:
        name = row["task_id"].lower().replace("_", "-")
        for side in sides:
            for relative, digest in row["agent_input_sha256"].items():
                assert sha(root / side / name / relative) == digest
    manifest["agent_version"] = VERSION
    manifest["agent_binary_sha256"] = BINARY_SHA256
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Verified identical OpenCode {VERSION} layer in all three sets of nine agent inputs; no inference.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bridge-dir", type=Path, required=True)
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.bridge_dir, args.binary)


if __name__ == "__main__":
    main()
