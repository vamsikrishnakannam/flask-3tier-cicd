variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Project name (used as a tag and resource prefix)"
  type        = string
  default     = "flask-3tier"
}

variable "environment" {
  description = "Deployment environment (dev / staging / prod)"
  type        = string
  default     = "dev"
}

variable "vpc_cidr" {
  description = "VPC CIDR block"
  type        = string
}

variable "public_subnet_cidr" {
  description = "Primary public subnet CIDR"
  type        = string
}

variable "public_subnet_2_cidr" {
  description = "Second public subnet CIDR (multi-AZ)"
  type        = string
}

variable "private_subnet_cidr" {
  description = "Private subnet CIDR"
  type        = string
}

variable "availability_zone" {
  description = "Primary availability zone"
  type        = string
}

variable "availability_zone_2" {
  description = "Second availability zone (multi-AZ)"
  type        = string
}

variable "ami_id" {
  description = "AMI ID for EC2 instances"
  type        = string
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t3.micro"
}

variable "key_name" {
  description = "Existing EC2 key pair name in the target region"
  type        = string
}

variable "admin_cidr" {
  description = "CIDR allowed to SSH into instances (use your public IP /32 — never 0.0.0.0/0)"
  type        = string
}
