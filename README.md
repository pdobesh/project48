# project48 — Human approval and audit trail

A proposal from the triage agent becomes a change request. A human sees the evidence and approves or
rejects it. Only an approved, pre-defined runbook step runs on the node, run by a workflow role and
never by the agent, and every state leaves a record in a bucket with Object Lock. Region
`eu-north-1`, AWS Free plan account. Brief 8 of the reliability lab series.

The plan and all decisions are in [PLAN.md](PLAN.md). The tree started as a copy of `project47` at
`ba1c969` (= `project46` at `6a35da8`); everything about Briefs 5 to 7 below comes from there. Brief 6
up to B3 and `project47` at `016726a` (the agent code `agent/`, the root `infra-agent/`, the agent and CI
roles in `bootstrap/`) are brought over, so that `bootstrap/` does not destroy the roles of Brief 7
that share its state (PLAN.md, section 2).

**The brief is closed (2027-01-01).** What was not done stays listed under "Not done". One task is left, the
removal of the lab (see "Removal").

Status (2026-12-29): the code, the tests and the documents are written, `bootstrap/` and `infra-approval/`
have been applied, and runs 2 to 8 of Phase 6 are done, with their records in
[results/approval/](results/approval/). The negative checks are in
[results/approval/2026-12-29/negative/](results/approval/2026-12-29/negative/). The lab is not removed yet
(see "Removal"), and not everything the plan asks for was done (see "Not done"). The progress notes at the
top of [PLAN.md](PLAN.md) have the history.

The live proposals came from the agent of `project47`, which submits a checked answer since 2026-12-26
when the operator asks for it. This tree's `agent/` does not have that change until Brief 7 is brought over.

**One person holds every role here.** The owner proposes (through the agent), deploys and approves.
The separation of roles is shown, not practised. By default MFA on `rl-approver` keeps the approval a human
step. **This lab runs with `approver_require_mfa = false`** (the owner's choice, set in the gitignored
`terraform.tfvars`): the approval is then a procedure, not a control, because anything on the laptop that
holds the approver's access key could approve a proposal. `docs/oversight.md` says so.

## Run table

| Run | Origin | Proposal | Decision | Outcome (action, reason) | Time to decision | SSM commands |
|---|---|---|---|---|---|---|
| 1 | live | not done: the agent answered `no_action` | | | | |
| 2 | live | `release_deleted_open_files` | approved | executed, verified | 1025 s | 3 |
| 3 | live | `release_deleted_open_files` | rejected | none, rejected | 158 s | 0 |
| 4 | live | `release_deleted_open_files` | rejected | none, rejected | 805 s | 0 |
| 5 (timeout 120 s) | live | `release_deleted_open_files` | none | none, timeout | 123 s (to the outcome) | 0 |
| 6 | dev | `rerun_backup_job` | approved | dry_run_only, origin_not_live | 598 s | 1 (dry run) |
| 7 (extra: wrong `--shown`) | live | `release_deleted_open_files` | approved | none, hash_mismatch | 69 s | 0 |
| 8 (extra: switch off after submission) | live | `release_deleted_open_files` | approved | none, agent_disabled | 440 s | 0 |

Records, SSM history and the refusals are in `results/approval/<date>/run-<n>/`. The whole
`rl-runbook` history is in
[results/approval/2026-12-29/ssm-commands.json](results/approval/2026-12-29/ssm-commands.json): four commands,
the dry run of run 6 and the dry run, execute and verify of run 2. After a rejection and a
timeout nothing was sent to the node. A `dev` proposal got its dry run and nothing more. Only run 2 has an
`execute`. The late `approve` of run 5 was refused (`run-5/negative/late-approve.txt`). The Step Functions
execution status is `SUCCEEDED` on every path: the outcome record is the proof. The times to decision are
those of one person copying commands between windows, not a measure of anything.

The approvals were made with `approver_require_mfa = false`: a procedure, not a control. The CloudTrail
records show `MFA false`.

### What the runs showed

- **The agent did not propose a step for the stopped backup (run 1).** It answered `no_action` with a
  confidence of 0.95 to 1.0, calling the alert a false alarm because the last backup was younger than
  48 hours. It had read the evidence but not the runbook. The run is left out; the agent was not tuned
  to make it pass. The approved path to a change on the node is shown by run 2.
- **The model's text can be wrong about the evidence.** In the disk runs the drill filesystem was 96 %
  full, and some summaries said "27% full" (the root filesystem) or "not full". The proposed step was
  right all the same. This is why `show` prints the evidence and the policy result before the model's text.
