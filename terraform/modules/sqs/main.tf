# -----------------------------------------------------------------------------
# SQS QUEUE
# Main queue for message processing
# -----------------------------------------------------------------------------
resource "aws_sqs_queue" "main" {
  name                       = var.queue_name
  delay_seconds              = var.delay_seconds
  max_message_size           = var.max_message_size
  message_retention_seconds  = var.message_retention_seconds
  receive_wait_time_seconds  = var.receive_wait_time_seconds
  visibility_timeout_seconds = var.visibility_timeout_seconds

  # Enable dead letter queue if configured
  redrive_policy = var.enable_dlq ? jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq[0].arn
    maxReceiveCount     = var.max_receive_count
  }) : null

  # Server-side encryption
  sqs_managed_sse_enabled = var.enable_encryption

  tags = {
    Name        = var.queue_name
    Environment = var.environment
    Project     = var.project_name
  }
}

# -----------------------------------------------------------------------------
# DEAD LETTER QUEUE (DLQ)
# Captures messages that fail processing
# -----------------------------------------------------------------------------
resource "aws_sqs_queue" "dlq" {
  count                      = var.enable_dlq ? 1 : 0
  name                       = "${var.queue_name}-dlq"
  message_retention_seconds  = var.dlq_message_retention_seconds
  sqs_managed_sse_enabled   = var.enable_encryption

  tags = {
    Name        = "${var.queue_name}-dlq"
    Environment = var.environment
    Project     = var.project_name
    Purpose     = "Dead Letter Queue"
  }
}
# -----------------------------------------------------------------------------
# QUEUE POLICY (Optional)
# Controls access to the queue - only specified ARNs can send messages
# -----------------------------------------------------------------------------
resource "aws_sqs_queue_policy" "main" {
  count     = var.create_queue_policy && length(var.allowed_sender_arns) > 0 ? 1 : 0
  queue_url = aws_sqs_queue.main.id
  policy    = data.aws_iam_policy_document.queue_policy[0].json
}

data "aws_iam_policy_document" "queue_policy" {
  count = var.create_queue_policy && length(var.allowed_sender_arns) > 0 ? 1 : 0

  statement {
    sid    = "AllowSendMessage"
    effect = "Allow"

    principals {
      type        = "AWS"
      identifiers = var.allowed_sender_arns
    }

    actions = [
      "sqs:SendMessage",
      "sqs:GetQueueAttributes",
      "sqs:GetQueueUrl",
    ]

    resources = [aws_sqs_queue.main.arn]
  }
}
