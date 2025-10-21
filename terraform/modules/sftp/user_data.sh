#!/bin/bash
# User Data Script for SFTP Server Setup

# Update system
dnf update -y

# Install required packages
dnf install -y openssh openssh-server python3 python3-pip awslogs

# Enable and start SSH service
systemctl enable sshd
systemctl start sshd

# Create SFTP directory structure
mkdir -p /home/ec2-user/sftp/transactions
chown -R ec2-user:ec2-user /home/ec2-user/sftp

# Set up CloudWatch logs agent configuration
cat > /etc/awslogs/awslogs.conf << EOF
[general]
state_file = /var/lib/awslogs/agent-state

[/var/log/messages]
datetime_format = %b %d %H:%M:%S
file = /var/log/messages
buffer_duration = 5000
log_stream_name = {instance_id}/var/log/messages
initial_position = start_of_file
log_group_name = /aws/ec2/${project_name}-${environment}-sftp

[/var/log/secure]
datetime_format = %b %d %H:%M:%S
file = /var/log/secure
buffer_duration = 5000
log_stream_name = {instance_id}/var/log/secure
initial_position = start_of_file
log_group_name = /aws/ec2/${project_name}-${environment}-sftp

[/home/ec2-user/sftp/transactions/app.log]
datetime_format = %Y-%m-%d %H:%M:%S
file = /home/ec2-user/sftp/transactions/app.log
buffer_duration = 5000
log_stream_name = {instance_id}/sftp-app
initial_position = start_of_file
log_group_name = /aws/ec2/${project_name}-${environment}-sftp
EOF

# Start CloudWatch logs agent
systemctl enable awslogsd
systemctl start awslogsd

# Create a placeholder for the transaction generation script
cat > /home/ec2-user/sftp/README.md << EOF
# SFTP Transaction Server

This server is ready for transaction file generation.

## Setup Instructions:
1. Upload your transaction generation scripts to /home/ec2-user/sftp/
2. Set up systemd service for automated transaction generation
3. Scripts should place JSON files in /home/ec2-user/sftp/transactions/

## Directory Structure:
- /home/ec2-user/sftp/transactions/ - Transaction JSON files go here
- /home/ec2-user/sftp/ - Main SFTP directory

## Logs:
- Application logs: /home/ec2-user/sftp/transactions/app.log
- System logs are forwarded to CloudWatch
EOF

chown ec2-user:ec2-user /home/ec2-user/sftp/README.md

# Create log file for application
touch /home/ec2-user/sftp/transactions/app.log
chown ec2-user:ec2-user /home/ec2-user/sftp/transactions/app.log

# Set up proper permissions
chmod 755 /home/ec2-user/sftp
chmod 755 /home/ec2-user/sftp/transactions

# User Data Script for SFTP Server Setup
sudo mv sftp.service /etc/systemd/system
sudo systemctl daemon-reload
sudo systemctl enable sftp.service
sudo systemctl start sftp.service


echo "SFTP Server setup completed successfully" >> /var/log/user-data.log