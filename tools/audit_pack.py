"""Download, check and redact the audit records of one change request (brief SHOULD item; PLAN.md U3, U4).

    python tools/audit_pack.py <proposal id>                       # profile rl-plan, read-only
    python tools/audit_pack.py <proposal id> --date 2026-12-20 --out audit-pack-x

Reads audit/<date>/<proposal id>/*.json from rl-audit-<account>-eu-north-1 and checks:
  - the hash chain (rl_common/audit.verify): seq from 0 without a gap, each prev_sha256 the SHA-256
    of the body before, one proposal, count on the last record (the outcome);
  - each key names the seq and state inside its record;
  - S3 returns each body with the SHA-256 checksum it was written with, and the body matches it;
  - each object is held by Object Lock in GOVERNANCE mode;
  - each key has exactly one version and no delete marker: nothing was overwritten or removed.

Writes the pack (default audit-pack-<proposal id>/, ignored by git):
  records/<seq>-<state>.json   each record, redacted: the account ID becomes <ACCOUNT_ID>, the
                               approver <approver>, an IAM user name <user>, a role session name
                               <session>; in any text an email address <email>, an access key ID
                               <access-key-id>, a run of 100 or more token characters <long-token>
  summary.md                   the records with the SHA-256 of each original body, and the checks

The redacted records no longer hash to the chain; summary.md keeps the original hashes, so whoever
may read the bucket can compare. Read the pack before copying it to results/approval/: the
approver's reason is free text.

Exit 0 when every check passes, 1 when one fails, 2 when the records cannot be read.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rl_common import audit  # noqa: E402

REGION = "eu-north-1"
KEY = re.compile(r"audit/(?P<date>[0-9]{4}-[0-9]{2}-[0-9]{2})/(?P<id>[A-Za-z0-9_-]{1,80})/(?P<seq>[0-9]{3})-(?P<state>[a-z-]+)\.json")
DATE_PREFIX = re.compile(r"audit/([0-9]{4}-[0-9]{2}-[0-9]{2})/")
MAX_RECORDS = 100
MAX_BYTES = 256 * 1024


class ReadError(Exception):
    """The records could not be read completely."""


@dataclass
class Record:
    key: str
    body: bytes
    sha256: str
    retention: str
    problems: list[str] = field(default_factory=list)


def _code(error: Exception) -> str:
    return str(getattr(error, "response", {}).get("Error", {}).get("Code", type(error).__name__))


def _list(s3, **kwargs) -> list[dict]:
    """Every page of list_objects_v2."""
    pages = []
    while True:
        page = s3.list_objects_v2(**kwargs)
        pages.append(page)
        if not page.get("IsTruncated"):
            return pages
        kwargs["ContinuationToken"] = page["NextContinuationToken"]


def find_keys(s3, bucket: str, account: str, proposal_id: str, date: str | None) -> list[str]:
    """The record keys of one proposal, in seq order; the newest date with records wins."""
    if date is None:
        pages = _list(s3, Bucket=bucket, Prefix="audit/", Delimiter="/", ExpectedBucketOwner=account)
        prefixes = [p["Prefix"] for page in pages for p in page.get("CommonPrefixes", [])]
        dates = sorted({m.group(1) for p in prefixes if (m := DATE_PREFIX.fullmatch(p))}, reverse=True)
    else:
        dates = [date]
    for day in dates:
        pages = _list(s3, Bucket=bucket, Prefix=f"audit/{day}/{proposal_id}/", ExpectedBucketOwner=account)
        keys = sorted(o["Key"] for page in pages for o in page.get("Contents", []))
        if keys:
            if len(keys) > MAX_RECORDS:
                raise ReadError(f"{len(keys)} records, more than {MAX_RECORDS}")
            return keys
    return []


def read_record(s3, bucket: str, account: str, key: str) -> Record:
    problems = []
    response = s3.get_object(Bucket=bucket, Key=key, ExpectedBucketOwner=account, ChecksumMode="ENABLED")
    body = response["Body"].read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ReadError(f"{key}: larger than {MAX_BYTES} bytes")
    digest = hashlib.sha256(body).digest()
    stored = response.get("ChecksumSHA256")
    if stored is None:
        problems.append(f"{key}: S3 returned no SHA-256 checksum (written without ChecksumAlgorithm SHA256)")
    elif stored != base64.b64encode(digest).decode("ascii"):
        problems.append(f"{key}: the body does not match the SHA-256 checksum S3 stored")

    try:
        retention = s3.get_object_retention(Bucket=bucket, Key=key, ExpectedBucketOwner=account)["Retention"]
        mode, until = retention.get("Mode"), retention.get("RetainUntilDate")
        held = f"{mode} until {until.isoformat() if hasattr(until, 'isoformat') else until}"
        if mode != "GOVERNANCE":
            problems.append(f"{key}: Object Lock mode {mode}, expected GOVERNANCE")
    except Exception as error:  # noqa: BLE001 - no retention is a finding, not a crash
        if _code(error) != "NoSuchObjectLockConfiguration":
            raise
        held = "none"
        problems.append(f"{key}: no Object Lock retention")
    return Record(key, body, digest.hex(), held, problems)


def version_problems(s3, bucket: str, account: str, prefix: str, keys: list[str]) -> list[str]:
    """One version per key and no delete marker under the proposal's prefix."""
    found = []
    versions: dict[str, int] = {}
    kwargs = {"Bucket": bucket, "Prefix": prefix, "ExpectedBucketOwner": account}
    while True:
        page = s3.list_object_versions(**kwargs)
        for v in page.get("Versions", []):
            versions[v["Key"]] = versions.get(v["Key"], 0) + 1
        for marker in page.get("DeleteMarkers", []):
            found.append(f"{marker['Key']}: delete marker (a record was removed)")
        if not page.get("IsTruncated"):
            break
        kwargs.update(KeyMarker=page.get("NextKeyMarker"), VersionIdMarker=page.get("NextVersionIdMarker"))
    for key, count in sorted(versions.items()):
        if count != 1:
            found.append(f"{key}: {count} versions (a record was overwritten)")
        if key not in keys:
            found.append(f"{key}: a version without a current object")
    return found


