import hashlib, json, unittest
from unittest.mock import patch
import inspection_semantics as subject
TERM_ID = "00000000-0000-4000-8000-000000000001"; REVISION_ID = "00000000-0000-4000-8000-000000000002"
PERSPECTIVES = ["P1", "P2", "P3", "P4"]
def rows():
    out=[]
    for position, code in enumerate(PERSPECTIVES, 1):
        text=f"Synthetic definition {code}"
        out.append({"term_id":TERM_ID,"term_code":"TERM_SAMPLE","context_code":"CONTEXT_SAMPLE","revision_id":REVISION_ID,"version_label":"0.1","source_sha256":"a"*64,"perspective_id":f"p-{position}","definition_id":f"d-{position}","definition_version_id":f"v-{position}","perspective_code":code,"perspective":code,"level":"fixture","definition_text":text,"text_sha256":hashlib.sha256(text.encode()).hexdigest(),"qualification":"fixture","coverage":["fixture"],"position":position})
    return out
class ReaderTest(unittest.TestCase):
    @patch.object(subject.subprocess, "run")
    def test_reads_four_hashed_perspectives_without_running_real_psql(self, run):
        run.return_value.returncode=0; run.return_value.stdout=json.dumps(rows())
        result=subject.load_term(database="semantic_catalog", schema="semantic", term_code="TERM_SAMPLE", context="CONTEXT_SAMPLE", expected_perspectives=PERSPECTIVES)
        self.assertEqual(result.revision_id, REVISION_ID); self.assertEqual([d.code for d in result.definitions], PERSPECTIVES)
        self.assertIn("psql", run.call_args.args[0]); self.assertIn("READ ONLY", run.call_args.kwargs["input"]); self.assertNotIn("INSERT", run.call_args.kwargs["input"])
    @patch.object(subject.subprocess, "run")
    def test_rejects_incomplete_perspectives(self, run):
        run.return_value.returncode=0; run.return_value.stdout=json.dumps(rows()[:3])
        with self.assertRaises(ValueError): subject.load_term(database="semantic_catalog", schema="semantic", term_code="TERM_SAMPLE", context="CONTEXT_SAMPLE", expected_perspectives=PERSPECTIVES)
if __name__ == "__main__": unittest.main()
