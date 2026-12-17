"""tools/check_operator_part.py: offline only. A fake IAM client stands in for the policy simulator."""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]))
import check_operator_part as cop  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RAW = (ROOT / "bootstrap" / "policies" / "pending" / "rl-operator-brief8.json.tftpl").read_text(encoding="utf-8")


@pytest.fixture
def part() -> dict:
    return cop.load_part()


def statement(document: dict, sid: str) -> dict:
    return next(s for s in document["Statement"] if s["Sid"] == sid)


class FakeIam:
    """Answers like SimulateCustomPolicy, using the evaluator. `lie` overrides one decision."""

    def __init__(self, lie: tuple[str, str] | None = None):
        self.calls: list[dict] = []
        self.lie = lie

    def simulate_custom_policy(self, **kwargs):
        self.calls.append(kwargs)
        (action,), (resource,) = kwargs["ActionNames"], kwargs["ResourceArns"]
        policies = [json.loads(p) for p in kwargs["PolicyInputList"]]
        decision = cop.evaluate(policies, action, resource, kwargs["ContextEntries"])
        if self.lie == (action, resource):
            decision = "allowed"
        return {"EvaluationResults": [{"EvalActionName": action, "EvalDecision": decision}]}


# --- rendering ------------------------------------------------------------------------------------


def test_render_replaces_placeholders_and_keeps_literal_asterisk_escape():
    assert cop.render("a-${x}-$${*}", {"x": "1"}) == "a-1-${*}"


def test_render_refuses_a_placeholder_roles_tf_does_not_define():
    with pytest.raises(ValueError, match="nope"):
        cop.render("${nope}")


def test_the_template_leaves_no_placeholder_and_no_account_id_but_the_test_one(part):
    text = json.dumps(part)
    assert "${" not in text
    assert set(re.findall(r"\b\d{12}\b", text)) == {"111122223333"}


def test_template_vars_match_roles_tf():
    roles_tf = (ROOT / "bootstrap" / "roles.tf").read_text(encoding="utf-8")
    block = roles_tf.split("template_vars = {", 1)[1].split("\n  }\n", 1)[0]
    names = set(re.findall(r"^\s{4}(\w+)\s*=", block, re.MULTILINE))
    assert names == set(cop.TEMPLATE_VARS), "tools/check_operator_part.py TEMPLATE_VARS drifted from bootstrap/roles.tf"


def test_the_template_uses_only_defined_variables():
    used = set(re.findall(r"\$\{(\w+)\}", RAW))
    assert used and used <= set(cop.TEMPLATE_VARS)


