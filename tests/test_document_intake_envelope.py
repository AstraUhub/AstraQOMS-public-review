import hashlib, json, subprocess, sys, tempfile, zipfile
from pathlib import Path
TOOL = Path(__file__).resolve().parents[1] / "packages" / "document-intake" / "document_intake_envelope.py"
def main():
    with tempfile.TemporaryDirectory(prefix="intake-envelope-") as tmp:
        root = Path(tmp); source = root / "sample.txt"; source.write_text("synthetic source\n", encoding="utf-8")
        before = hashlib.sha256(source.read_bytes()).hexdigest(); archive = root / "batch.zip"
        with zipfile.ZipFile(archive, "w") as bundle: bundle.write(source, "batch/sample.txt")
        output = root / "out"
        subprocess.run([sys.executable, str(TOOL), "--source", str(source), "--container", str(archive), "--member", "batch/sample.txt", "--output", str(output), "--purpose", "test", "--review-trigger", "identity"], check=True, capture_output=True, text=True)
        assert hashlib.sha256(source.read_bytes()).hexdigest() == before
        assert len(list(output.glob("*.json"))) == 4
        assert json.loads((output / "INTERAGENT_REVIEW_GATE.json").read_text())["status"] == "review_requested"
    print("PASS: source unchanged; four control artifacts valid")
if __name__ == "__main__": main()
