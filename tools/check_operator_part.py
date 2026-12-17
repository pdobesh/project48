"""Check the Brief 8 part of the rl-operator policy before the role is in this tree.

`rl-operator` is created by Brief 3 and taken over into bootstrap/ by Brief 7 (decision D8 there), so
this repository cannot define it yet (one state per role). The Brief 8 statements wait in
bootstrap/policies/pending/rl-operator-brief8.json.tftpl. This tool renders that file for account
111122223333 and tests it together with a SYNTHETIC policy that stands in for the grants Brief 3
gives the role. Nothing here touches the real role.

Two scenarios, each a list of (action, resource, context, expected decision):
  brief3     the part plus the synthetic Brief 3 grants (rl-drill, rl-evidence, rl-sync, the tagged node).
  overbroad  the same plus allows that are far too wide on purpose (`ssm:SendCommand` on `document/rl-*`,
             `ssm:*`, `states:*`, `s3:*` on every resource). The explicit denies of the part must still
             win; the sanity cases prove the wide allows really are effective.

Decisions come from iam:SimulateCustomPolicy (read-only; the lab's reader profile is enough), or with
--offline from a small evaluator in this file (explicit deny beats allow beats implicit deny; no AWS).
The part is also run through Access Analyzer ValidatePolicy unless --no-validate.

    python tools/check_operator_part.py                    # profile "default"
    python tools/check_operator_part.py --offline
    python tools/check_operator_part.py --profile other

Exit code 1 if a static rule, a validation finding or a case fails. No account ID is read or printed:
every ARN is built for 111122223333.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
PART = ROOT / "bootstrap" / "policies" / "pending" / "rl-operator-brief8.json.tftpl"

A = "111122223333"
R = "eu-north-1"
TAG = "aws-reliability-lab"

# The placeholders of bootstrap/roles.tf (local.template_vars), rendered for the test account.
TEMPLATE_VARS = {
    "partition": "aws",
    "region": R,
    "account_id": A,
    "model_id": "amazon.nova-lite-v1:0",
    "project_tag": TAG,
    "state_bucket": f"tfstate-{A}-{R}",
    "state_prefix": "project46",
    "evidence_bucket": f"rl-evidence-{A}-{R}",
    "approval_state_key": "project48/infra-approval",
    "state_machine": "rl-approval",
    "proposal_table": "rl-proposals",
    "audit_bucket": f"rl-audit-{A}-{R}",
    "approval_topic": "rl-approval-waiting",
    "agent_runtime": "rl_agent",
    "agent_state": "project47/infra-agent/terraform.tfstate",
    "plans_prefix": "project47/plans",
    "artifacts_bucket": f"rl-artifacts-{A}-{R}",
}

# Sids of Brief 3's operator policy (project43, infra/bootstrap/operator.tf): the part must not reuse one.
BRIEF3_SIDS = {"SendRlDocuments", "SendToProjectNode", "ReadResults", "DenyOtherDocuments", "DenySessionsAndDocumentChanges"}

# What the part must deny, and where.
RUNBOOK_ACTIONS = [
    "ssm:SendCommand", "ssm:CreateDocument", "ssm:UpdateDocument", "ssm:UpdateDocumentDefaultVersion",
    "ssm:UpdateDocumentMetadata", "ssm:ModifyDocumentPermission", "ssm:DeleteDocument",
    "ssm:CreateAssociation", "ssm:CreateAssociationBatch",
]
# A State Manager association runs a document on a schedule: a second way to run rl-runbook without the
# state machine. UpdateAssociation has the resource type association, not document.
ASSOCIATION_ACTIONS = ["ssm:UpdateAssociation"]
STATE_MACHINE_ACTIONS = ["states:StartExecution", "states:StopExecution", "states:UpdateStateMachine", "states:DeleteStateMachine"]
TASK_ACTIONS = ["states:SendTaskSuccess", "states:SendTaskFailure"]
AUDIT_OBJECT_ACTIONS = [
    "s3:PutObject", "s3:DeleteObject", "s3:DeleteObjectVersion", "s3:BypassGovernanceRetention",
    "s3:PutObjectRetention", "s3:PutObjectLegalHold",
]
AUDIT_BUCKET_ACTIONS = ["s3:PutBucketObjectLockConfiguration", "s3:PutBucketPolicy", "s3:DeleteBucketPolicy", "s3:DeleteBucket"]
AUDIT_ACTIONS = AUDIT_OBJECT_ACTIONS + AUDIT_BUCKET_ACTIONS

DOC = f"arn:aws:ssm:{R}:{A}:document/"
RUNBOOK = DOC + "rl-runbook"
ASSOCIATION = f"arn:aws:ssm:{R}:{A}:association/"
ASSOCIATION_ANY = ASSOCIATION + "*"
INSTANCE_ANY = f"arn:aws:ec2:{R}:{A}:instance/*"
INSTANCE = f"arn:aws:ec2:{R}:{A}:instance/i-0123456789abcdef0"
MACHINE = f"arn:aws:states:{R}:{A}:stateMachine:rl-approval"
EXECUTIONS = f"arn:aws:states:{R}:{A}:execution:rl-approval:*"
EXECUTION = f"arn:aws:states:{R}:{A}:execution:rl-approval:live-0123abcd"
AUDIT_BUCKET = f"arn:aws:s3:::rl-audit-{A}-{R}"
AUDIT_OBJECT = f"{AUDIT_BUCKET}/audit/2026-12-20/live-x/000-received.json"


def ctx(**kv: str) -> list[dict]:
    return [{"ContextKeyName": k, "ContextKeyValues": [v], "ContextKeyType": "string"} for k, v in kv.items()]


IN_REGION = ctx(**{"aws:RequestedRegion": R})
LAB_INSTANCE = ctx(**{"ssm:resourceTag/Project": TAG})
OTHER_INSTANCE = ctx(**{"ssm:resourceTag/Project": "something-else"})

# --- the synthetic stand-in for Brief 3 ---------------------------------------------------------

BRIEF3_STAND_IN = {
    "Version": "2012-10-17",
    "Statement": [
        {"Sid": "SendRlDocuments", "Effect": "Allow", "Action": "ssm:SendCommand",
         "Resource": [DOC + "rl-drill", DOC + "rl-evidence", DOC + "rl-sync"]},
        {"Sid": "SendToProjectNode", "Effect": "Allow", "Action": "ssm:SendCommand",
         "Resource": INSTANCE_ANY,
         "Condition": {"StringEquals": {"ssm:resourceTag/Project": TAG}}},
    ],
}

# Far too wide, on purpose: the explicit denies of the part have to beat all of it.
OVERBROAD = {
    "Version": "2012-10-17",
    "Statement": [
        {"Sid": "AllRlDocuments", "Effect": "Allow", "Action": "ssm:SendCommand", "Resource": DOC + "rl-*"},
        {"Sid": "EverythingInThreeServices", "Effect": "Allow", "Action": ["ssm:*", "states:*", "s3:*"], "Resource": "*"},
    ],
}

# --- cases: (action, resource, context, expected) -----------------------------------------------

ALLOWED_BY_NAME = [
    ("ssm:SendCommand", DOC + "rl-drill", [], "allowed"),
    ("ssm:SendCommand", DOC + "rl-evidence", [], "allowed"),
    ("ssm:SendCommand", DOC + "rl-sync", [], "allowed"),  # Brief 3's grant, not part of Brief 8
    ("ssm:SendCommand", INSTANCE, LAB_INSTANCE, "allowed"),
]

EXPLICIT_DENIES = (
    [(a, RUNBOOK, [], "explicitDeny") for a in RUNBOOK_ACTIONS]
    + [(a, ASSOCIATION + "0123abcd-0123-0123-0123-0123456789ab", [], "explicitDeny") for a in ASSOCIATION_ACTIONS]
    + [(a, MACHINE, [], "explicitDeny") for a in ("states:StartExecution", "states:UpdateStateMachine", "states:DeleteStateMachine")]
    + [("states:StopExecution", EXECUTION, [], "explicitDeny")]
    + [(a, "*", IN_REGION, "explicitDeny") for a in TASK_ACTIONS]
    + [(a, AUDIT_OBJECT, [], "explicitDeny") for a in AUDIT_OBJECT_ACTIONS]
    + [(a, AUDIT_BUCKET, [], "explicitDeny") for a in AUDIT_BUCKET_ACTIONS]
)

CASES: dict[str, list[tuple[str, str, list[dict], str]]] = {
    "brief3": ALLOWED_BY_NAME + [
        ("ssm:SendCommand", f"arn:aws:ssm:{R}::document/AWS-RunShellScript", [], "implicitDeny"),
        ("ssm:SendCommand", DOC + "rl-other", [], "implicitDeny"),
        ("ssm:SendCommand", INSTANCE, OTHER_INSTANCE, "implicitDeny"),
        ("ssm:SendCommand", INSTANCE, [], "implicitDeny"),
        ("states:DescribeStateMachine", MACHINE, [], "implicitDeny"),
    ] + EXPLICIT_DENIES,
    "overbroad": ALLOWED_BY_NAME + [
        # Sanity: the wide allows are real, so the denies below are what stops these requests.
        ("ssm:SendCommand", f"arn:aws:ssm:{R}::document/AWS-RunShellScript", [], "allowed"),
        ("ssm:SendCommand", DOC + "rl-other", [], "allowed"),
        ("ssm:SendCommand", INSTANCE, OTHER_INSTANCE, "allowed"),
        ("states:DescribeStateMachine", MACHINE, [], "allowed"),
        ("s3:GetObject", AUDIT_OBJECT, ctx(**{"s3:ResourceAccount": A}), "allowed"),
    ] + EXPLICIT_DENIES,
}

# --- rendering and static rules -----------------------------------------------------------------

_PLACEHOLDER = re.compile(r"\$\$\{|\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def render(text: str, variables: dict[str, str] | None = None) -> str:
    """The `${name}` substitution of templatefile for scalar variables; `$${` is a literal `${`."""
    variables = TEMPLATE_VARS if variables is None else variables

    def one(match: re.Match) -> str:
        if match.group(1) is None:
            return "${"
        if match.group(1) not in variables:
            raise ValueError(f"template uses ${{{match.group(1)}}}, which local.template_vars does not define")
        return variables[match.group(1)]

    return _PLACEHOLDER.sub(one, text)


def load_part(path: Path = PART) -> dict:
    """The rendered part as a policy document ({"Version", "Statement"})."""
    part = json.loads(render(path.read_text(encoding="utf-8")))
    if set(part) != {"Statement"} or not isinstance(part["Statement"], list):
        raise ValueError("the part is an object with one key, Statement, holding a list")
    return {"Version": "2012-10-17", "Statement": part["Statement"]}


def _list(value) -> list:
    return value if isinstance(value, list) else [value]


def static_findings(document: dict) -> list[str]:
    """Rules that hold whatever the simulator says."""
    problems: list[str] = []
    statements = document["Statement"]
    sids = [s.get("Sid") for s in statements]
    if len(set(sids)) != len(sids) or None in sids:
        problems.append("every statement needs its own Sid")
    problems += [f"Sid {sid} is also a Sid of Brief 3's operator policy" for sid in sids if sid in BRIEF3_SIDS]
    denied: dict[str, set[str]] = {}
    for s in statements:
        sid = s.get("Sid")
        extra = set(s) - {"Sid", "Effect", "Action", "Resource", "Condition"}
        if extra:
            problems.append(f"{sid}: keys {sorted(extra)} are not allowed (no NotAction, NotResource, Principal)")
        actions, resources = _list(s.get("Action", [])), _list(s.get("Resource", []))
        problems += [f"{sid}: wildcard in action {a}" for a in actions if "*" in a or "?" in a]
        if "*" in resources and s.get("Condition", {}).get("StringEquals", {}).get("aws:RequestedRegion") != R:
            problems.append(f"{sid}: Resource \"*\" without the region condition")
        if s.get("Effect") == "Allow":
            if actions != ["ssm:SendCommand"]:
                problems.append(f"{sid}: an Allow in this part may only be ssm:SendCommand")
            for r in resources:
                if r not in (DOC + "rl-drill", DOC + "rl-evidence", INSTANCE_ANY):
                    problems.append(f"{sid}: Allow on {r}: only rl-drill, rl-evidence and the tagged instances")
            if INSTANCE_ANY in resources and s.get("Condition") != {"StringEquals": {"ssm:resourceTag/Project": TAG}}:
                problems.append(f"{sid}: the instance statement needs the tag condition")
        elif s.get("Effect") == "Deny":
            for a in actions:
                denied.setdefault(a, set()).update(resources)
        else:
            problems.append(f"{sid}: Effect must be Allow or Deny")
    for a in RUNBOOK_ACTIONS:
        if RUNBOOK not in denied.get(a, set()):
            problems.append(f"no Deny of {a} on rl-runbook")
    for a in ASSOCIATION_ACTIONS:
        if ASSOCIATION_ANY not in denied.get(a, set()):
            problems.append(f"no Deny of {a} on any association")
    for a in STATE_MACHINE_ACTIONS:
        if not {MACHINE, EXECUTIONS} & denied.get(a, set()):
            problems.append(f"no Deny of {a} on the state machine rl-approval")
    for a in TASK_ACTIONS:
        if "*" not in denied.get(a, set()):
            problems.append(f"no Deny of {a}")
    for a in AUDIT_ACTIONS:
        if not {AUDIT_BUCKET, AUDIT_BUCKET + "/*"} <= denied.get(a, set()):
            problems.append(f"no Deny of {a} on the audit bucket and its objects")
    return problems


# --- offline evaluation (explicit deny beats allow beats implicit deny) --------------------------


def _glob(pattern: str, value: str, ignore_case: bool = False) -> bool:
    regex = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern)
    return re.fullmatch(regex, value, re.IGNORECASE if ignore_case else 0) is not None


def _conditions_hold(condition: dict, context: dict[str, str]) -> bool:
    for operator, pairs in condition.items():
        if operator != "StringEquals":
            raise NotImplementedError(f"the offline evaluator knows StringEquals only, not {operator}")
        for key, wanted in pairs.items():
            if key not in context or context[key] not in _list(wanted):
                return False
    return True


def evaluate(policies: list[dict], action: str, resource: str, entries: list[dict]) -> str:
    """allowed, explicitDeny or implicitDeny for one request, as SimulateCustomPolicy words them."""
    context = {e["ContextKeyName"]: e["ContextKeyValues"][0] for e in entries}
    allowed = False
    for policy in policies:
        for s in policy["Statement"]:
            if "NotAction" in s or "NotResource" in s:
                raise NotImplementedError("NotAction and NotResource")
            if not any(_glob(a, action, True) for a in _list(s["Action"])):
                continue
            if not any(_glob(r, resource) for r in _list(s["Resource"])):
                continue
            if not _conditions_hold(s.get("Condition", {}), context):
                continue
            if s["Effect"] == "Deny":
                return "explicitDeny"
            allowed = True
    return "allowed" if allowed else "implicitDeny"


Decider = Callable[[list[dict], str, str, list[dict]], str]


def offline_decider(policies: list[dict], action: str, resource: str, entries: list[dict]) -> str:
    return evaluate(policies, action, resource, entries)


def simulator_decider(iam) -> Decider:
    def decide(policies: list[dict], action: str, resource: str, entries: list[dict]) -> str:
        result = iam.simulate_custom_policy(
            PolicyInputList=[json.dumps(p) for p in policies],
            ActionNames=[action], ResourceArns=[resource], ContextEntries=entries,
        )
        return result["EvaluationResults"][0]["EvalDecision"]
    return decide


def scenarios(part: dict) -> dict[str, list[dict]]:
    return {"brief3": [part, BRIEF3_STAND_IN], "overbroad": [part, BRIEF3_STAND_IN, OVERBROAD]}


def run_cases(decide: Decider, part: dict, out=print) -> int:
    """Run every case; returns the number that are not as expected."""
    failures = total = 0
    for name, policies in scenarios(part).items():
        for action, resource, entries, expected in CASES[name]:
            got = decide(policies, action, resource, entries)
            total += 1
            failures += got != expected
            out(f"simulate  {'PASS' if got == expected else 'FAIL'}  {name:9} {action:38} {got:13} {resource.rsplit(':', 1)[-1]}"
                + ("" if got == expected else f"   (expected {expected})"))
    out(f"simulate  {total - failures} of {total} as expected")
    return failures


def validate(analyzer, part: dict, out=print) -> int:
    findings = [f for page in analyzer.get_paginator("validate_policy").paginate(
        policyDocument=json.dumps(part), policyType="IDENTITY_POLICY") for f in page["findings"]]
    out(f"validate  part findings={len(findings)}")
    for finding in findings:
        out(f"          {finding['findingType']} {finding['issueCode']}: {finding['findingDetails'][:200]}")
    return sum(f["findingType"] in ("ERROR", "SECURITY_WARNING", "WARNING") for f in findings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", default="default")
    parser.add_argument("--offline", action="store_true", help="evaluate in Python, no AWS call")
    parser.add_argument("--no-validate", action="store_true", help="skip Access Analyzer ValidatePolicy")
    parser.add_argument("--part", type=Path, default=PART)
    args = parser.parse_args(argv)

    part = load_part(args.part)
    problems = static_findings(part)
    for problem in problems:
        print(f"static    FAIL  {problem}")
    print(f"static    {len(part['Statement'])} statements, {len(problems)} problems")

    if args.offline:
        failures = run_cases(offline_decider, part)
        findings = 0
    else:
        import boto3  # imported here so that --help and --offline work without boto3

        session = boto3.Session(profile_name=args.profile, region_name=R)
        findings = 0 if args.no_validate else validate(session.client("accessanalyzer"), part)
        failures = run_cases(simulator_decider(session.client("iam")), part)
    return 1 if problems or findings or failures else 0


if __name__ == "__main__":
    sys.exit(main())