- **A model answer can fail the output check.** The first live attempt ended
  `limit_structured_output_attempts` after two malformed tool calls; nothing was submitted.
- **Thirty minutes are short for a person who steps away.** Several proposals timed out before the owner
  decided. Each ended in "no action", which is the designed result.
- **A decision can be typed before the evidence is shown.** A pasted command waits in the terminal and
  runs when the one before it ends. It was noticed and cancelled in time. `--shown` does not stop this
  when a script passes the hash along: the control is that the person reads first.

Deviations from [docs/runs.md](docs/runs.md): run 1 is left out; run 6 used `python -m agent.propose c001`
while a disk drill was active; the proposals were made through helper scripts that ask before approving;
the timeout of run 5 was applied with `tools/apply.py`. `tools/check_ssm_docs.py` on 2026-12-29:
`rl-runbook` matches the repository; `rl-evidence` differs, because it is applied from `project47` and this
tree still has the older copy.

The clean plan after the timeout went back to 1800 was taken late, on 2026-12-31: `rl-plan` lacked
`states:ListStateMachineVersions` until then. It shows "No changes"
([clean-plan.txt](results/approval/2026-12-29/negative/clean-plan.txt)).

## Not done

- **Run 1** (the approved restart of the backup timer): the agent proposed no step (above). Five of the six
  planned runs are recorded, and the two extra ones.
- **`propose_pr` against AWS.** Run 4 rejected the same disk step as run 3, not a `propose_pr` or another step. That branch of the
  workflow (`RecordForHuman`) has no run and no test of its own; only the parts around it are tested (the
  Cedar permit, the proposal rules, rendering, `tools/open_pr.py`).
- **Run 8, second half.** A new submission with the switch off was not tried against AWS. The refusal
  (`agent_disabled`) has a unit test (`gateway/tests/test_proposal_handler.py`).
- **`tools/list` on the live gateway as `rl-agent`.** No listing was saved: only the running agent can assume
  that role. The agent submitted the live proposals of runs 2 to 5, 7 and 8 through the live gateway, so the
  tool is there for it.
- **The `Retry` on a missing command invocation** (PLAN.md, section 10): no task failed in run 2, so the exact
  error name is still not confirmed.
- **The session cost** (below).

## Session cost

**Not read from Billing** (the owner's choice, 2026-12-29). Estimate: under 1 USD of credits (PLAN.md,
section 8). The node ran several times over three days, more than the two hours of the estimate.

## Removal

**Not removed yet.** Decided on 2026-12-29: wait until the Object Lock of the last audit records has expired
(7 days, so from 2027-01-06) and then destroy, without the governance bypass.

Checked on 2027-01-01: other work still uses the lab (three `dev` executions of `rl-approval` on 2026-12-31),
so the owner's condition for closing it early, that nothing uses it, is not met. Before the destroy, check
again that nothing uses it.

## Brief 8 in this tree

