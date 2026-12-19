"""Use unmodified upstream ClassEval preprocessing, tests and success criteria."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import traceback


def grade(candidate: Path, tests_dir: Path, output_dir: Path) -> dict:
    candidate = candidate.resolve()
    tests_dir = tests_dir.resolve()
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "reward.txt").write_text("0\n")
    result = {"reward": 0, "test_classes": {}, "kind": "ClassEval class-level pass@1"}
    try:
        sys.path.insert(0, str(tests_dir / "upstream"))
        import test_pipeline
        test_pipeline.PathUtil.log_output_data = staticmethod(lambda *_: str(output_dir / "unittest.log"))
        row = json.loads((tests_dir / "task_data.json").read_text())
        auto = test_pipeline.AutoTest.__new__(test_pipeline.AutoTest)
        code = auto.extract_code(candidate.read_text(), "candidate")
        code = auto.add_static_statement(code)
        code = "\n".join(row["import_statement"]) + "\n" + code
        with tempfile.TemporaryDirectory(prefix="classeval-verifier-") as temporary:
            work = Path(temporary)
            previous = Path.cwd()
            sys.path.insert(0, str(work))
            try:
                os.chdir(work)
                auto.gen_py_file("classeval_candidate", [code], (tests_dir / "test_code.txt").read_text())
                classes = auto.test(1, "classeval_candidate", row["test_classes"], "candidate")["classeval_candidate_0"]
                result["test_classes"] = classes
                result["reward"] = int(bool(classes) and all(auto.get_test_answer(v) == "success" for v in classes.values()))
                result["tests_run"] = sum(v["testsRun"] for v in classes.values())
            finally:
                os.chdir(previous)
                sys.path.remove(str(work))
                sys.modules.pop("classeval_candidate_0", None)
    except Exception:
        result["error"] = traceback.format_exc()
    (output_dir / "details.json").write_text(json.dumps(result, indent=2))
    (output_dir / "reward.txt").write_text(f"{result['reward']}\n")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--tests-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = grade(args.candidate, args.tests_dir, args.output_dir)
    print(json.dumps(result))
    raise SystemExit(0 if result["reward"] == 1 else 1)


if __name__ == "__main__":
    main()
