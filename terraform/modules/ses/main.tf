# -----------------------------------------------------------------------------
# SES MODULE - MAIN CONFIGURATION
# Sets up Amazon SES for sending verification emails
# -----------------------------------------------------------------------------

# Domain Identity - Verify domain ownership for sending emails
resource "aws_ses_domain_identity" "main" {
  domain = var.domain_name
}

# DKIM (DomainKeys Identified Mail) - Email authentication
resource "aws_ses_domain_dkim" "main" {
  domain = aws_ses_domain_identity.main.domain
}

# Route53 Records for Domain Verification
resource "aws_route53_record" "ses_verification" {
  zone_id = var.route53_zone_id
  name    = "_amazonses.${var.domain_name}"
  type    = "TXT"
  ttl     = 600
  records = [aws_ses_domain_identity.main.verification_token]
  
  # Allow overwrite to prevent conflicts during destroy
  allow_overwrite = true
}

# Route53 Records for DKIM (3 records required)
resource "aws_route53_record" "ses_dkim" {
  count   = 3
  zone_id = var.route53_zone_id
  name    = "${element(aws_ses_domain_dkim.main.dkim_tokens, count.index)}._domainkey.${var.domain_name}"
  type    = "CNAME"
  ttl     = 600
  records = ["${element(aws_ses_domain_dkim.main.dkim_tokens, count.index)}.dkim.amazonses.com"]
  
  # Allow overwrite to prevent conflicts during destroy
  allow_overwrite = true
}

# Wait for domain verification to complete
resource "aws_ses_domain_identity_verification" "main" {
  domain = aws_ses_domain_identity.main.id

  depends_on = [aws_route53_record.ses_verification]
}

# Email Identity for From Address (if specific from_email is provided)
resource "aws_ses_email_identity" "from" {
  count = var.from_email != "" ? 1 : 0
  email = var.from_email
}

# SES Configuration Set (for tracking email metrics)
resource "aws_ses_configuration_set" "main" {
  count = var.create_configuration_set ? 1 : 0
  name  = "${var.project_name}-${var.environment}"

  reputation_metrics_enabled = true
}

# SNS Topic for bounce and complaint notifications
resource "aws_sns_topic" "ses_events" {
  count = var.create_configuration_set ? 1 : 0
  name  = "${var.project_name}-ses-events-${var.environment}"

  tags = merge(
    {
      Name        = "${var.project_name}-ses-events-${var.environment}"
      Environment = var.environment
    },
    var.tags
  )
}

# SNS Topic Policy to allow SES to publish
resource "aws_sns_topic_policy" "ses_events" {
  count  = var.create_configuration_set ? 1 : 0
  arn    = aws_sns_topic.ses_events[0].arn
  policy = data.aws_iam_policy_document.sns_topic_policy[0].json
}

data "aws_iam_policy_document" "sns_topic_policy" {
  count = var.create_configuration_set ? 1 : 0

  statement {
    effect = "Allow"

    principals {
      type        = "Service"
      identifiers = ["ses.amazonaws.com"]
    }

    actions = [
      "SNS:Publish"
    ]

    resources = [aws_sns_topic.ses_events[0].arn]

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }

    condition {
      test     = "StringLike"
      variable = "aws:SourceArn"
      values   = ["arn:aws:ses:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:*"]
    }
  }
}

# Event Destination for bounces and complaints - SNS
resource "aws_ses_event_destination" "sns" {
  count                  = var.create_configuration_set ? 1 : 0
  name                   = "${var.project_name}-${var.environment}-sns-events"
  configuration_set_name = aws_ses_configuration_set.main[0].name
  enabled                = true
  matching_types         = ["bounce", "complaint"]

  sns_destination {
    topic_arn = aws_sns_topic.ses_events[0].arn
  }

  depends_on = [aws_sns_topic_policy.ses_events]
}

# Event Destination for CloudWatch metrics
resource "aws_ses_event_destination" "cloudwatch" {
  count                  = var.create_configuration_set ? 1 : 0
  name                   = "${var.project_name}-${var.environment}-cloudwatch-events"
  configuration_set_name = aws_ses_configuration_set.main[0].name
  enabled                = true
  matching_types         = ["send", "reject", "bounce", "complaint", "delivery", "open", "click"]

  cloudwatch_destination {
    default_value  = "default"
    dimension_name = "ses:configuration-set"
    value_source   = "messageTag"
  }
}

