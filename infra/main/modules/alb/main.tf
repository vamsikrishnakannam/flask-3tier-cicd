resource "aws_lb" "flask_lb" {
  name               = "flask-lb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [var.alb_sg_id]
  subnets            = [var.public_subnet_id, var.public_subnet_2_id]

  tags = {
    Name = "flask-lb"
  }
}

resource "aws_lb_target_group" "flask_tg" {
  name     = "flask-tg"
  port     = 80
  protocol = "HTTP"
  vpc_id   = var.vpc_id

  health_check {
    path                = "/"
    protocol            = "HTTP"
    matcher             = "200-399"
    interval            = 30
    timeout             = 5
    healthy_threshold   = 2
    unhealthy_threshold = 2
  }

  tags = {
    Name = "flask-tg"
  }
}

resource "aws_lb_target_group_attachment" "flask_attachment" {
  target_group_arn = aws_lb_target_group.flask_tg.arn
  target_id        = var.frontend_ec2_id
  port             = 80
}

resource "aws_lb_listener" "flask_listener" {
  load_balancer_arn = aws_lb.flask_lb.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.flask_tg.arn
  }
}
