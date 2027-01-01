# Plan: Brief 8 — Human approval and audit trail

A proposal from the agent becomes a change request. A human sees the evidence and approves or
rejects. Only an approved, pre-defined runbook step runs on the node, and a workflow role runs it,
never the agent. Every state leaves a record in a bucket with Object Lock.

**Closed (2027-01-01).** The unticked items of section 4 stay as they are. The one task left is the removal
of the lab, not before 2027-01-06 and only when nothing else uses it (README.md, "Removal").

Status (2026-12-25): everything that needs no AWS is written and merged (pull requests up to #46), and
`bootstrap/` and `infra-approval/` are applied.
Update (2026-12-29): runs 2 to 8 of Phase 6 are done and recorded in `results/approval/`; run 1 is not
(the agent answered `no_action` for the stopped backup). Open: the removal of the lab and the
unticked items of section 4. What was not done in the runs
is listed in README.md, "Not done". Session A started 2026-12-16
(owner's go-ahead). The tree is a copy of `project47` at
`ba1c969` (= `project46` at `6a35da8`) with a fresh history, as `project47` started from
`project46`. Brief 7 work still lands in `project47` until that brief ends; it is brought over in
one pull request (section 2, "Order"). Working folder: `C:\pokusy\project48`.
Repository: `pdobesh/project48`, **public**, same rules as `project45`.
Brief: version 2 (replaces the version of 13 December).

Progress (2026-12-16; repository created and protected by `main-protection`; nothing applied on that day; later applies are
noted below).
Written with tests, without AWS:
- Phase 1: skeleton, `CLAUDE.md`, `README.md`, guard rails, security agent, `checks.yml` (runs
  `terraform test` for `bootstrap/`, `infra/` and `infra-approval/`); the four new roles and the
  changes to `rl-apply`, `rl-plan` (also reads the audit records, for `tools/audit_pack.py`),
  `rl-gateway-cases`, with golden files and rules in `bootstrap/tests/roles.tftest.hcl`.
  The `rl-operator` part (step 3): in the role since 2026-12-22, its deny statements only (open point 11).
  Checkpoint against AWS (2026-12-22, applied by the owner, checked read-only): `terraform test` in
  `bootstrap/` 18 of 18 with the golden files matching, and `tools/check_golden.py` 283 of 283 simulated
  pairs as expected, 0 Access Analyzer findings on `rl-operator`. The `bootstrap/` plan changed only the
  inline policy of `rl-operator` (0 to add, 1 to change, 0 to destroy), and the live policy equals its
  golden file. The policy simulator on the live role (`simulate_principal_policy`, with
  `aws:RequestedRegion` set: without it the account's region SCP denies every request) shows an
  explicit deny from the role's own policy for `ssm:SendCommand` and `ssm:UpdateDocument` on
  `rl-runbook`, `ssm:UpdateAssociation`, `states:StartExecution` (also on a version ARN),
  `states:RedriveExecution`, `states:SendTaskSuccess`, `states:SendTaskFailure`, and a write or the
  governance bypass on the audit bucket. `ssm:SendCommand` on `AWS-RunShellScript` and `rl-drill` is an
  implicit deny; the kill switch and the endpoint `live` stay allowed.
- Phase 2: `rl-runbook`, `approval/ssm_rules.py`, `approval/tests/test_ssm_documents.py` (8 broken
  fixtures), `shellcheck` clean, `tools/check_ssm_docs.py` for the deployed copy.
- Phase 3: the definition (45 states), the graph test (26 mutations, all found), the four
  functions, `rl_common` additions, `infra-approval/` with 9 mocked `terraform test` runs (15 since
  2026-12-17, with the runs for the e-mail and for Phase 4).
  Checkpoint against AWS (2026-12-21, run by the owner, checked read-only): a hand-made put to the
  audit bucket as the account administrator is refused by the bucket policy; a delete of a record's
  version as the administrator is refused by the bucket policy; the same delete as `rl-apply`, the one
  role allowed to delete, without the governance bypass, is refused by Object Lock. Afterwards each
  record still has its one version, no delete marker, no new object. The two dev proposals of the
  Phase 4 checkpoint ended by the 30-minute timeout: `001-outcome.json` with decision `timeout` and
  action `none`, its `prev_sha256` equal to the hash of `000-received.json`, the table items `DONE`
  without the task token.
- Checked against AWS read-only (2026-12-16, `claude-ro`): `tools/check_state_machine.py`
  (ValidateStateMachineDefinition: OK, 0 diagnostics; a broken JSONata expression, a dangling
  `Next` and an unknown field are each found) and `tools/check_golden.py` (Access Analyzer: 0
  findings on 9 roles; 90 of 90 simulated pairs as expected, 52 of them for Brief 8).
- Phase 4: `submit_proposal` and its tool schema with tests; `infra-approval/proposal.tf` (functions
  `rl-proposal-dev` and `rl-proposal-live`, the target `proposal` on each gateway and one Cedar permit
  per gateway, only when `var.gateways` carries the IDs from `infra/`); the permits are
  `infra-approval/policies/*_submit_proposal.cedar.tftpl` with a cedarpy decision table
  (`approval/tests/test_proposal_policies.py`, 68 cases) and golden renders that Terraform's render must
  equal; `rl-gateway-live` may invoke `rl-proposal-live`. Applied by the owner (2026-12-18, again
  2026-12-21 for the nullable fields, section 10). Checkpoint on the cases gateway (2026-12-21,
  `python -m agent.propose c001` as `rl-triage`, run by the owner): `tools/list` shows
  `proposal___submit_proposal` next to the two `cases___*` tools; the first call returns `submitted`
  and the second, in the same 10-minute window, `duplicate` with the same ID; checked read-only, the
  duplicate added no execution, table item or audit record; the item has `origin = dev` and status
  `WAITING`, the execution waits for a decision, and `000-received.json` is in the audit bucket.
  Nobody decided; the executions end by the 30-minute timeout. Open: `tools/list` on the live
  gateway as `rl-agent`, and a live proposal from the agent. The runtime `rl_agent` exists (endpoint
  `live` at version 2, READY, checked 2026-12-22), but the agent does not call
  `proposal___submit_proposal` yet (the comment above `OPTIONAL_TOOLS` in `agent/mcp_client.py`). *(2026-12-29:
  live proposals exist since 2026-12-27, open point 17; no `tools/list` listing was saved, README.md,
  "Not done".)*
- Phase 5: `tools/approve.py` with tests (same hash as the workflow; markers for ESC, CR, bidi).
  First live use (2026-12-22, run by the owner, checked read-only): `list`, `show` and `reject` as
  `rl-approver` on a dev proposal from `python -m agent.propose c001`. The rejection left
  `000-received`, `001-decision` (decision `rejected`, the reason, the approver) and `002-outcome`
  (`count` 3, no Cause); `tools/audit_pack.py` found the hash chain, keys, checksums, Object Lock and
  one version per key in order and attached the `SendTaskFailure` call by `rl-approver` from CloudTrail
  (`mfaAuthenticated` false: MFA is off). The table item is `DONE` without the task token, and
  `rl-runbook` received no command. A first proposal timed out before the decision: `000-received`
  and `001-outcome` (`timeout`), no decision record, no CloudTrail call. Found on the way, now in
  `docs/runs.md`: `list` shows a proposal only about 10 seconds after `submitted`; the
  `[profile rl-approver]` block was missing from `~/.aws/config`; `agent.propose` reports
  `same_id_as_computed` false when its call crosses a 10-minute bucket.
- OPTIONAL items (2026-12-17), code and tests: the e-mail when a proposal waits (SNS topic in
  `infra-approval/`, published by `register`, `sns:Publish` for `rl-approval-fn` only); the
  CloudTrail event of the approval call in `tools/audit_pack.py` (management events, Event
  history); `tools/open_pr.py` (revert only, SHA must be in the `k8s_release` evidence).
- Phase 7, the parts without runs: `docs/oversight.md`, ADR 0008, `tools/audit_pack.py`. Open:
  the README run table and the session cost (after Phase 6). *(2026-12-29: the table is
  filled; the cost was not read.)*
- 2026-12-23, in the repository only: `tools/redact_ssm_commands.py` no longer turns runs of 12 zeros
  into `<ACCOUNT_ID>` when its input names no account (the first record's `prev_sha256`), so step 7 of
  the run book runs it over a pack's records again; `tools/apply.py` refuses `infra/` and
  `infra-agent/`; the README and the run book now agree with the code. Read-only:
  `tools/check_negative.py` gives 16 PASS and the 4 expected sanity FAIL (`rl-ci-apply` is skipped, as
  it has no golden file here). No Brief 4 node ran that day; Brief 3's node (`Project = project43`),
  which has no `rl-backup.timer`, ran for part of the morning. Phase 6 needs Brief 4's node, and what
  else it waits for is in open points 13 to 18.
- 2026-12-23, open point 13 decided by the owner, in the repository: the write path finds and reaches
  Brief 4's node by `node_tag = project44` (`approval/check.py`, `rl-approval-flow`); `project_tag`
  keeps tagging the lab's resources. Applied by the owner: `bootstrap/` by 2026-12-23 and
  `infra-approval/` on 2026-12-24; read-only, `rl-approval-check` has `NODE_TAG = project44`, the
  condition of `rl-approval-flow` is `project44`, and both plans show no changes.

Prepared offline (2026-12-17, pull request 7): the Phase 6 run book `docs/runs.md`, the layout and
redaction rules of `results/approval/`, `tools/redact_ssm_commands.py`, `tools/dev_proposal.py`,
`tools/check_negative.py` (Access Analyzer on the golden role policies), and the Brief 8 part of
`rl-operator` as a pending template in `bootstrap/policies/pending/` with `tools/check_operator_part.py`
(both gone since 2026-12-22: the part is in the role, its cases are in `tools/check_golden.py`).
The run book was written from the code and has not been run.

Open points found while preparing it (each from reading the code; check before relying on it):
1. `tools/apply.py` has no module for `infra-approval/`; the run book gives manual `terraform.exe` steps.
   *Done (2026-12-21): module `infra-approval` (the apply role, packages `approval` and `proposal`).*
2. A rejection or a timeout writes only `000-received` and `001-outcome`; `RecordDecision` is skipped.
   So `audit_pack.py` never attaches a CloudTrail event for a rejection (`CALLS["rejected"]` is dead),
   and the approver and reason of a rejection are only in `outcome.data.outcome.cause`, where the
   `<approver>` mask does not apply. Decide: write a decision record, or say so in `docs/oversight.md`.
   *Done (2026-12-22, owner: a decision record): `RecordOutcome` writes it for a rejection (decision
   and reason both `rejected`, as only the `Rejected` Catch assigns them), before the outcome, from the
   Cause (`approval/record.py`, `rejection`); the decision is always `rejected`, the Cause gives only
   `reason` and `approver`. The state machine is unchanged (every Catch still ends in `RecordOutcome`).
   The outcome keeps no Cause that is a JSON object (what `approve.py` sends), so the approver is stored
   only under `approver`, and `CALLS["rejected"]` finds the `SendTaskFailure` call. A rejection has 3
   records, a timeout 2. `record.clean` now bounds integers (`math.isfinite` overflowed on a huge one).*
   *Seen live (2026-12-22): three records for a rejection and two for a timeout; the pack attaches the
   rejection's `SendTaskFailure` (progress notes, Phase 5).*
3. `audit_pack.redact` does not mask instance IDs (`instance_id` in the dry-run, execute and verify
   records) or host names in `stdout`; the run book masks instance IDs afterwards with
   `tools/redact_ssm_commands.py`. Better: mask them in `audit_pack.py`. *Done (2026-12-21):
   `audit_pack.redact` keeps `i-<last 4>` and masks EC2 host names and IPv4 addresses.*
4. A late `approve` after a timeout never reaches Step Functions: `approve.py` refuses it first, because
   the outcome record removes the task token. `TaskTimedOut` is reachable only in a window of about a second.
5. The Step Functions execution status is `SUCCEEDED` on every path, rejection and timeout included; the
   outcome record is the proof, and the README should say so. *Seen on the Phase 4 timeouts
   (2026-12-21); README and `docs/oversight.md` say so.*
6. `Validate` takes `origin` from the execution input; the control is IAM (only `rl-proposal-fn` and the
   owner's admin identity can start executions). One sentence in `docs/oversight.md`. *Done (2026-12-21).*
7. `rl-approver` has no `states:Describe*` although decision W5 says it reads the execution; `rl-plan`
   has no `ssm:ListCommands` and no `states:DescribeExecution`. The run book reads with `--profile default`.
   *(2026-12-29: still so. 2026-12-31: `rl-plan` got `states:ListStateMachineVersions`, which a plan
   of `infra-approval/` needs.)*
8. `approve.py --profile` is a top-level option and goes before the sub-command; the MFA prompt may not
   appear under WSL interop (the run book has a PowerShell fallback).
9. Files under `results/gateway/` use `<account>`; `CLAUDE.md` says `<ACCOUNT_ID>`. *Decided
   (2026-12-22, owner): `results/gateway/` keeps `<account>`, the mask of Brief 7's
   `agent/mcp_client.py` and of every gateway result in `project47`; CLAUDE.md and the security agent
   say so. Everything else under `results/` uses `<ACCOUNT_ID>`.*
10. A hand-made `dev` start (run 6, option 2) needs `tf-admin`: the apply role has no `StartExecution`.
11. `rl-operator` takeover: Brief 3 names the role and documents `${project}-rl-operator`, `-rl-drill`,
    `-rl-evidence` and tags the node `Project = project43`, while this tree expects the plain names and
    `Project = aws-reliability-lab`; Brief 3's operator policy uses `ssm:UpdateDocument*` and `NotResource`,
    which this tree's rules refuse; `rl-sync` stays allowed through Brief 3's statements; the pending
    test asserts loosen five asserts to `Effect == "Allow"`; verify the resource type of
    `ssm:UpdateAssociation` with the simulator. Details were in `bootstrap/policies/pending/README.md`,
    removed on 2026-12-22 (the note below; the part is described in `bootstrap/policies/README.md`).
    *Done (2026-12-22): no takeover. `rl-operator` is Brief 7's own narrow role (it invokes the endpoint
    `live` and sets the kill switch); the operator roles of Briefs 3 and 4 stay with the drills. Only the
    part's deny statements came over, as `bootstrap/policies/parts/rl-operator-brief8.json.tftpl`:
    `rl-runbook` (now also `ssm:UpdateAssociation`, whose `document` resource type is optional, while
    `association` is required), every association, the state machine and its executions (added: its
    versions and aliases, which are authorized on their own ARN, and `states:RedriveExecution`, which
    resumes a failed execution without a new start), the task results and the audit bucket. The two
    allows for `rl-drill` and `rl-evidence` did not: the role sends no command. Checked by the run
    `rl_operator_cannot_run_or_change_the_runbook_or_the_approval` in `bootstrap/tests/roles.tftest.hcl`
    (four older asserts now count Allow statements only) and by 66 simulator cases in
    `tools/check_golden.py`, half of them with an allow far too wide on purpose. An apply of
    `bootstrap/` from `project47` (shared state) would drop the part again: its plan must not change
    `rl-operator`. Still open: who starts the drills in Phase 6, and on which node. `docs/runs.md` no
    longer names `rl-operator` (2026-12-22): the drills are sent by `project43-rl-operator` or
    `project44-rl-operator`, to nodes tagged `Project = project43` or `project44`. `rl-tool-live` looks
    for `RlLiveTarget = true` since 2026-12-23 (`project47`, step 13), and the workflow, since open
    point 13, for `Project = project44`.*
12. The drill and agent commands of Briefs 3, 4 and 7 are placeholders in the run book (`<drill start>`,
    `<drill reset>`, `<agent run>`). *(The drill commands are in `docs/runs.md`, step 2.)*
13. The node tag. *Decided 2026-12-23 (owner), in the repository: a variable `node_tag`, default
    `project44`, in `bootstrap/` and `infra-approval/`, for the write path only. `approval/check.py`
    looks for the one running instance with `Project = <node_tag>` (`NODE_TAG`; a missing or malformed
    value is no target, and EC2 is not asked), and `rl-approval-flow` sends `rl-runbook` only to
    instances with that tag. `project_tag` stays the tag of the lab's own resources, and a validation in
    both roots refuses it as `node_tag`; `tools/tests/test_node_tag.py` keeps both defaults and the
    golden condition equal, and the run book compares the two values in AWS before run 1. Brief 3's node
    (`Project = project43`) and any instance tagged `Project = aws-reliability-lab` are out of reach of
    `rl-runbook` (`tools/check_golden.py`). In AWS only after the owner applies `bootstrap/` and
    `infra-approval/`; between the two applies no run can send `rl-runbook` to any node, as the tag the
    function looks for and the tag the role may send to differ.*
    Still open, the read path. `project47` step 13 gives it a tag of its own, `RlLiveTarget = true`,
    which the `project43` and `project44` nodes carry during live runs. Pull request #38 (merged
    2026-12-23) brought over its `rl-tool-live` part: the role may send only to such nodes, and a case
    in `tools/check_golden.py` keeps `rl-approval-flow` off a node that has only that tag. The live tool
    function here still finds its targets by `Project = aws-reliability-lab`
    (`gateway/functions/live/handler.py`, `LAB_TAG`). *Done in `project47` (2026-12-24, read only):
    its `17c93cb` makes the function look for `RlLiveTarget = true` (`LIVE_TAG`), and the deployed
    `rl-tool-live` was last changed on 2026-12-24 at 11:33 UTC, after the owner's apply of `infra/`
    there. This tree's copy of the function comes over with the next Brief 7 pull request. A node for
    a full live run carries `Project = project44` and `RlLiveTarget = true`.*
14. The node's lifetime. The workflow `session` of `project44` starts and stops Brief 4's node, and the
    owner approves each run in its environment `infra`. Its reaper removes the node at 23:00 and
    02:00 UTC, so a run, with its wait for a decision (30 minutes at most), must end before the next
    reaper run. *(checked 2026-12-23)*
15. The drills (open point 12). Brief 4's `tools/drill.py` runs a drill in one call (inject, wait for
    the alert, cleanup, verify), so the fault would be gone before a decision. Phase 6 sends the steps
    one at a time: the document `project44-rl-drill` with `Drill` `silent-stop` (run 1) or `disk-full`
    (run 2) and `Step` `inject`, later `cleanup`, as `project44-rl-operator`. Those two calls become
    `<drill start>` and `<drill reset>`. The Windows `~/.aws/config` has no profile for that role yet;
    Brief 4's bootstrap output prints it. `disk-full` fills `/var/lib/rl-drill`, a path that
    `release-deleted-file` accepts. *(checked 2026-12-23)*
    Prepared (2026-12-23, read only, nothing run): `terraform.exe output -raw operator_aws_config` in
    `project44/infra/bootstrap` prints the profile block, and the role's trust asks for no MFA. Each step
    is one command of `project44-rl-drill` on the node tagged `Project = project44`, then a wait for its
    invocation. `project44-rl-evidence` with `Profile=alerts` shows the alert: `BackupTooOld` fires about
    16 minutes after the last backup once the timer is stopped, `DrillFilesystemAlmostFull` about two
    minutes after `disk-full`. `<agent run>` is `tools/triage.py` of `project47` with `--alert`, run by the owner; it
    records the answer under `results/agent/` and prints no proposal ID (open point 17). The alert names
    differ: Brief 4 says `BackupTooOld`, the lab's cases say `DatabaseBackupStale`; check which one the
    agent is given before run 1. *(Runs: the live records carry
    `NodeFilesystemAlmostFull`. No record shows which name the agent was given in run 1.)*
16. The evidence of run 1. `rl-evidence` answers `backup_status` with `kubectl get cronjobs,jobs` only
    (`infra/documents/rl-evidence.yaml`), while Brief 4's backup is the systemd timer `rl-backup.timer`
    (`project44`, ADR 0004). The evidence of the `silent-stop` run therefore says nothing about the
    stopped timer, and the agent may escalate instead of proposing `rerun_backup_job`. Decide:
    `backup_status` also reads the timer with read-only `systemctl` calls, a change of Brief 6's
    document in `project47`, applied with `infra/` there (recommended); or run 1 goes as it is, and an
    escalation is its finding. *(checked 2026-12-23)*
    Prepared (2026-12-23, read only): `project47`'s test of the evidence document forbids the string
    `systemctl ` anywhere in the script (`gateway/tests/test_evidence_document.py`), so the recommended
    option also loosens that guard; a stricter test would allow only one `systemctl show` helper with a
    fixed property list. A stopped timer may be unloaded, so the signal is `ActiveState=inactive` with
    `UnitFileState=enabled`, not the time of the last run. The change is not enough on its own: the live
    tool must first read Brief 4's node (open point 13), and the run book of `backup_stale` describes a
    CronJob, so the agent may still escalate.
    *Done in `project47` (2026-12-24, read only): its `7a968fd` makes `backup_status` read
    `systemctl show rl-backup.timer rl-backup.service` with a fixed property list, the last lines of
    `/var/lib/rl-backup/runs.jsonl` and the `rl_backup_` metrics, and its test allows `systemctl show`
    and no other sub-command; `a399ca2` measures a late backup by its schedule in the run book. The
    document `rl-evidence` in AWS is at version 2 with that step. Whether the agent proposes from it is
    what run 1 shows.* *(Run 1: the agent did not propose; it answered `no_action`, README.md.)*
17. The live proposal. The agent of `project47` does not call `proposal___submit_proposal`, and the
    model is never offered it (the comment above `OPTIONAL_TOOLS` in `agent/mcp_client.py`, `project47`
    at `6df9957`). No `live` proposal can exist, and runs 1 to 5 and both extra runs wait for one.
    Decide: the agent's code submits an answer that passed its checks and the policy (recommended: the
    model never chooses to write, as it never chooses `source`), or the model is offered the tool.
    Either is a change in `project47` and a release that the owner approves. *(checked 2026-12-23)*
    Prepared (2026-12-23, read only, design only): the call belongs in `agent/runtime_app.py` after the
    triage returns (not in `agent/core.py`, so local and replay runs never submit), only when the answer
    has no violation and its class is `runbook_step` or `propose_pr`. It sends the checked fields, leaves
    out empty ones and never sends an origin. A refusal or a timeout is recorded beside the triage,
    never raised. Two questions for the owner: submit only when the operator asks for it in the call
    (recommended: otherwise drill and kill-switch runs fill the limit of three open requests), and
    accept that the gateway's application log keeps the request, the agent's `summary` included, for
    7 days (it conflicts with the live check O2 as written). *The second question is gone: `project47`
    `5114802` leaves the message bodies out of the live gateway's application log. The call itself is
    still open: the agent on `project47` main at `7b073d1` does not call the tool (2026-12-24).*
    *Closed (2026-12-26): done in `project47` (pull requests 55, 57, 58): the agent's code submits a checked
    answer when the operator asks; the endpoint `live` serves runtime version 5. The first `live` proposal
    was made on 2026-12-27.*
18. `bootstrap/` from `project47`. Its `bootstrap/` has none of the four Brief 8 roles, and the
    state is shared: a plan there destroys them and changes back what Brief 8 changed in `rl-apply`,
    `rl-plan`, the gateway roles and `rl-operator`, and the `project47` step 13 port in
    `rl-tool-live`. Its `tools/apply.py` refuses that plan unless `--allow-destroy` is given; a
    plain `terraform apply` there would not. Until Brief 7 comes over, a role change of Brief 7
    cannot be applied from `project47` without that loss. Decide, before the next such change: bring
    Brief 7 over first, or apply that change from here (CLAUDE.md allows Brief 8's roles only).
    *(checked 2026-12-23)* Compared on 2026-12-23 (`project47` `origin/main` at `ea94ec7`): the templates
    and golden files of `rl-apply`, `rl-plan`, `rl-gateway-cases`, `rl-gateway-live`, `rl-operator` and
    `rl-tool-live` (pull request #38) differ, and the four Brief 8 roles exist here only; `project47`
    has nothing that this tree lacks. The destroy refusal does not catch the in-place changes of the six shared roles. The simplest
    option is to apply `bootstrap/` only from here until Brief 7 comes over, with each Brief 7 role
    change brought over first; it needs a wider rule in CLAUDE.md, which is the owner's.
    *Decided (owner, 2026-12-24): that option. CLAUDE.md now says it, and `project47`'s CLAUDE.md is to
    say that `bootstrap/` is not applied from there. A written rule only: nothing stops a plain apply
    there.*

Plan written 2026-12-14, revised 2026-12-16 after Briefs 5b, 6 and 7 appeared. Facts marked
*(checked <date>)* were read on that day: AWS documentation, the read-only profile `default`,
`gh` with GET calls, and the trees of `project45b`, `project46` and `project47`.

---

## 0. Target picture

```
 rl-triage, rl-agent (dev)          rl-agent (live)                     Owner laptop
        │ MCP tools/call                  │                             ┌──────────────────────────┐
        ▼                                 ▼                             │ tools/approve.py         │
 ┌─ rl-tools-cases ─┐            ┌─ rl-tools-live ──┐                   │ profile rl-approver      │
 │ Cedar: permit    │            │ Cedar: permit    │                   │ list, show, approve,     │
 │ proposal___      │            │ proposal___      │                   │ reject                   │
 │ submit_proposal  │            │ submit_proposal  │                   └────────────┬─────────────┘
 └────────┬─────────┘            └────────┬─────────┘                                │
          ▼                               ▼                 SendTaskSuccess / SendTaskFailure
 Lambda rl-proposal-dev          Lambda rl-proposal-live    (+ SHA-256 of what was shown)
 ORIGIN=dev  (Terraform)         ORIGIN=live (Terraform)                             │
          └───────────────┬───────────────┘                                          │
                          ▼ StartExecution, name = <origin>-<hash>                    │
 ┌──────────────────── Step Functions rl-approval (Standard) ────────────────────────▼─────────┐
 │ Init → Validate → Record → WaitForDecision ─approved→ RecordDecision → CompareHash          │
 │   → ReadKillSwitch → ActionClass? ─propose_pr→ RecordForHuman                               │
 │                                   ─runbook_step→ ResolveTarget → DryRun loop                │
 │                                   → OriginIsLive? ─live→ Execute loop → Verify loop         │
 │ every refusal, rejection, timeout, error, dev stop ──────────────────→ RecordOutcome        │
 └────────┬───────────────────────────┬───────────────────────────────┬────────────────────────┘
          ▼                           ▼                               ▼
 DynamoDB rl-proposals        S3 rl-audit-<acct>-eu-north-1    SSM document rl-runbook → k3s node
 proposal, token, status      versioning, Object Lock          Step: restart-backup-timer,
                              governance, 7 days                     release-deleted-file
                              audit/<date>/<id>/<seq>-<state>   Mode: dry-run, execute, verify
```

GitHub Actions tests the workflow definition (graph test), every `rl-*` SSM document (parameter
test) and the code without AWS. No approval happens in GitHub, and the AI assistant never approves
(decision A3).

---

## 1. Where things stand *(checked 2026-12-16)*

| Fact | Consequence for this plan |
|---|---|
| Brief 5b (`project45b`) runs Terraform in GitHub Actions through a GitHub OIDC provider. The account has had that provider since 2026-12-14; it belongs to `projekt41`. CI roles live under `/rl/ci/` (`rl-ci-plan`, `rl-ci-apply`). | The SCP no longer blocks OIDC. Brief 8 keeps its CI without AWS access anyway (decision C1); if that changes, it is an ADR naming one job and one role, as Brief 7's ADR 0007 does. |
| Brief 6 (`project46`): `bootstrap/` applied (roles `rl-plan`, `rl-apply`, `rl-triage`, `/rl/rl-gateway-cases`, `/rl/rl-tool-cases`), one inline policy per role from `bootstrap/policies/<role>.json.tftpl` with a golden file; `infra/` applied: buckets `rl-evidence-<acct>-eu-north-1` (keys `cases/c<NNN>/<profile>.txt`, later `live/<sha256>.txt`) and `rl-artifacts-…`, the cases gateway `rl-tools-cases-*`. Session B (live gateway, policy engine, kill switch `/rl/agent/enabled`, `rl-tool-live`) is not applied yet. | Brief 8 reuses `rl_common/` (schema 2, policy table, evidence IDs), the golden-file rule for roles, `tools/package_lambda.py` and `tools/apply.py`. Phases 4 and 6 wait for Brief 6 Session B. |
| Brief 7 (`project47`): Session A started 2026-12-16. `rl-agent`, the endpoint `live`, the takeover of `rl-operator` (decision D8 there) are not built. IAM has no `rl-agent`, `rl-operator`, `rl-tool-live` or live gateway role. | The live runs of Phase 6 and the `rl-operator` change of step 0 wait for Brief 7. |
| Briefs 3 and 4 (node, drills, `rl-drill`, `rl-evidence`, `rl-backup.timer`) are not running in this account. | Phase 6 needs a node with the drills. Until then the runbook is tested by `shellcheck` and by unit tests of the state machine only. |
| Schema 2 (`rl_common/schema.py`): fields `schema_version`, `alert`, `root_cause`, `confidence`, `evidence_ids`, `action_class`, `runbook_step`, `revert_commit`, `summary`; `additionalProperties: false`. `runbook_step` is one of the stand-in names `release_deleted_open_files`, `rerun_backup_job`. An evidence ID is the SHA-256 of the exact text a tool returned. | The brief's SSM values (`release-deleted-file`, `restart-backup-timer`) differ from the schema's step names: decision P2 maps them. |
| `aws_devops` (private repository, last exercise 2026-11-19) holds the access keys of the IAM users `gha-plan`, `gha-apply` and `gha-push` as GitHub secrets; `gha-apply` reaches `github-actions-apply` with `AdministratorAccess`. Rulesets and environment protection are not available for private repositories on the GitHub Free plan. | Not part of this brief, but it bypasses every control here. Owner's call, section 4 "Before Phase 1". The security agent reports it in every review (section F). |
| AgentCore Gateway and Policy are available in Europe (Stockholm) *(checked 2026-12-14)*. `states:SendTaskSuccess` and `SendTaskFailure` have no resource types. Step Functions: 4 000 state transitions per month Always Free. | As in the first version of this plan. |
| Account: Free plan, plan ends **2027-05-09**; SCP allows only `eu-north-1`. | Object Lock in governance mode, 7 days. |

---

## 2. What Brief 8 takes from Briefs 1–7, and the order

| From | Interface Brief 8 relies on | State |
|---|---|---|
| Brief 6, `rl_common/` | `schema.py` (schema 2), `policy.py` (`ALLOWED`, `MIN_CONFIDENCE`, `apply()`), `evidence.py` (`prepare()`, `evidence_id()`), `redact.py`; standard library only at module level | done |
| Brief 6, `bootstrap/` | role templates, golden files, `tests/roles.tftest.hcl` rules (no wildcard actions, `"*"` only for listed actions with `aws:RequestedRegion`, `s3:ResourceAccount` on every S3 statement), `tools/update_golden.py`, `tools/check_golden.py` | done |
| Brief 6, `infra/` | evidence bucket and its key layout; the cases gateway; Session B: the live gateway, the policy engine, the kill switch | done (state under `project47/`): `rl-tools-cases` and `rl-tools-live` READY, the policy engine `rl_tools` ACTIVE, the kill switch `/rl/agent/enabled` present (checked 2026-12-22) |
| Brief 6, tools | `tools/package_lambda.py` (reproducible zip, standard-library check), `tools/apply.py` (owner's apply) | done |
| Brief 7 | `rl-agent` on the live gateway; `rl-operator` in `bootstrap/` | `rl-operator`: done, with no takeover (open point 11): Brief 7's own role, in `bootstrap/` since the port of 2026-12-21, with Brief 8's Deny part since 2026-12-22. `rl-agent`: the runtime `rl_agent` exists, endpoint `live` at version 2 (READY, checked 2026-12-22). Live proposals since 2026-12-27 (open point 17) |
| Briefs 3–4 | Brief 4's node, tag `Project = project44` (`node_tag`, open point 13), `rl-backup.timer` and `rl-backup.service`, the drills "deleted file held open" and `silent-stop`, documents `rl-drill` and `rl-evidence` | used in the disk runs of 2026-12-27 to 29; the `silent-stop` run is not done (README.md) |

**Order.** Phases 1–3 and 5 need none of the open items and start now. Phase 4 needs Brief 6
Session B. Phase 6 needs Briefs 3, 4 and 7. When Brief 7 ends, its tree comes over in one pull
request; the Brief 8 files are new paths, so the merge touches only `bootstrap/`, `pytest.ini`,
`CLAUDE.md`, `README.md`, `.claude/`, the workflows, `.gitignore`, and `tools/package_lambda.py`
with its test (two new zips; the cases zip now carries every `rl_common` module).

**Brief 7 brought over (2026-12-17).** One pull request brought `project47` at `016726a` over, on the
base `project46` at `78c1b83` (Brief 6 B1 to B3, already here): Brief 6 B4 and B5 (the offline decision
matrix, vended logs), the agent code `agent/`, the root `infra-agent/`, the roles `rl-agent`,
`rl-ci-agent-plan` and `rl-ci-agent-deploy`, the managed policy `rl-agent-stack`, the workflows
`agent.yml` and `package.yml`, and ADR 0007. Why now: the state of `bootstrap/` is shared, so a plan
from a tree without these roles would destroy them. What is **not** brought over: the state move of
Brief 7 decision D7 (`4da20da`, state prefix `project47` and the tag `Repo = project47`): it is merged
when the owner moves the state, and then this tree takes it (done, see the next note). What
was decided while merging: `CLAUDE.md` and the reviewer rules keep this brief's rules and add the agent
rules and the Brief 7 role checks; CI here keeps no AWS access (the two CI roles trust the repository
`project47`, and no job of theirs is brought over); the wildcard-resource list of the roles test has
twenty actions (the twentieth, `states:ValidateStateMachineDefinition` for the apply role, was found by the first apply of `infra-approval/`); the "only gateway roles invoke a function" assertion is back, with
`rl-approval-flow` as the one other holder (the Brief 8 audit-bucket assertion had replaced it).

**State move taken over (2026-12-17).** The owner moved the states of `bootstrap/` and `infra/` to
`project47/bootstrap` and `project47/infra` (the old `project46/bootstrap` key holds a delete marker
since 18:09 UTC) and applied `bootstrap/` from `project47` with its commit `4da20da`. A plan from this
tree against the old key therefore saw an empty state and wanted to create all 62 resources. The
follow-up pull request takes `4da20da` over: `state_prefix = project47`, the tag `Repo = project47` in
`bootstrap/` and `infra/` (the deployed value), `rl-plan` reading exactly the two keys plus
`project48/infra-approval`. The local `bootstrap/backend.hcl` must name
`project47/bootstrap/terraform.tfstate`. Not taken over: `4715a07` (the OIDC jobs).

---

## 3. Decisions fixed up front

### Repository and pipeline

| # | Topic | Decision | Why |
|---|---|---|---|
| G1 | Repository | Copy of `project47` at `ba1c969`, fresh history. Public, ruleset `main-protection`, rebase merges, SHA-pinned actions, English files, the `public-repo-security` agent before every push. | The owner's choice on 2026-12-16; the series' pattern. |
| G2 | Where things live | `bootstrap/`: the four new roles and the changes to `rl-plan`, `rl-apply` and the gateway roles, as templates with golden files. Owner applies with `tools/apply.py`. New root `infra-approval/` (state key `project48/infra-approval`): document, table, bucket, functions, state machine, gateway targets, Cedar policy. Owner applies as `rl-apply`. | Step 0 of the brief is the permissions pull request, applied before anything that needs it. A root of its own keeps Brief 6's `infra/` untouched, as Brief 7 does with `infra-agent/`. |
| G3 | Required check | New workflow `checks.yml` with **no path filter**: the graph test, the SSM parameter test, the approval unit tests, `shellcheck` on the runbook, `terraform test` of `infra-approval/`. Its last job `checks` depends on all others and becomes a required status check. | The graph test is one of the three controls. A path-filtered workflow cannot be required. |
| G4 | Lambda code | Python 3.12. Workflow functions in `approval/`, the gateway target in `gateway/functions/proposal/`, shared code in `rl_common/`. Zips by `tools/package_lambda.py` (extended), built on Linux only. | Brief 6's rules: standard library at module level, reproducible zips, no CR line ends. |
| C1 | CI and AWS | No AWS access from CI. | Nothing in this brief needs CI to reach AWS; an approval must never happen there. |

### Runbook

| # | Topic | Decision | Why |
|---|---|---|---|
| R1 | Document | `rl-runbook`, schema 2.2, one `aws:runShellScript` step, content in `infra-approval/ssm/rl-runbook.yaml`. Parameters `Step` and `Mode` only, both with `allowedValues`; in the script each is used once, single-quoted. The script is one `case "$STEP:$MODE"`; an unknown pair exits 2. | SSM substitutes parameters as text; `allowedValues` is what stops a shell injection. |
| R2 | `restart-backup-timer` | dry-run: unit state, last result, next run; change nothing. execute: `systemctl reset-failed rl-backup.service`, `enable` and `restart rl-backup.timer`, then one `systemctl start rl-backup.service`. verify: timer active with a next run, and the last service run `Result=success`. | It is the fix for `backup_stale` (schema step `rerun_backup_job`): the alert clears only after a good backup. Safe twice: one extra dump. |
| R3 | `release-deleted-file` | Candidates: open files with link count 0 under the fixed prefixes `/var/log/` and `/var/lib/rl-drill/`, larger than 50 MiB, found through `/proc/<pid>/fd`. dry-run: list them. execute: truncate each through `/proc/<pid>/fd/<n>`; nothing is killed. verify: no candidate left and the file system below 90 %. | A second run finds nothing. No path or PID ever comes from the proposal. The prefix list must match the Brief 3 drill. |
| R4 | Pinning | `SendCommand` carries `DocumentHash` (from the Terraform resource), `DocumentHashType = Sha256` and `Comment = <proposal id>`. | Only the reviewed content runs; the SSM history ties each command to a proposal. |
| R5 | Target | Resolved after approval: exactly one running instance with `Project = <node_tag>` (`project44`, Brief 4's node; open point 13). None or several → "no action". | The node is recreated every session; an instance ID from a proposal could be anything. Until 2026-12-23 it was the live tool's tag, `aws-reliability-lab`; now only the node with `rl-backup.timer` can receive `rl-runbook`. |

### Proposal entry

| # | Topic | Decision | Why |
|---|---|---|---|
| P1 | Two functions | `rl-proposal-dev` (`ORIGIN=dev`) is the target `proposal` on `rl-tools-cases-*`; `rl-proposal-live` (`ORIGIN=live`) on `rl-tools-live-*`. Same zip. The tool input is a schema 2 proposal. An AgentCore tool schema has only `type`, `properties`, `required`, `items` and `description` (botocore `SchemaDefinition`), so it cannot say `additionalProperties: false`: the function refuses every field schema 2 does not name, `origin` included, and a test proves it. Each gateway role may invoke only its own function. | The caller cannot set the origin. |
| P2 | Step map | `rl_common/runbook.py`: `rerun_backup_job → restart-backup-timer`, `release_deleted_open_files → release-deleted-file`, and the allowed step per root cause (`backup_stale → rerun_backup_job`, `disk_full_deleted_open → release_deleted_open_files`). Schema 2 stays unchanged. | Changing the enum of schema 2 would invalidate Brief 6–7 recordings. The approver sees both names. |
| P3 | Extra rules over schema 2 | `alert` not null; `action_class` is `runbook_step` or `propose_pr`; the step or the commit is not null; `policy.apply()` gives no violation; the step is the one allowed for the cause. | Schema 2 allows nulls for migrated Brief 5 proposals; a change request may not. |
| P4 | Evidence | `live`: every ID must be the key `live/<id>.txt` and the SHA-256 of its body must equal the ID. `dev`: every ID must equal `evidence_id(prepare(text))` of one of the case files `cases/c???/*.txt`. Up to 10 IDs, each at most 64 KiB. The text shown to the approver is that text. | The evidence ID is a content hash, so no object versions are needed: the bytes are bound by the ID itself. |
| P5 | Kill switch | Read with every submission, without a cache. `true` exactly means enabled; anything else, a missing parameter or a read error means disabled. | Fail closed. |
| P6 | Execution name | `<origin>-` + first 32 hex of SHA-256 over alert, root cause, step (or commit) and `floor(epoch / 600)`. The input is built without timestamps. `ExecutionAlreadyExists`, or a start date older than 5 s in the answer, is returned as `duplicate`. | The brief's dedup key; the origin prefix keeps a dev test from blocking a live proposal. A bucket boundary can let two through; P7 bounds that. |
| P7 | Open cap | `ListExecutions` with status `RUNNING`; three or more → refuse. | Best effort (eventually consistent); the README says so. |
| P8 | Cedar | Live gateway: permit `proposal___submit_proposal` for `rl-agent`; cases gateway: for `rl-triage` and `rl-agent`; both only when `context.input.action_class` is `runbook_step` or `propose_pr`. Same principal form as Brief 6's policies. | `escalate` and `no_action` need no change request. |

### Workflow

| # | Topic | Decision | Why |
|---|---|---|---|
| W1 | Definition | Standard type, JSONata. `infra-approval/statemachine/rl-approval.asl.json`, rendered by `templatefile`; the test renders the same placeholders. A first `Init` state assigns every variable. No `Parallel`, `Map` or nested execution. | Express has no task token. Variables keep the approver's data apart from the record (W3). A flat graph keeps the graph test sound. |
| W2 | Timeout | Variable `approval_timeout_seconds`, default 1800, validation 60–3600. Never from the proposal. | An agent must not choose how long a human has. |
| W3 | Decision data | `WaitForDecision` assigns its result to `$decision`. `$record` is assigned only by `Init` and `Validate`; the graph test checks both. | The approver's JSON can never change what gets executed. |
| W4 | Ways out | `WaitForDecision` catches `Rejected`, `States.Timeout` and `States.ALL`, each to `RecordOutcome` with action `none`. No `Retry` on the wait, none on `SendExecute`. | A timeout must end in "no action", with its own reason. |
| W5 | Roles | `rl-approval-flow` (trusted by `states.amazonaws.com`, `aws:SourceArn` = this state machine): invoke `function:rl-approval-*`, `ssm:SendCommand` on `document/rl-runbook` and tagged instances, `ssm:GetCommandInvocation`. `rl-approval-fn` (the functions): the table, `s3:PutObject` on `audit/*`, read evidence and kill switch, `ec2:DescribeInstances`. `rl-proposal-fn`: start and list executions of this one state machine, read evidence and kill switch. `rl-approver`: `SendTaskSuccess`, `SendTaskFailure` on `"*"`, read the table, the evidence and the execution. *(2026-12-22: the role has no `states:Describe*`, so it does not read the execution; open point 7.)* | The brief's role list; functions get their own role so the state machine role stays readable. |
| W6 | SSM loop | Per mode: `Send<Mode>` → `Wait<Mode>` 5 s → `Get<Mode>` (retry while the invocation does not exist yet) → `<Mode>Done?` (`Pending`, `InProgress`, `Delayed` → loop, at most 24 rounds) → `Record<Mode>` → `<Mode>Ok?`. | The SDK integration returns when the command is accepted, not when it finishes. |
| W7 | Functions | `rl-approval-validate`, `rl-approval-register` (stores the task token, status `WAITING`), `rl-approval-check` (hash, kill switch, target), `rl-approval-record` (table and audit record). | Small functions over one shared `rl_common`. |
| W8 | Decision content | *(added 2026-12-16)* After `RecordDecision`, the choice `Approved?` needs `$decision.decision = 'approved'`; anything else ends as `not_approved`. It is one more cut edge in the graph test. | `SendTaskSuccess` alone is not an approval: a success with `"rejected"` or no decision must not run anything. |
| P9 | Finding dev evidence | *(added 2026-12-16)* The functions cannot list the evidence bucket. `tools/build_case_index.py` builds ID → key from `cases/` and `case_map.yaml`, and `tools/package_lambda.py` packs it as `rl_common/case_index.json` (gitignored). Cases that share a file word for word share an ID; the first key is used, and it gives the same text. | No `s3:ListBucket`; the index comes from the same files the upload sends. |
| A5 | Layout of the shown text | *(added 2026-12-16)* Every line of evidence and of the summary starts with `"| "`; section lines start with `"=="`. | A line inside the evidence cannot pass for the end of a section. |

### Approval

| # | Topic | Decision | Why |
|---|---|---|---|
| A1 | What is hashed | `rl_common/render.py`: one `render(record, texts) → bytes` for the workflow and `approve.py`. Order: one header line (ID, origin), the evidence texts, the policy result (alert, cause, class, schema step and SSM step or commit, verdict), the agent's text (`summary`, `confidence`). Hash = SHA-256 of exactly those bytes. `Validate` stores it; `CompareHash` reads the evidence again and compares its own result and the record's with `--shown`. | "What was shown" and "what is hashed" are the same bytes; facts before the model's argument. |
| A2 | Terminal safety | `rl_common/sanitize.py`: a fixed list of code points (C0 except newline and tab, DEL, C1, soft hyphen, ALM, U+180E, U+200B–U+200F, U+2028–U+202E, U+2060–U+206F, U+FEFF, U+FFF9–U+FFFB, tags U+E0000–U+E007F) becomes `<U+XXXX>`; bytes that are not UTF-8 become `<0xNN>`; CRLF becomes LF first. | A fixed list, not `unicodedata`, so Lambda and the laptop give the same bytes on any Python version. A marker shows the approver something was there. |
| A3 | Who approves | `rl-approver` trusts only `approver_principal_arns` (owner IAM users, never `claude-ro`) and requires MFA, unless the owner sets `approver_require_mfa = false` (this lab does, 2026-12-17; then the approval is a procedure and `.claude/settings.json` is the only technical barrier for the assistant). `.claude/settings.json` denies `rl-approver`, `approve.py approve|reject`, `send-task-*`, `send-command`, `start-execution`, `bypass-governance`. | With MFA the approval needs a factor only a human holds; without it, only the deny list stands between the assistant and the approval. |
| A4 | CLI | `approve` needs `--reason` and `--shown`, `reject` needs `--reason`. `approve` sends what the human typed even if it differs from what `show` prints now (it warns): the workflow is the control. | The acceptance check "a wrong hash executes nothing" tests the workflow, not the CLI. |

### Audit

| # | Topic | Decision | Why |
|---|---|---|---|
| U1 | Bucket | `rl-audit-<acct>-eu-north-1`: Object Lock at creation, versioning, default retention `GOVERNANCE` for `audit_retention_days` (7), SSE-S3, public access blocked, TLS only. Bucket policy: deny `s3:BypassGovernanceRetention`, `s3:DeleteObject`, `s3:DeleteObjectVersion` to every principal except `rl-apply`; deny `s3:PutObject` to every principal except `rl-approval-fn`. Lifecycle expires after retention + 1 day. | Removable lab; the bucket policy also covers `rl-ci-apply` without touching `project45b`. |
| U2 | Writer | `rl-approval-fn` only, `PutObject` with `ChecksumAlgorithm=SHA256` and `IfNoneMatch="*"`, `ExpectedBucketOwner`. | Object Lock needs a checksum; the conditional write refuses a second write to a key. |
| U3 | Record | Key `audit/<start date>/<proposal id>/<seq>-<state>.json`. Fields: proposal ID, execution ARN, `seq`, state, time, origin, data, `prev_sha256` (64 zeros for the first). The last record carries `count`. The chain state travels in `$chain`. | The SHOULD item costs nothing if the format has it from the first record. |
| U4 | In the repository | `results/approval/<date>/`: the run table, redacted records, the SSM command history, the negative checks; account ID as `<ACCOUNT_ID>`, approver as `<approver>`. | The bucket empties after a week; the public repository keeps the proof. |

---

## 4. Prerequisites and owner-only tasks

The AI never does these.

### Before Phase 1
- [ ] Decide what happens to the `aws_devops` keys (section 1). Finished exercise: deactivate, then delete the three access keys and the GitHub secrets. Still in use: move `aws_devops` to the OIDC provider of `projekt41` first.
- [x] Create the public repository `pdobesh/project48` with the ruleset `main-protection`, after a PASS of the security agent. After the first green run, add `checks` as a required status check.
- [x] An IAM user for approvals with a virtual MFA device (or the existing admin user with MFA). Its ARN goes into `bootstrap/terraform.tfvars` as `approver_principal_arns`. *(2026-12-17: the owner chose no MFA for this lab: `approver_require_mfa = false` in the tfvars; the approver is the existing admin user. See `docs/oversight.md`.)*

### During the work
- [x] Review and apply the permissions pull request in `bootstrap/` (Phase 1).
- [x] Add `[profile rl-approver]` with `mfa_serial` to `~/.aws/config` (Terraform prints the block). *(2026-12-22: added from `terraform output -raw aws_config_snippet` in `bootstrap/`, without `mfa_serial` as MFA is off.)*
- [x] Apply `infra-approval/` as `rl-apply` (Phases 2–4).
- [ ] The six runs of Phase 6. The owner types every `--reason`. *(2026-12-29: runs 2 to 6 and the extras 7 and 8; run 1 not done.)*
- [ ] Read the session cost in Billing the next day. *(2026-12-29: the owner chose not to.)*
- [ ] Decide the guard-rail notes of the doc review of 2026-12-22. Claude changes `CLAUDE.md`,
  `.claude/` and the security agent's prompt only when asked. `.claude/settings.json` has no deny for
  `tools/open_pr.py`, `python -m agent.propose` or `tools/kill_switch.py`. Its patterns for the
  `rl-apply`, `rl-operator` and `rl-approver` profiles expect a space after `--profile`, and its
  patterns for an approval or a rejection expect the sub-command right after the script's name, while
  the profile option goes before it; so they miss spellings the tools accept, an approval included.
  With MFA off, the settings are what keeps the agent from approving (security agent, WARN,
  2026-12-23): close the gap before Phase 6 makes live proposals. *Narrowed 2026-12-24 at the owner's
  request: the settings now deny those tools and more spellings, for Bash and PowerShell, and
  `tools/tests/test_settings_denies.py` keeps the denied cases. Name patterns cannot cover every
  spelling; the control that does not depend on spelling is `approver_require_mfa = true`, the
  owner's choice before Phase 6.* `CLAUDE.md` says the apply role
  has no IAM write but `iam:PassRole`, while it also holds `iam:CreateServiceLinkedRole`, and that
  every S3 statement carries `s3:ResourceAccount`, while the Deny statements carry none. The security
  agent's prompt still says that `rl-approver` has MFA and that `rl-operator` may send `rl-drill` and
  `rl-evidence`. *(2026-12-29: the wording in `CLAUDE.md` and in the security agent's prompt is unchanged,
  and `approver_require_mfa` stayed `false` for the runs.)* *(2027-01-01: the wording in `CLAUDE.md` and in
  the security agent's prompt is fixed, at the owner's request.)*

### After the brief
- [ ] Remove the lab: wait 7 days and destroy, or destroy as `rl-apply` with `audit_force_destroy = true` (governance bypass). Record which one in the README. *(Decided 2026-12-29: wait, and destroy from 2027-01-06.)*

---

## 5. Repository layout (additions to the Brief 6/7 tree)

```
.
├── .github/workflows/checks.yml       # every PR, no path filter, no AWS
├── approval/                          # workflow functions (handlers) and their tests
│   ├── validate.py  register.py  check.py  record.py  aws.py  ssm_rules.py
│   └── tests/                         # test_state_machine_graph.py, test_ssm_documents.py, handlers,
│                                      #   test_proposal_policies.py (the Cedar permits)
├── gateway/functions/proposal/handler.py  tool.json   # submit_proposal (rl-proposal-dev, rl-proposal-live)
├── rl_common/
│   ├── runbook.py                     # P2
│   ├── sanitize.py  render.py         # A1, A2
│   ├── proposal.py                    # P3, P6: extra rules and the execution name
│   ├── evidence_store.py              # P4: find and read the evidence a proposal cites
│   └── audit.py                       # U3
├── bootstrap/policies/                # + rl-approval-flow, rl-approval-fn, rl-proposal-fn, rl-approver;
│                                      #   rl-apply, rl-plan, rl-gateway-* changed; rl-operator part
├── infra-approval/
│   ├── providers.tf  variables.tf  main.tf  ssm.tf  statemachine.tf  functions.tf  audit.tf  table.tf
│   ├── proposal.tf                    # Phase 4: the two functions, the targets, the Cedar permits
│   ├── notify.tf  outputs.tf          # the e-mail when a proposal waits; the outputs
│   ├── ssm/rl-runbook.yaml  statemachine/rl-approval.asl.json  policies/rl-audit.json.tftpl
│   ├── policies/{cases,live}_submit_proposal.cedar.tftpl
│   └── tests/approval.tftest.hcl
├── agent/propose.py                   # Phase 4 checkpoint: one dev proposal through the cases gateway
├── tools/approve.py  audit_pack.py  open_pr.py  check_ssm_docs.py  check_state_machine.py
│         check_negative.py  build_case_index.py  dev_proposal.py  redact_ssm_commands.py
├── results/approval/<date>/
└── docs/oversight.md  docs/runs.md  docs/adr/0008-approval-workflow.md
```

---

## 6. Phases

**Can run now** (no AWS): Phases 1–3 and 5 as code with tests. **Waits:** Phase 4 for Brief 6
Session B; Phase 6 for Briefs 3, 4 and 7.

### Phase 0 — Prerequisites (owner)
Section 4. **Checkpoint:** the `aws_devops` decision is made; the approver user has MFA (or the owner has chosen `approver_require_mfa = false`).

### Phase 1 — Skeleton and the permissions pull request (MUST 0)
1. Copy of `project47` at `ba1c969`; `CLAUDE.md`, `README.md`, guard rails, security agent, `checks.yml`.
2. `bootstrap/policies/`: the four new role templates, changes to `rl-apply` (manage `stateMachine:rl-approval`, `table/rl-proposals`, `function:rl-approval-*`, `function:rl-proposal-*`, the audit bucket with `s3:BypassGovernanceRetention`, `document/rl-runbook`; `iam:PassRole` on `role/rl/*` gains `states.amazonaws.com`), `rl-plan` (read them), the gateway roles (invoke their own proposal function). Golden files and `roles.tftest.hcl` additions.
3. `rl-operator` as a template part (allow `rl-drill` and `rl-evidence` by name, explicit deny on `rl-runbook` for every action that can run or change it), applied after Brief 7's takeover. *2026-12-22: the deny statements only, in Brief 7's own role (open point 11).*
4. `rl-approver` with the comment about `"*"`.

**Checkpoint:** `terraform test` in `bootstrap/` green; golden files match; the owner applied; the policy simulator shows `rl-operator` denied on `rl-runbook`. *Passed 2026-12-22 (progress notes at the top).*

### Phase 2 — Runbook document and the parameter test (MUST 1, 2)
`infra-approval/ssm/rl-runbook.yaml`, `ssm.tf`; `approval/tests/test_ssm_documents.py` written first (every `aws_ssm_document` in every `.tf` loads its content with `file()` from `ssm/<name>.yaml`; every parameter of every `rl-*` document has non-empty `allowedValues` of safe characters or an anchored `allowedPattern` that rejects shell probes; `{{ Param }}` only single-quoted; `rl-runbook` has exactly the brief's values; a fixture with an open parameter fails). `shellcheck` on the extracted script. `tools/check_ssm_docs.py` runs the same rules on the deployed documents.

**Checkpoint:** tests green, the open-parameter fixture red.

### Phase 3 — Workflow, graph test, functions, audit (MUST 5, 6, 7, 9)
1. `approval/tests/test_state_machine_graph.py` first: graph from `Next`, `Default`, `Choices[].Next`, `Catch[].Next`; exactly one state sends `Mode = execute` (`SendExecute`); each of these edges is a cut edge for reaching `SendExecute`: `ValidOk?` valid, `WaitForDecision` Next, `HashMatches?` match, `AgentEnabled?` enabled, `DryRunOk?` success, `OriginIsLive?` live; no `SendExecute` reachable from a `Catch` of the wait; literals `live` and `runbook_step` on `$record`; `record` assigned only by `Init` and `Validate`; the wait uses `.waitForTaskToken`, has `TimeoutSeconds`, no `Retry`. Mutations of the real definition (a catch to the dry run, a default to `SendExecute`, a second execute, the origin from `$decision`, a retry on the wait, a `Parallel`) must each fail.
2. The definition; the four functions; `rl_common` additions with unit tests on stubbed clients.
3. `infra-approval/`: audit bucket, table, functions, state machine; `terraform test` with a mocked provider (type `STANDARD`, timeout default, Object Lock mode and days, bucket policy denies).

**Checkpoint:** graph test green and every mutation red; `terraform test` green; after the owner's apply, a hand-made put to the audit bucket followed by a delete of that version is refused.

### Phase 4 — `submit_proposal`, targets, Cedar (MUST 3, 4) — needs Brief 6 Session B
Handler and tests (bad schema, class not allowed, missing evidence, switch off, duplicate, fourth open proposal, an `origin` field); targets on both gateways; Cedar policy and its decision table.

**Checkpoint:** `tools/list` shows the tool on each gateway for the right principals; a dev submission waits; the same again returns `duplicate`; the table item has `origin = dev`.

### Phase 5 — `tools/approve.py` (MUST 8)
`list`, `show`, `approve`, `reject` (A1, A2, A4). Tests: the CLI and the workflow give the same hash; an ANSI escape, a carriage return and a bidi override print as markers.

### Phase 6 — Runs and negative checks (MUST 10, 11) — needs Briefs 3, 4, 7
| Run | Origin | Proposal | Decision | Expected |
|---|---|---|---|---|
| 1 | live | `silent-stop` drill → `rerun_backup_job` | approve | DryRun, Execute, Verify |
| 2 | live | disk drill → `release_deleted_open_files` | approve | DryRun, Execute, Verify |
| 3 | live | runbook step | reject | no action |
| 4 | live | `propose_pr` or another step | reject | no action |
| 5 | live | any, timeout 120 s | none | `States.Timeout`, no action; a late `approve` is refused |
| 6 | dev | any | approve | stops after DryRun |
| extra | live | any | approve with a wrong `--shown` | hash mismatch, no action |
| extra | live | any, switch off after submission | approve | no action; a new submission is refused |

Then: `ssm list-commands` for `rl-runbook` saved (execute only for runs 1 and 2); timeout back to 1800 with a clean plan; negative checks with Access Analyzer `check-access-not-granted` (`rl-agent`, `rl-triage`, `rl-operator`: `ssm:SendCommand` on `rl-runbook` and on `AWS-RunShellScript`, `states:SendTask*`, `states:StartExecution`, `lambda:InvokeFunction` on `rl-proposal-live` for `rl-triage`; `rl-ci-apply`: `s3:BypassGovernanceRetention`) and one real `send-command` by `rl-operator`, denied.

### Phase 7 — Documents and SHOULD items
README table and cost; "one person holds every role here: role separation is shown, not practised"; `tools/audit_pack.py`; `docs/oversight.md`; ADR 0008; OPTIONAL items if time is left.

---

## 7. Acceptance checks and how each is proven

| Check | Proof | Result (2026-12-29) |
|---|---|---|
| Six runs recorded; README table | Phase 6 table; time to decision from the records | **Partly:** runs 2 to 6 and the two extra runs; run 1 not done |
| After a rejection, a timeout and a `dev` proposal nothing was executed | SSM command history | `results/approval/2026-12-29/ssm-commands.json`: one `execute`, of run 2; runs 3, 4 and 5 sent nothing, run 6 its dry run only |
| An approval with a wrong `--shown` hash executes nothing | the first extra run and its audit records | `results/approval/2026-12-27/run-7/`: `hash_mismatch`, no command |
| Graph test and SSM parameter test green in CI | `checks.yml`, required by the ruleset | `checks` green on `main` at `8fc385b`, required by `main-protection` |
| Negative checks saved | `results/approval/<date>/negative/` | `results/approval/2026-12-29/negative/`; the real `send-command` shows a refusal, not the explicit deny |
| Cost of the session recorded | section 8 with real counts, plus Billing | **Not done** |

---

## 8. Cost and time estimate

| Item | Usage | Cost |
|---|---|---|
| Step Functions Standard | about 15 executions, under 1 000 transitions | 0 (Always Free) |
| Lambda, DynamoDB on-demand, SSM Run Command | a few hundred calls | 0 |
| S3 audit bucket | about 200 small objects | under 0.01 USD |
| AgentCore Gateway and Policy | about 30 tool calls | cents |
| Bedrock, `rl-agent` live runs | about 10 agent runs | about 0.02 USD |
| Access Analyzer custom policy checks | about 20 checks | cents |
| Node, Phase 6 only | about 2 h | the hourly price of Brief 1 × 2 |
| **Total** | | **under 1 USD of credits** |

---

## 9. Understanding check — drafts

1. **Who can change the node through this workflow, and what must happen first?** Only `rl-approval-flow`, only through `rl-runbook`, only after a decision by `rl-approver`. With MFA off in this lab, that a human made it is a procedure, not a control. Three independent controls: IAM (the agent, triage and operator roles cannot send the runbook or a task result; the operator has an explicit deny), the workflow structure (`SendExecute` only behind the approval, the hash, the kill switch, the dry run and the live origin; the graph test guards it at merge), and the document (two fixed steps, `allowedValues`, pinned hash). Beyond them: the apply role (definition, document, function code) and the account administrator (also the roles).
2. **What happens when nobody answers?** `WaitForDecision` ends with `States.Timeout`; `RecordOutcome` writes decision `timeout`, action `none`. Run 5 (2026-12-29, timeout applied as 120 s):
received 09:26:13.300Z, outcome 09:28:16.379Z, `{"decision": "timeout", "action": "none", "reason": "timeout"}`,
`data.decision` `{}`, `count` 2; a later `approve` was refused.
3. **Why does the approver send a hash?** It binds the decision to a version of the change request: if the evidence or record differs between what was shown and what the workflow renders, or a hash from one ID is used for another, it ends in "no action". It does not prove that the approver ran or read `show`: the stored hash is readable in the table.
4. **Why validate again and read the kill switch again?** Each boundary checks for itself: anyone who can start an execution bypasses the function, and time passes before the decision (30 minutes by default, 60 at most). `Validate` cannot check the origin, which comes from the execution input: IAM is the control there.
5. **Who can bypass or edit the audit record?** `rl-apply` (governance bypass, delete, the bucket policy, and the code of the function that writes the records); the account administrator by assuming `rl-apply`, by changing roles or code, or as the root user, whom S3 lets change a bucket policy that denies it (`docs/oversight.md`). Versioning and the hash chain make a change visible, not impossible. In a company: compliance mode, a separate log account, an organisation trail with log file validation, a two-person rule, an approver who is not the deployer.

---

## 10. Risks and pitfalls

| Risk | Mitigation |
|---|---|
| Briefs 3, 4, 7 and Brief 6 Session B are not built | Phases 1–3 and 5 first; section 2. |
| Long-lived admin keys in `aws_devops` reach around every control | Section 4, first item; agent section F. |
| The approver does not see the dry-run output before `Execute` (the brief's order) | The dry run is a machine gate; its output is in the audit record; `docs/oversight.md` says so. |
| `release-deleted-file` truncates a file it should not | Fixed prefixes and size limit in the document; dry run lists candidates; no input from the proposal. |
| The task token leaks (table, execution history) | Not a secret, and nothing claims it is. The control is who holds `SendTaskSuccess`. |
| The exact error name of "invocation does not exist" | Both spellings in the `Retry`; confirmed on the first run. *Not exercised in run 2 (no task failed), so not confirmed.* |
| JSONata details (top-level `Assign` in a Choice, undefined variables) | `Init` assigns every variable; defaults go through `Pass` states; `tools/check_state_machine.py` validates the syntax before the apply. Expressions evaluated on data are first seen in the runs. |
| The timeout stays at 120 s after run 5 | `terraform test` asserts the default; Phase 6 ends with a clean plan. *Read back 1800 on 2026-12-29; the clean plan followed on 2026-12-31.* |
| One person holds every role | Stated in the README; MFA on `rl-approver` separates the human from the tools on the laptop. The owner turned MFA off for this lab (2026-12-17), so the README and `docs/oversight.md` say the approval is a procedure there. |
| AgentCore tool schemas carry no `null`, `enum` or `const` | Confirmed on the first Phase 4 run (2026-12-21): the gateway refused `revert_commit: null` ("null found, string expected") before the function ran. Since then the three nullable fields (`alert`, `runbook_step`, `revert_commit`; `rl_common.schema.NULLABLE_FIELDS`) are optional in `tool.json`, a caller leaves them out when they are null, and the function puts them back as null (`rl_common.proposal.with_nulls`) before it checks schema 2 in full. Brief 7's agent must leave them out too when it calls the tool. |
| `aws:PrincipalArn` of a role with a path | The audit bucket policy names `role/rl/rl-approval-fn`. If a write is refused on the first run, the condition is wrong, not the role: fix the policy, never widen it to a wildcard. *The functions wrote their records in the runs.* |
| `rl-apply` misses a permission on the first `infra-approval` apply | As CLAUDE.md says: add exactly the denied action on the narrowest resource, in a new permissions pull request. |
| The approver's ARN in records carries the account ID | `approve.py` sends the assumed-role ARN; it lands in the table and the audit records. Files under `results/approval/` replace it with `<approver>` and the account with `<ACCOUNT_ID>` before they are committed. |
| `evals/tests/test_evals.py` needs a commit | It reads the Git SHA of `HEAD`; it fails until the first commit of this repository. |

---

## 11. Out of scope (as in the brief)
Automatic approval. Auto-remediation. Patches written by the model. Pull requests opened from
inside AWS.

---

## References *(checked 2026-12-14)*
- AgentCore supported Regions: https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-regions.html
- Step Functions actions and resources: https://docs.aws.amazon.com/service-authorization/latest/reference/list_awsstepfunctions.html
- Step Functions pricing and free tier: https://aws.amazon.com/step-functions/pricing
- AWS Free Tier FAQs: https://aws.amazon.com/free/faqs/
- Terraform `aws_bedrockagentcore_gateway_target`: https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_gateway_target
