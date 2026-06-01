resource "aws_instance" "frontend_ec2" {
  ami                         = var.ami_id
  instance_type               = var.instance_type
  subnet_id                   = var.public_subnet_id
  vpc_security_group_ids      = [var.frontend_sg_id]
  key_name                    = var.key_name
  associate_public_ip_address = true

  tags = {
    Name = "frontend-ec2"
  }
}

resource "aws_instance" "backend_ec2" {
  ami                    = var.ami_id
  instance_type          = var.instance_type
  subnet_id              = var.private_subnet_id
  vpc_security_group_ids = [var.backend_sg_id]
  key_name               = var.key_name

  tags = {
    Name = "backend-ec2"
  }
}

resource "aws_instance" "mysql_ec2" {
  ami                    = var.ami_id
  instance_type          = var.instance_type
  subnet_id              = var.private_subnet_id
  vpc_security_group_ids = [var.mysql_sg_id]
  key_name               = var.key_name

  tags = {
    Name = "mysql-ec2"
  }
}