def test_part_shape_is_an_object_with_a_statement_list(tmp_path):
    bad = tmp_path / "part.tftpl"
    bad.write_text('{"Version": "2012-10-17", "Statement": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="one key"):
        cop.load_part(bad)


# --- static rules -----------------------------------------------------------------------------------


def test_the_shipped_part_has_no_static_findings(part):
    assert cop.static_findings(part) == []


def test_no_wildcard_in_any_action_and_star_resource_only_with_region(part):
    for s in part["Statement"]:
        for a in cop._list(s["Action"]):
            assert "*" not in a
        if "*" in cop._list(s["Resource"]):
            assert s["Condition"] == {"StringEquals": {"aws:RequestedRegion": "eu-north-1"}}
            assert s["Effect"] == "Deny"


@pytest.mark.parametrize("action", cop.RUNBOOK_ACTIONS + cop.ASSOCIATION_ACTIONS + cop.STATE_MACHINE_ACTIONS + cop.TASK_ACTIONS + cop.AUDIT_ACTIONS)
def test_dropping_any_denied_action_is_a_static_finding(part, action):
    broken = copy.deepcopy(part)
    for s in broken["Statement"]:
        if s["Effect"] == "Deny":
            s["Action"] = [a for a in cop._list(s["Action"]) if a != action] or ["states:DescribeStateMachine"]
    assert any(action in problem for problem in cop.static_findings(broken))


def test_an_allow_on_the_runbook_is_a_static_finding(part):
    broken = copy.deepcopy(part)
    statement(broken, "B8SendDrillAndEvidenceByName")["Resource"].append(cop.RUNBOOK)
    assert any("rl-runbook" in p for p in cop.static_findings(broken))


def test_a_document_wildcard_allow_is_a_static_finding(part):
    broken = copy.deepcopy(part)
    statement(broken, "B8SendDrillAndEvidenceByName")["Resource"] = cop.DOC + "rl-*"
    assert cop.static_findings(broken)


def test_an_allow_of_another_action_is_a_static_finding(part):
    broken = copy.deepcopy(part)
    statement(broken, "B8SendDrillAndEvidenceByName")["Action"] = ["ssm:SendCommand", "ssm:UpdateDocument"]
    assert any("may only be ssm:SendCommand" in p for p in cop.static_findings(broken))


def test_the_instance_statement_needs_the_tag_condition(part):
    broken = copy.deepcopy(part)
    del statement(broken, "B8SendOnlyToLabInstances")["Condition"]
    assert any("tag condition" in p for p in cop.static_findings(broken))


def test_wildcard_action_and_unconditioned_star_are_findings(part):
    broken = copy.deepcopy(part)
    deny = statement(broken, "B8DenyTaskResultsHaveNoResourceType")
    deny["Action"] = ["states:SendTask*"]
    del deny["Condition"]
    problems = cop.static_findings(broken)
    assert any("wildcard in action" in p for p in problems)
    assert any("without the region condition" in p for p in problems)


def test_a_reused_brief3_sid_and_a_duplicate_sid_are_findings(part):
    broken = copy.deepcopy(part)
    broken["Statement"][0]["Sid"] = "SendRlDocuments"
    broken["Statement"][1]["Sid"] = "SendRlDocuments"
    problems = cop.static_findings(broken)
    assert any("Brief 3" in p for p in problems)
    assert any("own Sid" in p for p in problems)


def test_notaction_and_notresource_are_findings(part):
    broken = copy.deepcopy(part)
    broken["Statement"].append({"Sid": "X", "Effect": "Deny", "NotAction": "s3:GetObject", "Resource": "x"})
    assert any("NotAction" in p for p in cop.static_findings(broken))


# --- the evaluator: explicit deny beats allow beats implicit deny ------------------------------------

ALLOW_ALL = {"Statement": [{"Effect": "Allow", "Action": "ssm:*", "Resource": "*"}]}
DENY_ONE = {"Statement": [{"Effect": "Deny", "Action": "ssm:SendCommand", "Resource": cop.RUNBOOK}]}


def test_explicit_deny_beats_allow_in_any_order():
    for policies in ([ALLOW_ALL, DENY_ONE], [DENY_ONE, ALLOW_ALL]):
        assert cop.evaluate(policies, "ssm:SendCommand", cop.RUNBOOK, []) == "explicitDeny"
        assert cop.evaluate(policies, "ssm:SendCommand", cop.DOC + "rl-drill", []) == "allowed"


def test_without_an_allow_the_decision_is_implicit_deny():
    assert cop.evaluate([DENY_ONE], "ssm:SendCommand", cop.DOC + "rl-drill", []) == "implicitDeny"
    assert cop.evaluate([], "ssm:SendCommand", cop.RUNBOOK, []) == "implicitDeny"


def test_action_names_ignore_case_and_resources_do_not():
    assert cop.evaluate([ALLOW_ALL], "SSM:sendcommand", "x", []) == "allowed"
    allow = {"Statement": [{"Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::Bucket/*"}]}
    assert cop.evaluate([allow], "s3:GetObject", "arn:aws:s3:::bucket/k", []) == "implicitDeny"


def test_star_matches_slash_and_question_mark_matches_one_character():
    allow = {"Statement": [{"Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::b-??/*"}]}
    assert cop.evaluate([allow], "s3:GetObject", "arn:aws:s3:::b-ab/x/y", []) == "allowed"
    assert cop.evaluate([allow], "s3:GetObject", "arn:aws:s3:::b-abc/x", []) == "implicitDeny"


def test_a_deny_with_a_condition_applies_only_when_the_condition_holds():
    deny = {"Statement": [{"Effect": "Deny", "Action": "states:SendTaskSuccess", "Resource": "*",
                           "Condition": {"StringEquals": {"aws:RequestedRegion": "eu-north-1"}}}]}
    allow = {"Statement": [{"Effect": "Allow", "Action": "states:*", "Resource": "*"}]}
    assert cop.evaluate([allow, deny], "states:SendTaskSuccess", "*", cop.IN_REGION) == "explicitDeny"
    assert cop.evaluate([allow, deny], "states:SendTaskSuccess", "*", []) == "allowed"


def test_the_evaluator_refuses_what_it_cannot_judge():
    with pytest.raises(NotImplementedError):
        cop.evaluate([{"Statement": [{"Effect": "Deny", "NotAction": "x:y", "Resource": "*"}]}], "a:b", "*", [])
    odd = {"Statement": [{"Effect": "Deny", "Action": "a:b", "Resource": "*", "Condition": {"StringLike": {"k": "v"}}}]}
    with pytest.raises(NotImplementedError):
        cop.evaluate([odd], "a:b", "*", [])


# --- the cases against the shipped part -------------------------------------------------------------


def test_the_offline_decider_agrees_with_every_case(part):
    lines: list[str] = []
    assert cop.run_cases(cop.offline_decider, part, out=lines.append) == 0
    assert lines[-1].endswith("as expected")


def test_runbook_send_is_an_explicit_deny_even_with_the_overbroad_allow(part):
    policies = cop.scenarios(part)["overbroad"]
    assert cop.OVERBROAD in policies
    # The wide allow is effective for other documents ...
    assert cop.evaluate(policies, "ssm:SendCommand", cop.DOC + "rl-other", []) == "allowed"
    # ... and still loses on rl-runbook, for every action that runs or changes it.
    for action in cop.RUNBOOK_ACTIONS:
        assert cop.evaluate(policies, action, cop.RUNBOOK, []) == "explicitDeny"
    # Without the part, the wide allow would win: the deny is what stops it.
    assert cop.evaluate([cop.BRIEF3_STAND_IN, cop.OVERBROAD], "ssm:SendCommand", cop.RUNBOOK, []) == "allowed"


def test_drill_and_evidence_stay_allowed_and_run_shell_script_is_not_allowed(part):
    policies = cop.scenarios(part)["brief3"]
    for name in ("rl-drill", "rl-evidence"):
        assert cop.evaluate(policies, "ssm:SendCommand", cop.DOC + name, []) == "allowed"
    shell = f"arn:aws:ssm:{cop.R}::document/AWS-RunShellScript"
    assert cop.evaluate(policies, "ssm:SendCommand", shell, []) == "implicitDeny"
    assert cop.evaluate(policies, "ssm:SendCommand", cop.INSTANCE, cop.OTHER_INSTANCE) == "implicitDeny"


def test_the_synthetic_brief3_policy_does_not_allow_run_shell_script_or_the_runbook():
    text = json.dumps(cop.BRIEF3_STAND_IN)
    assert "AWS-RunShellScript" not in text and "rl-runbook" not in text and "*" not in text.replace(cop.INSTANCE_ANY, "")


def test_the_part_alone_never_allows_anything_beyond_drill_evidence_and_tagged_instances(part):
    for action, resource, entries, expected in cop.CASES["brief3"]:
        if expected == "allowed":
            continue
        assert cop.evaluate([part], action, resource, entries) != "allowed", (action, resource)


# --- the runner with a fake IAM client -----------------------------------------------------------------


def test_run_cases_with_the_fake_simulator_passes_and_sends_every_policy(part):
    iam = FakeIam()
    assert cop.run_cases(cop.simulator_decider(iam), part, out=lambda _l: None) == 0
    assert len(iam.calls) == sum(len(c) for c in cop.CASES.values())
    overbroad = [c for c in iam.calls if len(c["PolicyInputList"]) == 3]
    assert overbroad and all(json.loads(c["PolicyInputList"][0]) == part for c in iam.calls)
    assert all("Version" in json.loads(p) for c in iam.calls for p in c["PolicyInputList"])


def test_a_simulator_answer_that_differs_fails_the_run(part):
    iam = FakeIam(lie=("ssm:SendCommand", cop.RUNBOOK))
    lines: list[str] = []
    assert cop.run_cases(cop.simulator_decider(iam), part, out=lines.append) == 2  # both scenarios
    assert sum("FAIL" in line for line in lines) == 2


def test_moving_the_runbook_deny_off_the_runbook_fails_cases_and_static_rules(part):
    broken = copy.deepcopy(part)
    deny = statement(broken, "B8DenyRunOrChangeRunbook")
    deny["Resource"] = cop.DOC + "rl-runbook-not-this"
    assert cop.run_cases(cop.offline_decider, broken, out=lambda _l: None) > 0
    assert any("rl-runbook" in p for p in cop.static_findings(broken))


def test_a_region_less_deny_is_not_what_the_part_ships(part):
    # SendTaskSuccess is denied with the region condition; a request that carries no region key (which a
    # real request always does) would not match. The cases pass the key, as AWS does.
    assert cop.evaluate(cop.scenarios(part)["overbroad"], "states:SendTaskSuccess", "*", []) == "allowed"
    assert cop.evaluate(cop.scenarios(part)["overbroad"], "states:SendTaskSuccess", "*", cop.IN_REGION) == "explicitDeny"


class FakeAnalyzer:
    def __init__(self, findings):
        self.findings = findings

    def get_paginator(self, name):
        assert name == "validate_policy"
        findings = self.findings

        class Paginator:
            def paginate(self, **kwargs):
                assert kwargs["policyType"] == "IDENTITY_POLICY"
                assert json.loads(kwargs["policyDocument"])["Version"] == "2012-10-17"
                return [{"findings": findings}]

        return Paginator()


def test_validate_counts_errors_and_warnings_but_not_suggestions(part):
    lines: list[str] = []
    suggestion = {"findingType": "SUGGESTION", "issueCode": "X", "findingDetails": "s"}
    warning = {"findingType": "WARNING", "issueCode": "Y", "findingDetails": "w"}
    assert cop.validate(FakeAnalyzer([suggestion, warning]), part, out=lines.append) == 1
    assert cop.validate(FakeAnalyzer([]), part, out=lines.append) == 0


def test_main_offline_succeeds_and_prints_no_account_id_but_the_test_one(capsys):
    assert cop.main(["--offline"]) == 0
    out = capsys.readouterr().out
    assert "70 of 70 as expected" in out
    assert set(re.findall(r"\b\d{12}\b", out)) <= {"111122223333"}


def test_main_offline_fails_on_a_broken_part(tmp_path, capsys):
    broken = tmp_path / "part.tftpl"
    broken.write_text(RAW.replace("rl-runbook", "rl-other-doc"), encoding="utf-8")
    assert cop.main(["--offline", "--part", str(broken)]) == 1
    assert "FAIL" in capsys.readouterr().out