# IAM Policy Document for SES Send Email permissions
data "aws_iam_policy_document" "ses_send_email" {
  statement {
    sid    = "AllowSendEmail"
    effect = "Allow"

    actions = [
      "ses:SendEmail",
      "ses:SendRawEmail",
      "ses:SendTemplatedEmail",
    ]

    resources = [
      aws_ses_domain_identity.main.arn,
      var.from_email != "" ? aws_ses_email_identity.from[0].arn : aws_ses_domain_identity.main.arn,
      "arn:aws:ses:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:template/*"
    ]
  }

  statement {
    sid    = "AllowConfigurationSet"
    effect = "Allow"

    actions = [
      "ses:GetConfigurationSet",
      "ses:PutConfigurationSetDeliveryOptions",
      "ses:SendTemplatedEmail",
      "ses:SendEmail",
      "ses:SendRawEmail"
    ]

    resources = var.create_configuration_set ? [
      "arn:aws:ses:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:configuration-set/${aws_ses_configuration_set.main[0].name}"
    ] : []
  }
}

# IAM Policy for Lambda functions to send emails
resource "aws_iam_policy" "ses_send_email" {
  name        = "${var.project_name}-ses-send-email-${var.environment}"
  description = "Allow Lambda functions to send emails via SES"
  policy      = data.aws_iam_policy_document.ses_send_email.json
}

# Data sources
data "aws_region" "current" {}
data "aws_caller_identity" "current" {}

