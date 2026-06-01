variable "ami_id" {
  description = "AMI ID for EC2 instances"
}

variable "instance_type" {
  description = "EC2 instance type"
}

variable "key_name" {
  description = "Key pair name"
}

variable "public_subnet_id" {
  description = "Public subnet ID for the frontend instance"
}

variable "private_subnet_id" {
  description = "Private subnet ID for backend and MySQL instances"
}

variable "frontend_sg_id" {
  description = "Frontend security group ID"
}

variable "backend_sg_id" {
  description = "Backend security group ID"
}

variable "mysql_sg_id" {
  description = "MySQL security group ID"
}
