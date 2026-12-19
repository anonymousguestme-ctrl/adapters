"""Check generation safety, fidelity and reward behavior with real upstream tasks."""
from __future__ import annotations
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

from classeval.adapter import ClassEvalAdapter, FILES, checked_bytes, get_upstream

ROOT = Path(os.environ["CLASSEVAL_UPSTREAM"]).resolve()
RUNTIME = os.environ.get("CLASSEVAL_RUNTIME",sys.executable)

class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.output=Path(self.temporary.name)/"tasks"

    def generate(self, **kwargs):
        return ClassEvalAdapter(self.output,upstream_dir=ROOT,**kwargs).run()

    def test_fidelity_and_no_reference_or_tests_in_agent_environment(self):
        self.generate(task_ids=["ClassEval_1"])
        row=json.loads((ROOT/"data/ClassEval_data.json").read_text())[1]
        task=self.output/"classeval-1"
        self.assertEqual((task/"environment/solution.py").read_text(),row["skeleton"]+"\n")
        self.assertEqual((task/"tests/test_code.txt").read_text(),row["test"])
        self.assertEqual((task/"solution/solution.py").read_text(),row["solution_code"]+"\n")
        self.assertEqual({p.name for p in (task/"environment").iterdir()},
                         {"Dockerfile","requirements.txt","solution.py","DATA_LICENSE.txt","install_nltk_data.py","nltk_resources.json"})
        config=tomllib.loads((task/"task.toml").read_text())
        self.assertEqual(config["task"]["name"],"fudanselab/classeval-1")
        self.assertTrue(config["task"]["authors"])
        self.assertIn(row["skeleton"],(task/"instruction.md").read_text())

    def test_wrong_task_ids_cannot_write_outside_dataset(self):
        with self.assertRaises(ValueError):
            self.generate(task_ids=["../../escaped"])
        self.assertFalse((self.output.parent/"escaped").exists())

    def test_existing_task_is_preserved_without_overwrite(self):
        self.generate(task_ids=["ClassEval_1"])
        marker=self.output/"classeval-1"/"marker"
        marker.write_text("keep")
        with self.assertRaises(FileExistsError):
            self.generate(task_ids=["ClassEval_1"])
        self.assertEqual(marker.read_text(),"keep")

    def test_upstream_checksum_rejects_corruption(self):
        path=Path(self.temporary.name)/"corrupt"
        path.write_text("corrupt")
        with self.assertRaises(ValueError):
            checked_bytes(path,FILES["data/ClassEval_data.json"])

    def test_verified_excludes_documented_failures(self):
        with self.assertRaises(ValueError):
            self.generate(task_ids=["ClassEval_17"])
        self.generate(task_ids=["ClassEval_17"],split="full")
        self.assertTrue((self.output/"classeval-17"/"task.toml").exists())

    def test_task_names_are_stable_across_generation_order(self):
        first=self.generate(task_ids=["ClassEval_9","ClassEval_1"])
        second=self.generate(task_ids=["ClassEval_1","ClassEval_9"],overwrite=True)
        self.assertEqual(first,second)

    def test_oracle_passes_and_wrong_or_missing_answer_gets_zero(self):
        self.generate(task_ids=["ClassEval_1"])
        task=self.output/"classeval-1"
        wrong=Path(self.temporary.name)/"wrong.py"
        wrong.write_text("class AreaCalculator: pass\n")
        for label,candidate,expected in [
            ("oracle",task/"solution/solution.py",1),
            ("wrong",wrong,0),
            ("missing",Path(self.temporary.name)/"missing.py",0),
        ]:
            output=Path(self.temporary.name)/label
            process=subprocess.run([RUNTIME,str(task/"tests/grade.py"),"--candidate",str(candidate),"--tests-dir",str(task/"tests"),"--output-dir",str(output)],capture_output=True,text=True,timeout=30)
            result=json.loads((output/"details.json").read_text())
            self.assertEqual(result["reward"],expected,(label,process.stderr,result))
            self.assertEqual(process.returncode,0 if expected else 1)

if __name__=="__main__":
    unittest.main()