def key_problems(records: list[Record], proposal_id: str) -> list[str]:
    found = []
    for record in records:
        match = KEY.fullmatch(record.key)
        if not match or match.group("id") != proposal_id:
            found.append(f"{record.key}: not a record key of {proposal_id}")
            continue
        try:
            document = json.loads(record.body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue  # audit.verify reports it
        if (document.get("seq"), document.get("state")) != (int(match.group("seq")), match.group("state")):
            found.append(f"{record.key}: the key does not match seq {document.get('seq')} and state {document.get('state')!r}")
    last = KEY.fullmatch(records[-1].key) if records else None
    if last and last.group("state") != "outcome":
        found.insert(0, f"the last record is {last.group('state')!r}, not the outcome")
    return found


def redact(body: bytes, account: str) -> str:
    """A record for a public repository: no account ID, no approver identity, no IAM user name."""
    document = json.loads(body)

    def walk(node: object) -> object:
        if isinstance(node, dict):
            return {k: ("<approver>" if k == "approver" else walk(v)) for k, v in node.items()}
        if isinstance(node, list):
            return [walk(v) for v in node]
        if isinstance(node, str):
            node = re.sub(r":user/[A-Za-z0-9+=,.@_/-]+", ":user/<user>", node)
            node = re.sub(r"(assumed-role/[A-Za-z0-9+=,.@_-]+)/[A-Za-z0-9+=,.@_-]+", r"\1/<session>", node)
            # Free text (the approver's reason, command output) is reviewed by hand; these are the
            # shapes that must never reach the public repository even if the review misses them.
            node = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", "<email>", node)
            node = re.sub(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b", "<access-key-id>", node)
            node = re.sub(r"[A-Za-z0-9+/=_.-]{100,}", "<long-token>", node)
            return node.replace(account, "<ACCOUNT_ID>")
        return node

    text = json.dumps(walk(document), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if account in text:
        raise ReadError("the account ID survived redaction")
    return text


def summary(proposal_id: str, records: list[Record], problems: list[str]) -> str:
    lines = [
        f"# Audit pack: {proposal_id}",
        "",
        "SHA-256 is of the original body in the bucket; the files in records/ are redacted and do not hash to it.",
        "",
        "| seq | state | time | SHA-256 of the stored body | Object Lock |",
        "|---|---|---|---|---|",
    ]
    for record in records:
        try:
            document = json.loads(record.body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            document = {}
        lines.append(f"| {document.get('seq', '?')} | {document.get('state', '?')} | {document.get('time', '?')} | `{record.sha256}` | {record.retention} |")
    lines += ["", "## Checks", ""]
    lines += [f"- FAIL {p}" for p in problems] or ["- ok: hash chain, keys, checksums, Object Lock, one version per key"]
    return "\n".join(lines) + "\n"


def build(s3, account: str, proposal_id: str, date: str | None, out_dir: Path, out=print) -> int:
    if audit.safe_id(proposal_id) != proposal_id:
        out("the proposal ID has characters a record key cannot have")
        return 2
    bucket = f"rl-audit-{account}-{REGION}"
    try:
        keys = find_keys(s3, bucket, account, proposal_id, date)
        if not keys:
            out(f"no audit records for {proposal_id}")
            return 2
        records = [read_record(s3, bucket, account, key) for key in keys]
        prefix = keys[0].rsplit("/", 1)[0] + "/"
        problems = audit.verify([r.body for r in records])
        problems += key_problems(records, proposal_id)
        problems += [p for r in records for p in r.problems]
        problems += version_problems(s3, bucket, account, prefix, keys)
        redacted = [(Path(r.key).name, redact(r.body, account)) for r in records]
    except ReadError as error:
        out(f"cannot build the pack: {error}")
        return 2
    except Exception as error:  # noqa: BLE001 - AWS refused a call: the pack would be incomplete
        out(f"cannot read the records: {_code(error)}")
        return 2

    (out_dir / "records").mkdir(parents=True, exist_ok=True)
    for name, text in redacted:
        (out_dir / "records" / name).write_text(text, encoding="utf-8", newline="\n")
    (out_dir / "summary.md").write_text(summary(proposal_id, records, problems), encoding="utf-8", newline="\n")
    for problem in problems:
        out(f"FAIL {problem}")
    out(f"{len(records)} records -> {out_dir}")
    return 1 if problems else 0


def main(argv: list[str] | None = None, connect=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("proposal_id")
    parser.add_argument("--date", help="the start date in the key, YYYY-MM-DD; default: search the dates in the bucket")
    parser.add_argument("--out", type=Path, help="default: audit-pack-<proposal id>")
    parser.add_argument("--profile", default="rl-plan")
    args = parser.parse_args(argv)
    if args.date is not None and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", args.date):
        parser.error("--date must be YYYY-MM-DD")

    if connect is None:
        import boto3

        def connect(profile: str):
            session = boto3.Session(profile_name=profile, region_name=REGION)
            return session.client("s3"), session.client("sts").get_caller_identity()["Account"]

    s3, account = connect(args.profile)
    return build(s3, account, args.proposal_id, args.date, args.out or Path(f"audit-pack-{args.proposal_id}"))


if __name__ == "__main__":
    sys.exit(main())
