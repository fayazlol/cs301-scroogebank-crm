output "ecr_repository_url" {
  description = "The URL of the ECR repository for your application image."
  value       = data.aws_ecr_repository.main.repository_url
}

output "task_role_arn" {
  description = "ARN of the ECS task role (for application permissions)"
  value       = aws_iam_role.ecs_task_role.arn
}

output "task_execution_role_arn" {
  description = "ARN of the ECS task execution role (for ECS agent)"
  value       = aws_iam_role.ecs_task_execution_role.arn
}
