#!/usr/bin/env python3
"""Create a local, read-only documentary intake envelope.

The source file is never changed and no database is contacted. Four JSON control
artifacts are written only to a new output directory selected by the caller.
"""
from __future__ import annotations
import argparse, hashlib, json, mimetypes, os, zipfile
from datetime import datetime, timezone
from pathlib import Path

PROCEDURE = "DOCUMENT-INTAKE-ENVELOPE"
VERSION = "0.1"

def digest(path: Path) -> tuple[str, int]:
    h = hashlib.sha256(); size = 0
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            h.update(chunk); size += len(chunk)
    return h.hexdigest(), size

def write_json_new(path: Path, data: dict) -> str:
    encoded = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    with path.open("xb") as handle:
        handle.write(encoded); handle.flush(); os.fsync(handle.fileno())
    return hashlib.sha256(encoded).hexdigest()

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--purpose", required=True)
    parser.add_argument("--case", default="unassigned")
    parser.add_argument("--channel", default="not_declared")
    parser.add_argument("--cutoff", default=None)
    parser.add_argument("--container", type=Path)
    parser.add_argument("--member")
    parser.add_argument("--review-trigger", action="append", default=[])
    args = parser.parse_args()
    if not args.source.is_file(): parser.error("--source must be an existing regular file")
    if args.output.exists(): parser.error("--output must not already exist")
    if bool(args.container) != bool(args.member): parser.error("--container and --member must be given together")
    if args.container and not args.container.is_file(): parser.error("--container must be an existing regular file")
    source_sha, source_bytes = digest(args.source)
    source = {"original_name": args.source.name, "source_ref": str(args.source.resolve()), "sha256": source_sha,
              "bytes": source_bytes, "format": mimetypes.guess_type(args.source.name)[0] or "application/octet-stream",
              "preservation": "read_only_reference; source bytes not copied or changed by this tool"}
    container = None
    if args.container:
        container_sha, container_bytes = digest(args.container)
        with zipfile.ZipFile(args.container) as archive:
            try: info = archive.getinfo(args.member)
            except KeyError: parser.error("--member is not present in --container")
            member_bytes = archive.read(info)
        member_sha = hashlib.sha256(member_bytes).hexdigest()
        if member_sha != source_sha: parser.error("source SHA-256 does not equal the declared container member")
        container = {"original_name": args.container.name, "source_ref": str(args.container.resolve()), "sha256": container_sha,
                     "bytes": container_bytes, "member_path": args.member, "member_sha256": member_sha,
                     "member_bytes": len(member_bytes), "identity_relation": "container_has_member"}
    common = {"procedure_id": PROCEDURE, "procedure_version": VERSION, "generated_at": datetime.now(timezone.utc).isoformat(),
              "case": args.case, "purpose": args.purpose, "channel": args.channel, "cutoff": args.cutoff or "not_declared",
              "source": source, "container": container}
    review_state = "review_requested" if args.review_trigger else "not_requested"
    args.output.mkdir(parents=True)
    records = [
      ("INTAKE_MANIFEST.json", {**common, "artifact_type": "document_intake_manifest", "status": "custodied_local_reference"}),
      ("INTAKE_RECEIPT.json", {**common, "artifact_type": "document_intake_receipt", "status": "received_for_custody"}),
      ("DOCUMENTARY_MENTION_LEDGER.json", {**common, "artifact_type": "documentary_mention_ledger", "status": "empty_for_review", "entries": []}),
      ("INTERAGENT_REVIEW_GATE.json", {**common, "artifact_type": "interagent_review_gate", "status": review_state, "triggers": args.review_trigger}),
    ]
    files = {name: write_json_new(args.output / name, obj) for name, obj in records}
    print(json.dumps({"output": str(args.output), "source_sha256": source_sha, "files": files}, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