| Path | What |
|---|---|
| `infra-approval/` | Root module of Brief 8: document `rl-runbook`, table `rl-proposals`, audit bucket, the four functions, state machine `rl-approval`, SNS topic `rl-approval-waiting` (optional e-mail); tests with a mocked provider |
| `infra-approval/ssm/rl-runbook.yaml` | The only document the workflow sends: `Step` and `Mode`, both closed lists |
| `infra-approval/statemachine/rl-approval.asl.json` | The workflow (JSONata), rendered by `templatefile()` |
| `approval/` | The workflow functions (`validate`, `register`, `check`, `record`), the SSM document rules, and the tests: graph, SSM parameters, functions |
| `gateway/functions/proposal/` | `submit_proposal`, the tool of both gateways (Phase 4), and its tool schema |
| `rl_common/` (new modules) | `runbook` (step map), `proposal` (schema 2 without jsonschema, change request rules, execution name), `evidence_store`, `render`, `sanitize`, `audit` |
| `tools/approve.py` | `list`, `show`, `approve --shown <sha256> --reason`, `reject --reason` (owner, profile `rl-approver`) |
| `tools/build_case_index.py` | Evidence ID -> case key, packed into the Lambda zips |
| `tools/check_ssm_docs.py` | The `rl-*` document rules on the documents deployed in the account; deployed content equals the repository file, default version is the latest, not shared (read-only) |
| `tools/audit_pack.py` | One request's audit records: hash chain, keys, checksums, Object Lock, one version per key; the CloudTrail event of the approval call with its MFA flag; writes a redacted copy for `results/approval/` (profile `rl-plan`, CloudTrail with `default`) |
| `tools/open_pr.py` | After an approved `propose_pr`: `git revert` of `revert_commit` on a new branch of a local GitOps checkout, only if the SHA is in the `k8s_release` evidence; pushes nothing (owner, profile `rl-approver`) |
| `tools/check_negative.py` | Negative checks with Access Analyzer `CheckAccessNotGranted` on the golden inline policies: `rl-agent`, `rl-triage`, `rl-operator` may not `ssm:SendCommand` (`rl-runbook`, `AWS-RunShellScript`), `states:SendTask*`, `states:StartExecution`; `rl-triage` not `lambda:InvokeFunction` on `rl-proposal-live`; `rl-ci-apply` not `s3:BypassGovernanceRetention`; four expected-FAIL sanity pairs; a role without a golden file is skipped; `--save <dir>` writes `negative/checks.md` (read-only, free) |
| `tools/redact_ssm_commands.py` | The JSON of `aws ssm list-commands` redacted for `results/approval/`: account ID, instance IDs as `i-<last 4>`, output dropped; `--proposal` keeps one proposal's commands; fails if an identifier survives. Also the second check over the records of an audit pack (`docs/runs.md`, step 7) |
| `tools/dev_proposal.py` | The name and input of a hand-made `dev` execution for run 6, built from a case; no AWS |
| `docs/runs.md`, `results/approval/README.md` | The Phase 6 run book (commands, expected records, evidence) and the redaction rules and layout of the saved results |
| `docs/oversight.md`, `docs/adr/0008-approval-workflow.md` | What the approver sees and controls, the checklist, the limits; why a task token |
| `.github/workflows/checks.yml` | The required check: graph test, SSM test, every unit test, shellcheck, `terraform test`; no path filter, no AWS |

### Checks without AWS

```powershell
python -m pytest approval/tests/test_state_machine_graph.py   # SendExecute only behind every gate; 26 mutations must fail
python -m pytest approval/tests/test_ssm_documents.py         # every rl-* parameter closed, content from ssm/<name>.yaml
python -m pytest                                              # everything in pytest.ini
python -m approval.ssm_rules extract .scratch/ssm; shellcheck -s sh -S style .scratch/ssm/*.sh
python tools/package_lambda.py approval                       # build/lambda/rl-approval.zip
cd infra-approval; terraform init -backend=false; terraform test; cd ..
```

### Approving (owner only, after Phase 4)

```powershell
python tools/approve.py list
python tools/approve.py show <proposal id>            # evidence, policy result, the agent's text, then sha256
python tools/approve.py approve <proposal id> --shown <sha256> --reason "<why>"
python tools/approve.py reject <proposal id> --reason "<why>"
```

An approval with a `--shown` that is not the hash of what the workflow rendered executes nothing. A
`dev` proposal never gets past its dry run. A timeout, a rejection, an error or a disabled kill switch
ends in "no action", with an audit record that says which. The Step Functions execution status is
`SUCCEEDED` on every path that writes an outcome, a rejection and a timeout included: the outcome
record, not the execution status, says how a request ended (`tools/audit_pack.py` checks it). Any
other status means the workflow itself broke or was stopped, for example `RecordOutcome` failed after
its retries or the execution passed its two-hour limit, and there may be no outcome record.

## From Briefs 5 to 7

