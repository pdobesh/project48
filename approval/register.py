"""rl-approval-register: store the task token of WaitForDecision (PLAN.md, decision W7).

Handler approval.register.lambda_handler. Environment: TABLE.

The state WaitForDecision invokes this function with {"task_token", "proposal_id"} and then waits until
someone holding states:SendTaskSuccess or SendTaskFailure answers with that token, or until its
timeout. The function writes the token into the proposal's item and sets the status WAITING, only if
the item is RECEIVED (written by the state Record). tools/approve.py reads the token from there.

The token is not a secret (the execution history holds it too); the control is who may send a task
result (rl-approver only, with MFA). It is never logged here.
"""

from __future__ import annotations

import json
import os

from approval import aws

MAX_TOKEN = 8192


def lambda_handler(event: object, context: object) -> dict:
    if not isinstance(event, dict):
        raise ValueError("event is not an object")
    token, proposal_id = event.get("task_token"), event.get("proposal_id")
    if not isinstance(token, str) or not 0 < len(token) <= MAX_TOKEN:
        raise ValueError("no task token")
    if not isinstance(proposal_id, str) or not proposal_id:
        raise ValueError("no proposal ID")
    now = aws.now()
    aws.client("dynamodb").update_item(
        TableName=os.environ["TABLE"],
        Key={"proposal_id": {"S": proposal_id}},
        UpdateExpression="SET #s = :waiting, task_token = :token, waiting_since = :now",
        ConditionExpression="#s = :received",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={
            ":waiting": {"S": "WAITING"},
            ":received": {"S": "RECEIVED"},
            ":token": {"S": token},
            ":now": {"S": now},
        },
    )
    print(json.dumps({"function": "register", "proposal_id": proposal_id, "status": "WAITING"}, sort_keys=True))
    return {"registered": True}
