output "zone_id" {
  description = "The hosted zone ID"
  value       = aws_route53_zone.main.zone_id
}

output "zone_name" {
  description = "The hosted zone name"
  value       = aws_route53_zone.main.name
}

output "name_servers" {
  description = "The name servers for the hosted zone"
  value       = aws_route53_zone.main.name_servers
}

output "cloudfront_record_name" {
  description = "The FQDN of the CloudFront record"
  value       = aws_route53_record.cloudfront.fqdn
}

output "alb_record_name" {
  description = "The FQDN of the ALB record (if created)"
  value       = var.create_alb_record ? aws_route53_record.alb[0].fqdn : null
}
