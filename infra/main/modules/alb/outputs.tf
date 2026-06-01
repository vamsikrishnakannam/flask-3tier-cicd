output "alb_dns_name" {
  value = aws_lb.flask_lb.dns_name
}