| Path | What |
|---|---|
| `bootstrap/` | Every IAM role of the brief, applied by the owner as the admin identity |
| `bootstrap/policies/` | One policy template per role, and why each pattern is what it is |
| `bootstrap/tests/` | Mocked-provider tests and the golden file of every role |
| `infra/` | The lab's resources: the evidence and artifacts buckets (golden files in `infra/tests/golden/`) and the cases gateway (`gateways.tf`). Its state lives under `project47/`; it is applied from there, never from this repository |
| `infra/modules/tool-gateway/` | One gateway (`AWS_IAM`, MCP), its Lambda target, the function and its log group; used once per gateway |
| `infra-agent/` | Root module of Brief 7: the AgentCore runtime `rl_agent` and its endpoint `live`, through `infra/modules/agent-runtime/`. `agent.auto.tfvars` holds the versions as of the port (`live_version = "1"`; the endpoint served version 2 on 2026-12-22). Its state lives under `project47/`; it is applied from there, never from this repository |
| `gateway/` | The tool schema (`tools.schema.json`), the tool functions (`functions/`), stand-in alert rules and runbooks, and their tests |
| `rl_common/` | Shared by the tool functions, the agent and the evaluation: proposal schema 2, redaction, the policy table, evidence IDs, tool error bodies |
| `agent/` | The Brief 5 triage agent on schema 2: Converse loop (`local.py`), evidence tools, answer checks, Bedrock record and replay; the MCP client of the gateways (`mcp_client.py`) |
| `results/gateway/` | Saved gateway checks, masked: the smoke test and the IAM denial |
| `requirements-agent.txt` | Hashed dependencies for live runs (MCP client, agent); never installed in CI |
| `evals/` | Evaluation runs, metrics, gates against `evals/baseline.json`, the CI replay step, baseline rules, injection check |
| `cases/`, `casegen/` | 15 synthetic cases and the generator that builds them from `casegen/specs/` |
| `recordings/v1/`, `results/agent/v1/` | The Brief 5 live run: recordings as recorded, results migrated to schema 2 |
| `tools/` | `apply.py`, `probe_ai.py` and `upload_evidence.py` (owner), `update_golden.py`, `check_golden.py`, `check_state_machine.py`, `migrate_v2.py`, `build_runbook_map.py`, `package_lambda.py` |
| `docs/adr/` | Architecture decisions |
| `.github/workflows/` | `terraform.yml`, `python.yml`, `agent.yml` and `package.yml` (reusable: the agent zip), besides `checks.yml` above; none has AWS access: no `id-token: write`, no secret (`tools/check_workflows.py`) |

## Roles so far

