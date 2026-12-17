# project48

Learning project "Brief 8: Human approval and audit trail". The plan, phases and decisions are in
PLAN.md. The tree started as a copy of `pdobesh/project47` at `ba1c969` (= `project46` at
`6a35da8`). Brief 6 and Brief 7 work still lands in `project46` and `project47` until those briefs
end; it is brought over in one pull request (PLAN.md, section 2, "Order"). Until then nothing in
`bootstrap/` or `infra/` is applied from this repository; only `infra-approval/` is this brief's own
root.

This repository is **public**. Every commit on every branch is published and stays in history.

## Security gate

- Run the `public-repo-security` subagent (`.claude/agents/public-repo-security.md`):
  - before the GitHub repository is created, and before every `git push`, on the commits being
    pushed and the working tree;
  - before a commit that touches `.github/workflows/`, `bootstrap/`, `infra/`, `infra-approval/`,
    `approval/`, `gateway/`, `tools/approve.py`, `results/`, `.gitignore`, `.claude/` or this file;
  - after a change to the GitHub repository settings (ruleset, Actions permissions).
- Verdict BLOCK: do not commit or push. Tell the owner every BLOCK finding and propose the fix.
- Verdict WARN: tell the owner the findings and push only after the owner agrees.
- Verdict PASS: go ahead, and say in one line that the check passed.
- If the agent reports that a secret is already on GitHub, the first step is to revoke or rotate it.
  Rewriting history comes after and is the owner's decision.

## Never commit

- AWS access keys, any token or password, private keys, Step Functions task tokens.
- Terraform state, plan files, any `*.tfvars` other than `*.tfvars.example`, any `backend.hcl`.
- An AWS account ID. Templates take it from Terraform (`${account_id}`); tests use `111122223333`;
  files under `results/` use `<ACCOUNT_ID>`.
- A recording, evidence text, audit record or SSM output that has not gone through redaction.
- The owner's personal email address, the approver's IAM user name, or absolute paths with the
  Windows user name. Commits use the GitHub noreply address set in the local git config.

## The approval rules (the point of this brief)

- Only `rl-approval-flow` may send the SSM document `rl-runbook`, and only from the state machine
  `rl-approval`. No other role, tool or test sends it.
- `SendExecute` stays reachable only through the approved branch of `WaitForDecision`, a matching
  hash, an enabled kill switch, a successful dry run and the `live` origin.
  `approval/tests/test_state_machine_graph.py` must stay green; never weaken it to make a change pass.
- Every parameter of every `rl-*` SSM document has `allowedValues` or an anchored `allowedPattern`
  (`approval/tests/test_ssm_documents.py`). A document's content is loaded with `file()` from
  `<root>/ssm/<name>.yaml` (`infra/` keeps Brief 6's `rl-evidence` in `documents/`), never inline.
- The origin of a proposal comes from the function's `ORIGIN`, set by Terraform. Never from the
  caller, never from the approver's decision.
- `tools/approve.py` prints sanitized evidence first, then the policy result, then the agent's
  text, and the SHA-256 of exactly those bytes. The workflow computes the same bytes with the same
  `rl_common/render.py`.
- `propose_pr` is recorded for the human. Nothing stores, applies or opens a patch.
- A refusal is returned as a result with a reason, never raised; anything unexpected ends as
  "no action".

## IAM rules (from Brief 6)

- Every IAM role is defined in `bootstrap/`, one inline policy per role in
  `bootstrap/policies/<role>.json.tftpl`, and a golden file in `bootstrap/tests/golden/<role>.json`.
  A change to a policy changes its golden file in the same pull request.
- No wildcard in an action, ever. `"Resource": "*"` only for the actions listed in
  `bootstrap/tests/roles.tftest.hcl`, each with a region condition, plus `states:SendTaskSuccess`
  and `states:SendTaskFailure` in `rl-approver` (they have no resource type).
- Every S3 statement carries `s3:ResourceAccount`; code passes `ExpectedBucketOwner`.
- When an apply fails on a missing permission: add exactly the denied action on the narrowest
  resource, in a new permissions pull request. Never widen a role to make an apply pass.

## AWS

- Claude's AWS identity is the IAM user `claude-ro` (profile `default`, read-only). Claude uses it for
  checks and for `terraform plan -lock=false`. The owner's identity for every write is `tf-admin`.
- Owner-only, never Claude: `terraform apply`, `tools/apply.py`, the profiles `tf-admin`,
  `rl-apply`, `rl-operator` and `rl-approver`, `tools/approve.py approve|reject`,
  `tools/open_pr.py`, any
  `send-command`, `start-execution`, `send-task-*`, the kill switch, changes to `~/.aws/config`, the
  AWS console. On GitHub: secrets, variables, environments, rulesets and repository settings.
  `.claude/settings.json` denies these commands. **Claude never approves or rejects a proposal,
  not even in a test against AWS.**
- Claude never reads `~/.aws/credentials`, never prints a key or an `AWS_*` credential variable and
  never runs `aws configure`. To see which identity a profile is, Claude calls `sts get-caller-identity`.
- Commands for the owner are written for the shell they will run in. The Terminal panel of the
  Claude app opens WSL bash: call Windows tools with `.exe` (`aws.exe`, `terraform.exe`, the venv
  `python.exe`), and give a profile per command, never `export` an admin profile.
- CI has **no** AWS access: no `id-token: write`, no AWS secrets or variables
  (`docs/adr/0001-no-aws-access-from-ci.md`). An approval never happens in CI.

## Conventions

- `main` is protected by the ruleset `main-protection`. Work on a branch and merge through a pull
  request; direct pushes to `main` are rejected. `checks` is a required status check.
- Merge pull requests with the rebase method only (`gh pr merge --rebase`). After every merge, check
  the new commits' author emails.
- Repository files are written in English.
- Region `eu-north-1` only (the account's SCP allows no other).
- Tags: `Project = aws-reliability-lab`, `Repo = project48`, `ManagedBy = <root module>`.
- Python 3.12 for the Lambda functions and the tools. Lambda code imports only the standard library,
  `rl_common`, `approval` and `gateway` at module level; boto3 inside functions.
- Terraform version pinned in `.terraform-version`; every `.terraform.lock.hcl` is committed with
  hashes for `windows_amd64` and `linux_amd64`.
- Owner-only steps in PLAN.md are not done by Claude unless the owner asks.
