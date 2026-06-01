output "frontend_public_ip" {
  value = module.compute.frontend_public_ip
}

output "backend_private_ip" {
  value = module.compute.backend_private_ip
}

output "mysql_private_ip" {
  value = module.compute.mysql_private_ip
}

output "alb_dns_name" {
  value = module.alb.alb_dns_name
}