| Role | Who assumes it | May do |
|---|---|---|
| `rl-plan` | the owner's read-only user | read what `bootstrap/`, `infra/`, `infra-agent/` and `infra-approval/` manage, read their state; read the audit records under `audit/` (for `tools/audit_pack.py`) |
| `rl-apply` | the owner's admin user | create and change the lab's buckets, Lambda functions, gateways, policy engine, policies, log deliveries, kill switch; Brief 8: the state machine, the proposal table, the audit bucket (the only role that may bypass its lock), `rl-runbook`. IAM writes: `iam:PassRole` on `role/rl/*` to Lambda, AgentCore and Step Functions, and `iam:CreateServiceLinkedRole` for `AWSServiceRoleForBedrockAgentCoreRuntimeIdentity` only (`iam:AWSServiceName` = `runtime-identity.bedrock-agentcore.amazonaws.com`, in the managed policy `rl-agent-stack`); nothing else |
| `rl-triage` | the owner's read-only user | invoke Nova Lite; invoke the cases gateway, nothing else |
| `rl-operator` | the owner's admin user | invoke the agent's endpoint `live` (never `DEFAULT`) and stop its sessions; read and set the kill switch. Explicit denies (Brief 8): run or change `rl-runbook`, change any association, start, stop, redrive or change `rl-approval`, send a task result, write to or delete from the audit bucket, change its lock or its policy, bypass its lock, delete it |
| `rl-tool-cases` | Lambda | read `cases/*` in the evidence bucket |
| `rl-gateway-cases` | AgentCore, for its own gateway only | invoke `rl-tool-cases` and `rl-proposal-dev`, ask the policy engine |
| `rl-approval-flow` | Step Functions, for `rl-approval` only | invoke the four workflow functions; send `rl-runbook`, and nothing else, to instances tagged `Project = project44` (`node_tag`, Brief 4's node); read the command result |
| `rl-approval-fn` | Lambda (`rl-approval-*`) | write the proposal table, write and read audit records under `audit/`, publish to the topic `rl-approval-waiting` (the optional e-mail), read evidence and the kill switch, find Brief 4's node (`NODE_TAG`) |
| `rl-proposal-fn` | Lambda (`rl-proposal-*`) | start and count `rl-approval` executions, read evidence and the kill switch |
| `rl-approver` | the owner's approval user; by default with an MFA code younger than 15 minutes (`approver_require_mfa`) | `SendTaskSuccess` and `SendTaskFailure` (on `"*"`: they have no resource type), read proposals and evidence |
| `rl-tool-live` | Lambda | read the kill switch; send `rl-evidence` to instances tagged `RlLiveTarget = true` and read the result; store results under `live/` in the evidence bucket |
| `rl-gateway-live` | AgentCore, for its own gateway only | invoke `rl-tool-live` and `rl-proposal-live`, ask the policy engine |
| `rl-agent` | AgentCore Runtime, for runtimes `rl_agent-*` only | invoke Nova Lite; invoke both gateways; read its zip; its own log groups, traces and metrics (namespace `bedrock-agentcore`) |
| `rl-ci-agent-plan` | GitHub Actions of `project47` only (OIDC): pull requests of the workflow `terraform`, and `main` | plan `infra-agent/`: read its state, take its lock, upload plan files, the agent reads of `rl-plan`. Explicit denies: anything but reads on the CI roles, `rl-agent-stack`, the OIDC provider and the other state keys; the governance bypass |
| `rl-ci-agent-deploy` | GitHub Actions of `project47` only (OIDC), environment `prod` on `main` | apply `infra-agent/` (`rl-agent-stack`), pass `rl-agent` to AgentCore, read and delete plan files; the same denies |

## Checks without AWS (CI and local)

```powershell
cd bootstrap
terraform init -backend=false
terraform test                     # golden files, wildcard rules, trust policies
cd ..\infra
terraform init -backend=false
terraform test                     # bucket golden files, TLS and key rules; gateway, target and function settings
cd ..
python tools/update_golden.py      # after a policy change: rewrite the golden files, then review the diff
python tools/update_golden.py --module infra
python tools/upload_evidence.py --dry-run --all   # the keys an upload would write; no AWS
python tools/build_runbook_map.py  # alert -> runbook map from the stand-in rules
python tools/package_lambda.py cases   # build/lambda/rl-tool-cases.zip, reproducible; prints its hash
python -m casegen.build --check    # the cases match their specs
python -m pytest                   # the folders in pytest.ini
python -m evals.ci                 # replay the latest recordings and gate them (archive only until Phase A7)
python tools/migrate_v2.py --check # nothing left on proposal schema 1
```

## Stand-ins

Briefs 1 to 4 were not done when Brief 6 was written, so some of its inputs are stand-ins (Brief 6
PLAN.md, decisions X1 to X3, in `project46`). Each is replaced by swapping files, not code. Briefs 3
and 4 have been done since (`project43`, `project44`), with their own names and tags
(`Project = project43` or `project44`); PLAN.md, open point 11, has the differences.

| Stand-in | Replaced by | Where |
|---|---|---|
| Alert rules with `runbook_url` | the alert rules of Briefs 3 and 4 | `gateway/alert_rules.sample.yaml`; `tools/build_runbook_map.py --rules` |
| Four runbooks | the runbooks of Briefs 3 and 4 | `gateway/runbooks/`; `--runbooks` and `--base-url` |
| Recorded evidence | the evidence of Briefs 3 and 4 | `cases/` (synthetic, ADR 0002), uploaded as `cases/<cNNN>/` |

## Checks with the read-only profile (local)

```powershell
python tools/check_golden.py         # Access Analyzer validation + IAM policy simulator on the golden files (288 pairs)
python tools/check_state_machine.py  # Step Functions validation of the rendered rl-approval definition
python tools/check_ssm_docs.py       # after the apply: the deployed rl-* documents against the repository
```

## Calls to the cases gateway (local)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-agent.txt
cd infra; terraform output -json cases_gateway; cd ..   # as rl-plan; gateway_url is never committed
$env:RL_CASES_GATEWAY_URL = "<gateway_url>"
.venv\Scripts\python.exe -m agent.mcp_client --smoke --save                           # as rl-triage
.venv\Scripts\python.exe -m agent.mcp_client --expect-denied --profile default --save # must be refused
```

## Probe and apply (owner only)

```powershell
python tools/probe_ai.py --profile tf-admin   # Phase A1, before the first apply; account ID masked in the output
python tools/apply.py bootstrap        # as tf-admin; prints the ~/.aws/config blocks afterwards
python tools/apply.py infra-approval   # as rl-apply; builds the approval and proposal zips first
python tools/upload_evidence.py --all   # as rl-apply, after the A3 apply
```

`infra-approval/` is this brief's own root. `bootstrap/` shares its state with `project47`: until
Brief 7 is brought over it is applied only from here, a role change of Brief 7 included (brought over
first), and its plan must destroy nothing. `infra/` and
`infra-agent/` are never applied from here (`tools/apply.py` refuses them); their states live under
`project47/`.

`apply.py` applies only `main` when it is clean and equal to `origin/main`; `--skip-git-check`
overrides this check and prints a warning. It refuses a plan that destroys or replaces anything unless
`--allow-destroy` is given, and asks you to type `apply`.
