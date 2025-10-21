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

# Security Group for SFTP Server
resource "aws_security_group" "sftp_sg" {
  name_prefix = "${var.project_name}-${var.environment}-sftp-"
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

# User Data Script for SFTP Server Setup
locals {
  user_data = base64encode(templatefile("${path.module}/user_data.sh", {
    project_name = var.project_name
    environment  = var.environment
  }))
}

# EC2 Instance for SFTP Server
resource "aws_instance" "sftp_server" {
  ami                     = data.aws_ami.amazon_linux.id
  instance_type          = var.instance_type
  key_name               = var.key_pair_name != "" ? var.key_pair_name : null
  vpc_security_group_ids  = [aws_security_group.sftp_sg.id]
  subnet_id              = var.private_subnet_ids[0] # Place in first private subnet
  iam_instance_profile   = aws_iam_instance_profile.sftp_ec2_profile.name
  user_data              = local.user_data

  # Enable detailed monitoring
  monitoring = true

  # Root volume configuration
  root_block_device {
    volume_type           = "gp3"
    volume_size           = 20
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