# SES Email Templates
resource "aws_ses_template" "client_verified" {
  name    = "${var.project_name}-client-verified-${var.environment}"
  subject = "Your Client Profile Has Been Verified"
  html    = <<-EOT
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
    .container { max-width: 600px; margin: 0 auto; padding: 20px; }
    .header { background-color: #4CAF50; color: white; padding: 20px; text-align: center; }
    .content { background-color: #f9f9f9; padding: 30px; }
    .footer { text-align: center; padding: 20px; color: #777; font-size: 12px; }
    .button { background-color: #4CAF50; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 20px 0; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Client Profile Verified</h1>
    </div>
    <div class="content">
      <h2>Hello {{clientName}},</h2>
      <p>Great news! Your client profile has been successfully verified by our team.</p>
      <p><strong>Client Profile Details:</strong></p>
      <ul>
        <li>Client Name: {{clientName}}</li>
        <li>Client Profile ending in: {{clientProfileLast4}}</li>
        <li>Verified Date: {{verifiedDate}}</li>
        <li>Verified By: {{agentName}}</li>
      </ul>
      <p><em>For security, we only display the last 4 digits of your client profile number.</em></p>
      <p>You can now access all features of your client profile. If you have any questions, please don't hesitate to contact us.</p>
      <p>Please log into your Scrooge Bank App/website to view your profile or contact your agent for more info.</p>
    </div>
    <div class="footer">
      <p>This is an automated message. Please do not reply to this email.</p>
      <p>&copy; {{year}} ${var.project_name}. All rights reserved.</p>
    </div>
  </div>
</body>
</html>
EOT
  text    = <<-EOT
Hello {{clientName}},

Great news! Your client profile has been successfully verified by our team.

Client Profile Details:
- Client Name: {{clientName}}
- Client Profile ending in: {{clientProfileLast4}}
- Verified Date: {{verifiedDate}}
- Verified By: {{agentName}}

For security, we only display the last 4 digits of your client profile number.

You can now access all features of your client profile. If you have any questions, please don't hesitate to contact us.

Please log into your Scrooge Bank App/website to view your profile or contact your agent for more info.

This is an automated message. Please do not reply to this email.

© {{year}} ${var.project_name}. All rights reserved.
EOT
}

resource "aws_ses_template" "client_welcome" {
  name    = "${var.project_name}-client-welcome-${var.environment}"
  subject = "Welcome to ${var.project_name}"
  html    = <<-EOT
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
    .container { max-width: 600px; margin: 0 auto; padding: 20px; }
    .header { background-color: #2196F3; color: white; padding: 20px; text-align: center; }
    .content { background-color: #f9f9f9; padding: 30px; }
    .footer { text-align: center; padding: 20px; color: #777; font-size: 12px; }
    .button { background-color: #2196F3; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 20px 0; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Welcome to ${var.project_name}</h1>
    </div>
    <div class="content">
      <h2>Hello {{clientName}},</h2>
      <p>Thank you for joining us! Your client profile has been created and is currently under review.</p>
      <p><strong>Your Assigned Agent:</strong> {{agentName}}</p>
      <p><strong>Next Steps:</strong></p>
      <ol>
        <li>Our team will review your information</li>
        <li>You'll receive a verification email once approved</li>
        <li>After verification, you can access all features</li>
      </ol>
      <p>If you have any questions during this process, please contact your assigned agent, {{agentName}}.</p>
      <p>Please log into your Scrooge Bank App/website to view your profile or contact your agent for more info.</p>
    </div>
    <div class="footer">
      <p>This is an automated message. Please do not reply to this email.</p>
      <p>&copy; {{year}} ${var.project_name}. All rights reserved.</p>
    </div>
  </div>
</body>
</html>
EOT
  text    = <<-EOT
Hello {{clientName}},

Thank you for joining us! Your client profile has been created and is currently under review.

Your Assigned Agent: {{agentName}}

Next Steps:
1. Our team will review your information
2. You'll receive a verification email once approved
3. After verification, you can access all features

If you have any questions during this process, please contact your assigned agent, {{agentName}}.

Please log into your Scrooge Bank App/website to view your profile or contact your agent for more info.

This is an automated message. Please do not reply to this email.

© {{year}} ${var.project_name}. All rights reserved.
EOT
}

resource "aws_ses_template" "client_updated" {
  name    = "${var.project_name}-client-updated-${var.environment}"
  subject = "Your Client Profile Information Has Been Updated"
  html    = <<-EOT
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
    .container { max-width: 600px; margin: 0 auto; padding: 20px; }
    .header { background-color: #FF9800; color: white; padding: 20px; text-align: center; }
    .content { background-color: #f9f9f9; padding: 30px; }
    .footer { text-align: center; padding: 20px; color: #777; font-size: 12px; }
    .button { background-color: #FF9800; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 20px 0; }
    .warning { background-color: #fff3cd; border-left: 4px solid #ff9800; padding: 12px; margin: 15px 0; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Client Profile Updated</h1>
    </div>
    <div class="content">
      <h2>Hello {{clientName}},</h2>
      <p>Your client profile information has been updated by your agent.</p>
      <div class="warning">
        <strong>⚠️ Important:</strong> If you did not request this change, please contact your agent immediately.
      </div>
      <p><strong>Update Details:</strong></p>
      <ul>
        <li>Update Date: {{updateDate}}</li>
        <li>Updated By: {{agentName}}</li>
        <li>Updated Fields: {{updatedAttributesText}}</li>
      </ul>
      <p>Please log into your Scrooge Bank App/website to view your profile or contact your agent for more info.</p>
    </div>
    <div class="footer">
      <p>This is an automated message. Please do not reply to this email.</p>
      <p>&copy; {{year}} ${var.project_name}. All rights reserved.</p>
    </div>
  </div>
</body>
</html>
EOT
  text    = <<-EOT
Hello {{clientName}},

Your client profile information has been updated by your agent.

⚠️ Important: If you did not request this change, please contact your agent immediately.

Update Details:
- Update Date: {{updateDate}}
- Updated By: {{agentName}}
- Updated Fields: {{updatedAttributesText}}

Please log into your Scrooge Bank App/website to view your profile or contact your agent for more info.

This is an automated message. Please do not reply to this email.

© {{year}} ${var.project_name}. All rights reserved.
EOT
}

resource "aws_ses_template" "client_verification_rejected" {
  name    = "${var.project_name}-client-verification-rejected-${var.environment}"
  subject = "Your Client Profile Verification Has Been Rejected"
  html    = <<-EOT
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
    .container { max-width: 600px; margin: 0 auto; padding: 20px; }
    .header { background-color: #f44336; color: white; padding: 20px; text-align: center; }
    .content { background-color: #f9f9f9; padding: 30px; }
    .footer { text-align: center; padding: 20px; color: #777; font-size: 12px; }
    .alert { background-color: #ffebee; border-left: 4px solid #f44336; padding: 12px; margin: 15px 0; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Verification Rejected</h1>
    </div>
    <div class="content">
      <h2>Hello {{clientName}},</h2>
      <p>We regret to inform you that your client profile verification has been rejected.</p>
      <div class="alert">
        <strong>Notice:</strong> Your client profile verification request could not be approved at this time.
      </div>
      <p><strong>Client Profile Details:</strong></p>
      <ul>
        <li>Client Name: {{clientName}}</li>
        <li>Client Profile ending in: {{clientProfileLast4}}</li>
        <li>Rejection Date: {{rejectedDate}}</li>
        <li>Reviewed By: {{agentName}}</li>
      </ul>
      <p><em>For security, we only display the last 4 digits of your client profile number.</em></p>
      <p>If you have any questions about this decision or need assistance with resubmitting your verification, please contact {{agentName}} or our support team.</p>
      <p>Please log into your Scrooge Bank App/website to view your profile or contact your agent for more info.</p>
    </div>
    <div class="footer">
      <p>This is an automated message. Please do not reply to this email.</p>
      <p>&copy; {{year}} ${var.project_name}. All rights reserved.</p>
    </div>
  </div>
</body>
</html>
EOT
  text    = <<-EOT
Hello {{clientName}},

We regret to inform you that your client profile verification has been rejected.

Notice: Your client profile verification request could not be approved at this time.

Client Profile Details:
- Client Name: {{clientName}}
- Client Profile ending in: {{clientProfileLast4}}
- Rejection Date: {{rejectedDate}}
- Reviewed By: {{agentName}}

For security, we only display the last 4 digits of your client profile number.

If you have any questions about this decision or need assistance with resubmitting your verification, please contact {{agentName}} or our support team.

Please log into your Scrooge Bank App/website to view your profile or contact your agent for more info.

This is an automated message. Please do not reply to this email.

© {{year}} ${var.project_name}. All rights reserved.
EOT
}

resource "aws_ses_template" "client_deleted" {
  name    = "${var.project_name}-client-deleted-${var.environment}"
  subject = "Your Client Profile Has Been Deactivated"
  html    = <<-EOT
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
    .container { max-width: 600px; margin: 0 auto; padding: 20px; }
    .header { background-color: #f44336; color: white; padding: 20px; text-align: center; }
    .content { background-color: #f9f9f9; padding: 30px; }
    .footer { text-align: center; padding: 20px; color: #777; font-size: 12px; }
    .alert { background-color: #ffebee; border-left: 4px solid #f44336; padding: 12px; margin: 15px 0; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Client Profile Deactivated</h1>
    </div>
    <div class="content">
      <h2>Hello {{clientName}},</h2>
      <p>Your client profile has been deactivated.</p>
      <div class="alert">
        <strong>Notice:</strong> This client profile is no longer active in our system.
      </div>
      <p><strong>Deactivation Details:</strong></p>
      <ul>
        <li>Client Profile ending in: {{clientProfileLast4}}</li>
        <li>Deactivation Date: {{deleteDate}}</li>
        <li>Deactivated By: {{agentName}}</li>
      </ul>
      <p><em>For security, we only display the last 4 digits of your client profile number.</em></p>
      <p>If you believe this was done in error or wish to reactivate your client profile, please contact {{agentName}} or our support team.</p>
      <p>Thank you for being a valued client.</p>
    </div>
    <div class="footer">
      <p>This is an automated message. Please do not reply to this email.</p>
      <p>&copy; {{year}} ${var.project_name}. All rights reserved.</p>
    </div>
  </div>
</body>
</html>
EOT
  text    = <<-EOT
Hello {{clientName}},

Your client profile has been deactivated.

Notice: This client profile is no longer active in our system.

Deactivation Details:
- Client Profile ending in: {{clientProfileLast4}}
- Deactivation Date: {{deleteDate}}
- Deactivated By: {{agentName}}

For security, we only display the last 4 digits of your client profile number.

If you believe this was done in error or wish to reactivate your client profile, please contact {{agentName}} or our support team.

Thank you for being a valued client.

This is an automated message. Please do not reply to this email.

© {{year}} ${var.project_name}. All rights reserved.
EOT
}
