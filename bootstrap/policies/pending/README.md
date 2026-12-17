# Pending policy parts

Files here are NOT read by `bootstrap/roles.tf` and have no golden file. They wait for something
that is not in this repository yet.

## `rl-operator-brief8.json.tftpl`

`rl-operator` is the owner's operating identity. Brief 3 creates it, and Brief 7 takes it over into
`bootstrap/` with an `import` block (decision D8 there). One state per role, so Brief 8 cannot
define it before that; PLAN.md, Phase 1 step 3 puts the Brief 8 change after the takeover.

The file holds only the Brief 8 statements, as `{"Statement": [...]}`: the same shape as Brief 7's
`parts/rl-operator-agent.json.tftpl`. It uses the placeholders of `local.template_vars` in
`../../roles.tf` (`${partition}`, `${region}`, `${account_id}`, `${project_tag}`, `${state_machine}`,
`${audit_bucket}`), no wildcard action, and `"Resource": "*"` only on the two task-result actions
(they have no resource type), with the region condition.

| Sid | Effect | What |
|---|---|---|
| `B8SendDrillAndEvidenceByName` | Allow | `ssm:SendCommand` on `document/rl-drill` and `document/rl-evidence`, by name |
| `B8SendOnlyToLabInstances` | Allow | `ssm:SendCommand` on `instance/*` with `ssm:resourceTag/Project = ${project_tag}` |
| `B8DenyRunOrChangeRunbook` | Deny | `SendCommand`, `CreateDocument`, `UpdateDocument`, `UpdateDocumentDefaultVersion`, `UpdateDocumentMetadata`, `ModifyDocumentPermission`, `DeleteDocument`, `CreateAssociation`, `CreateAssociationBatch` on `document/rl-runbook` |
| `B8DenyChangeAnyAssociation` | Deny | `UpdateAssociation` on `association/*` (a State Manager association is a second way to run the runbook; check the resource type with the simulator once the role is in `bootstrap/`) |
| `B8DenyStateMachineControl` | Deny | `StartExecution`, `StopExecution`, `UpdateStateMachine`, `DeleteStateMachine` on the state machine and its executions |
| `B8DenyTaskResultsHaveNoResourceType` | Deny | `SendTaskSuccess`, `SendTaskFailure` on `*` with the region condition |
| `B8DenyAuditBucketWritesAndBypass` | Deny | writes, deletes, retention and lock changes on the audit bucket and its objects |

Choices to know about:

- The two Deny statements on names (`rl-runbook`, the audit bucket) carry no `s3:ResourceAccount` or
  tag condition on purpose: a Deny that applies only to this account's buckets would let a same-named
  bucket elsewhere through. `roles.tftest.hcl` therefore has to skip Deny statements for that rule.
- The Allow statements repeat what Brief 3 grants for `rl-drill` and `rl-evidence`. After the takeover
  the role has Brief 3's statements unchanged (D8) plus this file plus Brief 7's agent part; the
  repetition is harmless (an Access Analyzer suggestion at most) and pins the Brief 8 guarantee in this
  repository: the SendCommand allow-list is visible here, whatever Brief 3 says. Brief 3 also allows
  `rl-sync`; that stays Brief 3's.
- Sids all start with `B8` so they cannot collide with Brief 3's or Brief 7's.
- `states:SendTaskSuccess` and `SendTaskFailure` are denied on `"*"` with the region condition because
  IAM evaluates them without a resource ARN. Task tokens belong to one region's state machine, so
  the condition costs nothing; a request always carries `aws:RequestedRegion`.

### Checking it now

```
python tools/check_operator_part.py            # profile "default" (read-only): simulator + Access Analyzer
python tools/check_operator_part.py --offline  # Python evaluator, no AWS
```

It renders the template for account `111122223333`, combines it with a synthetic stand-in for Brief 3's
grants, and with an over-broad allow on purpose (`ssm:*`, `states:*`, `s3:*` on `*`, and
`document/rl-*`), and expects `rl-runbook`, the state machine, task results and the audit bucket to be
`explicitDeny` in both cases, `rl-drill` and `rl-evidence` allowed, and `AWS-RunShellScript` not allowed.
Its list of cases (`CASES`) is the one to copy into `tools/check_golden.py` at the takeover step.

### The takeover step (a copy, not a design)

1. `bootstrap/roles.tf`: add `rl-operator` to `local.roles` (path `/`, trust = the owner's identity,
   as Brief 7 wrote it).
2. Build the role's inline policy from three pieces: Brief 3's statements (unchanged, except the two
   below), Brief 7's agent part, and this file's `Statement` list. Brief 7 decides how a part is
   joined (`jsondecode` of each template, `concat` of the statement lists).
3. Move the file to `bootstrap/policies/parts/` (or wherever Brief 7 keeps parts) and write
   `tests/golden/rl-operator.json` with `python tools/update_golden.py`.
4. Paste Part A of `roles.tftest.pending.hcl.txt` into `bootstrap/tests/roles.tftest.hcl` and apply
   edits B1 to B5 there. Delete the `.txt` file.
5. `tools/check_golden.py`: add the operator cases of `tools/check_operator_part.py` (the golden file
   is then the policy under test, not the synthetic one); keep `tools/check_operator_part.py` or fold
   it into `check_golden.py` and delete it.
6. After the owner applies: `check-access-not-granted` for `ssm:SendCommand` on `rl-runbook` (PLAN.md,
   Phase 6), and the simulator against the live role.

### Conflicts found with Brief 3 and Brief 7 (to settle at the takeover)

- Brief 3's `DenySessionsAndDocumentChanges` uses `ssm:UpdateDocument*`, and `DenyOtherDocuments` uses
  `NotResource`. `roles.tftest.hcl` forbids both ("no wildcard in an action, ever"; no `NotResource`).
  The takeover must list the actions by name, and may drop `DenyOtherDocuments`: the allow-list already
  leaves every other document at implicit deny, and `B8DenyRunOrChangeRunbook` names the one document
  that matters.
- Brief 3 names its role and documents `${var.project}-rl-operator`, `${var.project}-rl-drill`,
  `${var.project}-rl-evidence` (default `project43`) and tags the node `Project = project43`. This
  repository, Brief 6 and Brief 7 expect `rl-operator`, `rl-drill`, `rl-evidence` and the tag
  `Project = aws-reliability-lab`. The statements here use the latter (PLAN.md section 2). The takeover
  needs the renamed resources (Brief 3 or Brief 6 L1/X1) before the by-name allows match anything.
