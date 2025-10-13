output "dns_name" {
  description = "The DNS name of the Application Load Balancer."
  value       = aws_lb.main.dns_name
}

output "listener_arn" {
  description = "The ARN of the main HTTP listener."
  value       = aws_lb_listener.http.arn
}

