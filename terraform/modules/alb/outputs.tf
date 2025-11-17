output "dns_name" {
  description = "The DNS name of the Application Load Balancer."
  value       = aws_lb.main.dns_name
}

output "listener_arn" {
  description = "The ARN of the HTTPS listener (port 443)."
  value       = aws_lb_listener.https.arn
}

output "http_listener_arn" {
  description = "The ARN of the HTTP listener (port 80)."
  value       = aws_lb_listener.http.arn
}

output "https_listener_arn" {
  description = "The ARN of the HTTPS listener (port 443)."
  value       = aws_lb_listener.https.arn
}

