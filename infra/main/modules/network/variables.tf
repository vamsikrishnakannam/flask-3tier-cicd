variable "vpc_cidr" {
  description = "VPC CIDR block"
}

variable "public_subnet_cidr" {
  description = "Primary public subnet CIDR block"
}

variable "availability_zone" {
  description = "Primary availability zone"
}

variable "private_subnet_cidr" {
  description = "Private subnet CIDR block"
}

variable "public_subnet_2_cidr" {
  description = "Second public subnet CIDR block"
}

variable "availability_zone_2" {
  description = "Second availability zone"
}
