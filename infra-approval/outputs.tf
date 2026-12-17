output "state_machine_arn" {
  description = "ARN of rl-approval; rl-proposal-fn may start and list its executions."
  value       = aws_sfn_state_machine.approval.arn
}

output "runbook_hash" {
  description = "SHA-256 of the rl-runbook version every SendCommand is pinned to."
  value       = aws_ssm_document.runbook.hash
}

output "audit_bucket" {
  description = "The audit bucket (Object Lock, governance)."
  value       = aws_s3_bucket.audit.bucket
}

# Everything the tests check, in one value.
output "approval_documents" {
  description = "Definition, document, bucket and function settings as the plan sees them."
  value = {
    state_machine = {
      type       = aws_sfn_state_machine.approval.type
      role_arn   = aws_sfn_state_machine.approval.role_arn
      definition = jsondecode(aws_sfn_state_machine.approval.definition)
    }
    runbook = {
      name    = aws_ssm_document.runbook.name
      type    = aws_ssm_document.runbook.document_type
      format  = aws_ssm_document.runbook.document_format
      content = aws_ssm_document.runbook.content
    }
    audit = {
      object_lock_enabled = aws_s3_bucket.audit.object_lock_enabled
      force_destroy       = aws_s3_bucket.audit.force_destroy
      versioning          = aws_s3_bucket_versioning.audit.versioning_configuration[0].status
      retention           = aws_s3_bucket_object_lock_configuration.audit.rule[0].default_retention[0]
      policy              = jsondecode(local.audit_policy)
      public_access_block = {
        block_public_acls       = aws_s3_bucket_public_access_block.audit.block_public_acls
        block_public_policy     = aws_s3_bucket_public_access_block.audit.block_public_policy
        ignore_public_acls      = aws_s3_bucket_public_access_block.audit.ignore_public_acls
        restrict_public_buckets = aws_s3_bucket_public_access_block.audit.restrict_public_buckets
      }
    }
    functions = {
      for key, f in aws_lambda_function.approval : key => {
        name        = f.function_name
        arn         = f.arn
        handler     = f.handler
        role        = f.role
        runtime     = f.runtime
        environment = f.environment[0].variables
      }
    }
    notify = {
      name          = aws_sns_topic.waiting.name
      kms_key       = aws_sns_topic.waiting.kms_master_key_id
      subscriptions = length(aws_sns_topic_subscription.approver)
    }
    table = {
      name     = aws_dynamodb_table.proposals.name
      hash_key = aws_dynamodb_table.proposals.hash_key
      billing  = aws_dynamodb_table.proposals.billing_mode
    }
  }
}
