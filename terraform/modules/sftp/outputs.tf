output "sftp_instance_id" {
  description = "ID of the SFTP EC2 instance"
  value       = aws_instance.sftp_server.id
}

output "sftp_private_ip" {
  description = "Private IP address of the SFTP server"
  value       = aws_instance.sftp_server.private_ip
}

output "sftp_security_group_id" {
  description = "ID of the SFTP security group"
  value       = aws_security_group.sftp_sg.id
}

output "sftp_instance_profile_name" {
  description = "Name of the IAM instance profile for SFTP server"
  value       = aws_iam_instance_profile.sftp_ec2_profile.name
}

output "sftp_log_group_name" {
  description = "Name of the CloudWatch log group for SFTP server"
  value       = aws_cloudwatch_log_group.sftp_logs.name
}

output "sftp_transactions_path" {
  description = "Path where transaction files are stored on SFTP server"
  value       = "/home/ec2-user/sftp/transactions"
}

output "sftp_hostname" {
  description = "Hostname for Lambda to connect via SFTP"
  value       = aws_instance.sftp_server.private_ip
}

output "sftp_username" {
  description = "Username for SFTP connection"
  value       = "ec2-user"
}