terraform {
  backend "s3" {}
}

resource "aws_security_group" "web_sg" {
  name = "cad-web-sg"
  description = "Security group for CAD web server."

  ingress {
    description = "SSH Access"
    from_port = 22
    to_port = 22
    protocol = "tcp"
    cidr_blocks = [var.admin_ip]
  }
  ingress {
    description = "HTTP Access"
    from_port = 80
    to_port = 80
    protocol = "tcp"
    cidr_blocks = [var.admin_ip]
  }
  egress {
    description = "Allow outbound HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}



resource "aws_instance" "web" {
  ami           = [var.ami]
  instance_type = "t3.micro"
  vpc_security_group_ids = [aws_security_group.web_sg.id]
  key_name = "vockey"
  user_data = file("${path.module}/ec2_init_config.sh")
}