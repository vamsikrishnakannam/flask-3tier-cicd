variable "vpc_id" {
  description = "VPC ID"
}

variable "public_subnet_id" {
  description = "First public subnet ID"
}

variable "public_subnet_2_id" {
  description = "Second public subnet ID"
}

variable "alb_sg_id" {
  description = "ALB security group ID"
}

variable "frontend_ec2_id" {
  description = "Frontend EC2 instance ID for ALB target group attachment"
}
