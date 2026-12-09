"""Read a version-pinned terminology set through a caller-selected local psql connection.

The reader only sends a repeatable-read, read-only query. It does not store a
connection string, credentials, database name, or domain-specific vocabulary.
"""
from dataclasses import asdict, dataclass
import hashlib, json, subprocess
from uuid import UUID

@dataclass(frozen=True)
class PerspectiveDefinition:
    perspective_id: str; definition_id: str; definition_version_id: str
    code: str; label: str; level: str; text: str; text_sha256: str
    qualification: str; coverage: tuple[str, ...]

@dataclass(frozen=True)
class TerminologySet:
    term_id: str; term_code: str; context: str; revision_id: str; version: str
    source_sha256: str; definitions: tuple[PerspectiveDefinition, ...]
    def to_dict(self): return asdict(self)

def _literal(value):
    if not isinstance(value, str) or not value or len(value) > 256 or any(ord(c) < 32 for c in value):
        raise ValueError("Invalid lookup value")
    return "'" + value.replace("'", "''") + "'"

def load_term(*, database, schema, term_code=None, term_id=None, context, revision_id=None, expected_perspectives):
    if not isinstance(database, str) or not database.strip(): raise ValueError("A database name is required")
    if not isinstance(schema, str) or not schema.replace('_', '').isalnum(): raise ValueError("Invalid schema")
    if (term_code is None) == (term_id is None): raise ValueError("Supply exactly one term code or term ID")
    expected = tuple(expected_perspectives)
    if len(expected) != 4 or len(set(expected)) != 4: raise ValueError("Supply exactly four distinct expected perspectives")
    identity = "v.term_id=" + _literal(str(UUID(term_id))) if term_id else "v.term_code=" + _literal(term_code)
    revision = "v.revision_id=" + _literal(str(UUID(revision_id))) if revision_id else "v.is_current=true"
    sql = ("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL statement_timeout='5s'; "
           "SELECT coalesce(json_agg(v ORDER BY v.position),'[]') FROM " + schema + ".v_definition_versions v WHERE " +
           identity + " AND v.context_code=" + _literal(context) + " AND " + revision + ";COMMIT;")
    result = subprocess.run(["psql", "-X", "-qAt", "-d", database, "-v", "ON_ERROR_STOP=1"], input=sql, text=True, capture_output=True, timeout=10)
    if result.returncode: raise RuntimeError("Terminology query failed")
    rows = json.loads(result.stdout)
    if len(rows) != 4 or [r["perspective_code"] for r in rows] != list(expected): raise ValueError("Incomplete or unexpected perspective set")
    first = rows[0]
    if any(r["revision_id"] != first["revision_id"] or r["term_id"] != first["term_id"] for r in rows): raise ValueError("Mixed definition revisions")
    definitions = []
    for row in rows:
        if hashlib.sha256(row["definition_text"].encode()).hexdigest() != row["text_sha256"]: raise ValueError("Definition integrity mismatch")
        definitions.append(PerspectiveDefinition(row["perspective_id"], row["definition_id"], row["definition_version_id"], row["perspective_code"], row["perspective"], row["level"], row["definition_text"], row["text_sha256"], row["qualification"], tuple(row.get("coverage", []))))
    return TerminologySet(first["term_id"], first["term_code"], first["context_code"], first["revision_id"], first["version_label"], first["source_sha256"], tuple(definitions))
