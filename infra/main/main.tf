locals {
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

module "network" {
  source = "./modules/network"

  vpc_cidr             = var.vpc_cidr
  public_subnet_cidr   = var.public_subnet_cidr
  availability_zone    = var.availability_zone
  private_subnet_cidr  = var.private_subnet_cidr
  public_subnet_2_cidr = var.public_subnet_2_cidr
  availability_zone_2  = var.availability_zone_2
}

module "security" {
  source = "./modules/security"

  vpc_id     = module.network.vpc_id
  admin_cidr = var.admin_cidr
}

module "compute" {
  source = "./modules/compute"

  ami_id            = var.ami_id
  instance_type     = var.instance_type
  key_name          = var.key_name
  public_subnet_id  = module.network.public_subnet_id
  private_subnet_id = module.network.private_subnet_id
  frontend_sg_id    = module.security.frontend_sg_id
  backend_sg_id     = module.security.backend_sg_id
  mysql_sg_id       = module.security.mysql_sg_id
}

module "alb" {
  source = "./modules/alb"

  vpc_id             = module.network.vpc_id
  public_subnet_id   = module.network.public_subnet_id
  public_subnet_2_id = module.network.public_subnet_2_id
  alb_sg_id          = module.security.alb_sg_id
  frontend_ec2_id    = module.compute.frontend_ec2_id
}
