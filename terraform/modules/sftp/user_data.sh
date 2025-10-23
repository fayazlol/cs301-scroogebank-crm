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

# Write mock_transactions.py script
cat > /home/ec2-user/sftp/transactions/mock_transactions.py << 'MOCK_SCRIPT_EOF'
${mock_transactions_script}
MOCK_SCRIPT_EOF

chown ec2-user:ec2-user /home/ec2-user/sftp/transactions/mock_transactions.py
chmod +x /home/ec2-user/sftp/transactions/mock_transactions.py

# Write sftp.service systemd service file
cat > /etc/systemd/system/sftp.service << 'SERVICE_EOF'
${sftp_service_content}
SERVICE_EOF

# Reload systemd, enable and start the service
systemctl daemon-reload
systemctl enable sftp.service
systemctl start sftp.service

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

# Create log file for application
touch /home/ec2-user/sftp/transactions/app.log
chown ec2-user:ec2-user /home/ec2-user/sftp/transactions/app.log

# Set up proper permissions
chmod 755 /home/ec2-user/sftp
chmod 755 /home/ec2-user/sftp/transactions

echo "SFTP Server setup completed successfully" >> /var/log/user-data.log