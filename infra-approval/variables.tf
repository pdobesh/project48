variable "region" {
  description = "The one region of the lab."
  type        = string
  default     = "eu-north-1"

  validation {
    condition     = var.region == "eu-north-1"
    error_message = "The account's SCP allows eu-north-1 only."
  }
}

variable "project_tag" {
  description = "Value of the Project tag. The workflow runs rl-runbook only on the one running instance with this tag (decision R5)."
  type        = string
  default     = "aws-reliability-lab"
}

variable "approval_timeout_seconds" {
  description = "How long WaitForDecision waits for a human (decision W2). Never from a proposal. Run 5 of Phase 6 sets 120 for one apply; the default comes back after it."
  type        = number
  default     = 1800

  validation {
    condition     = var.approval_timeout_seconds >= 60 && var.approval_timeout_seconds <= 3600 && floor(var.approval_timeout_seconds) == var.approval_timeout_seconds
    error_message = "approval_timeout_seconds must be a whole number from 60 to 3600."
  }
}

variable "audit_retention_days" {
  description = "Object Lock default retention of the audit bucket, governance mode (decision U1)."
  type        = number
  default     = 7

  validation {
    condition     = var.audit_retention_days >= 1 && var.audit_retention_days <= 30 && floor(var.audit_retention_days) == var.audit_retention_days
    error_message = "audit_retention_days must be a whole number from 1 to 30."
  }
}

variable "audit_force_destroy" {
  description = "Only for removing the lab before the retention ends: rl-apply then deletes locked versions with a governance bypass. Keep false otherwise."
  type        = bool
  default     = false
}

variable "approval_package" {
  description = "Zip of the four workflow functions, relative to infra-approval/. Build it with python tools/package_lambda.py approval."
  type        = string
  default     = "../build/lambda/rl-approval.zip"

  validation {
    condition     = fileexists(var.approval_package)
    error_message = "The function package is missing: run python tools/package_lambda.py approval first."
  }
}

variable "log_retention_days" {
  description = "Retention of the functions' log groups."
  type        = number
  default     = 7
}

variable "approval_notify_email" {
  description = "Address for the e-mail when a proposal waits. Only in terraform.tfvars (ignored by git), never in a committed file. null: no subscription."
  type        = string
  default     = null
  sensitive   = true

  validation {
    condition     = var.approval_notify_email == null || can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.approval_notify_email))
    error_message = "approval_notify_email must be an e-mail address or null."
  }
}
