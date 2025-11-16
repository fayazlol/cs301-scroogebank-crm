# Get the latest Amazon Linux 2023 AMI
data "aws_ami" "amazon_linux" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-*-x86_64"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# Generate SSH key pair for Lambda to connect to SFTP
resource "tls_private_key" "sftp_key" {
  algorithm = "RSA"
  rsa_bits  = 4096
}

# Create AWS key pair from generated public key
resource "aws_key_pair" "sftp_key" {
  key_name   = "${var.project_name}-${var.environment}-sftp-key"
  public_key = tls_private_key.sftp_key.public_key_openssh

  tags = {
    Name        = "${var.project_name}-${var.environment}-sftp-key"
    Environment = var.environment
    Project     = var.project_name
  }
}

# Store private key in Secrets Manager for Lambda to use
resource "aws_secretsmanager_secret_version" "sftp_private_key" {
  secret_id = var.sftp_secret_id
  secret_string = jsonencode({
    private_key = tls_private_key.sftp_key.private_key_pem
    host        = aws_instance.sftp_server.private_ip
    username    = "ec2-user"
    port        = 22
  })

  depends_on = [aws_instance.sftp_server]
}

# Security Group for SFTP Server
resource "aws_security_group" "sftp_sg" {
  name_prefix = "${var.project_name}-${var.environment}-sftp-"
  description = "Security group for SFTP server allowing SSH/SFTP access"
  vpc_id      = var.vpc_id

  # SSH/SFTP access from allowed CIDR blocks
  ingress {
    description = "SSH/SFTP access"
    from_port   = var.sftp_port
    to_port     = var.sftp_port
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidr_blocks
  }

  # Outbound internet access for updates and package installation
  egress {
    description = "All outbound traffic"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-sftp-sg"
    Environment = var.environment
    Project     = var.project_name
  }
}

# IAM Role for EC2 Instance
resource "aws_iam_role" "sftp_ec2_role" {
  name = "${var.project_name}-${var.environment}-sftp-ec2-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ec2.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name        = "${var.project_name}-${var.environment}-sftp-ec2-role"
    Environment = var.environment
    Project     = var.project_name
  }
}

# IAM Instance Profile for EC2
resource "aws_iam_instance_profile" "sftp_ec2_profile" {
  name = "${var.project_name}-${var.environment}-sftp-ec2-profile"
  role = aws_iam_role.sftp_ec2_role.name

  tags = {
    Name        = "${var.project_name}-${var.environment}-sftp-ec2-profile"
    Environment = var.environment
    Project     = var.project_name
  }
}

# Optional: Attach SSM policy for easier management
resource "aws_iam_role_policy_attachment" "sftp_ssm_policy" {
  role       = aws_iam_role.sftp_ec2_role.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

# User Data Script for SFTP Server Setup with embedded mock_transactions.py
locals {
  mock_transactions_script = file("${path.module}/../../../backend/transaction/mock-sftp/mock_transactions.py")
  sftp_service_file        = file("${path.module}/../../../backend/transaction/mock-sftp/sftp.service")

  user_data = templatefile("${path.module}/user_data.sh", {
    project_name             = var.project_name
    environment              = var.environment
    mock_transactions_script = local.mock_transactions_script
    sftp_service_content     = local.sftp_service_file
  })
}

# EC2 Instance for SFTP Server
resource "aws_instance" "sftp_server" {
  ami                    = data.aws_ami.amazon_linux.id
  instance_type          = var.instance_type
  key_name               = aws_key_pair.sftp_key.key_name
  vpc_security_group_ids = [aws_security_group.sftp_sg.id]
  subnet_id              = var.private_subnet_ids[0] # Place in first private subnet
  iam_instance_profile   = aws_iam_instance_profile.sftp_ec2_profile.name
  user_data              = base64encode(local.user_data)

  # Enable detailed monitoring
  monitoring = true

  # Require IMDSv2
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
    instance_metadata_tags      = "enabled"
  }

  # Root volume configuration
  root_block_device {
    volume_type           = "gp3"
    volume_size           = 30
    delete_on_termination = true
    encrypted             = true

    tags = {
      Name        = "${var.project_name}-${var.environment}-sftp-root-volume"
      Environment = var.environment
      Project     = var.project_name
    }
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-sftp-server"
    Environment = var.environment
    Project     = var.project_name
    Purpose     = "SFTP Transaction File Server"
  }

  lifecycle {
    create_before_destroy = true
    ignore_changes        = [user_data]
  }
}

# CloudWatch Log Group for SFTP Server logs
resource "aws_cloudwatch_log_group" "sftp_logs" {
  name              = "/aws/ec2/${var.project_name}-${var.environment}-sftp"
  retention_in_days = 7

  tags = {
    Name        = "${var.project_name}-${var.environment}-sftp-logs"
    Environment = var.environment
    Project     = var.project_name
  }
}