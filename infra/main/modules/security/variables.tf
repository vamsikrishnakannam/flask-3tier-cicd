variable "vpc_id" {
  description = "VPC ID"
  type        = string
}

variable "admin_cidr" {
  description = "CIDR allowed to SSH into instances (use your public IP /32)"
  type        = string
}
