output "ecr_repository_url" {
  description = "The URL of the ECR repository for your application image."
  value       = aws_ecr_repository.main.repository_url
}
