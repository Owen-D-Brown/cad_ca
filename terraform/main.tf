terraform {
  backend "s3" {
    region = "us-east-1"
  }
}

# Security Groups

# Security group config for the EC2 instance
resource "aws_security_group" "web_sg" {
  name        = "cad-web-sg"
  description = "Security group for CAD web server."

  ingress {
    description = "SSH Access"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.admin_ip]
  }
  ingress {
    description = "HTTP Access"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = [var.admin_ip]
  }

}

resource "aws_security_group" "db_sg" {
  name        = "cad-db-sg"
  description = "Allow Postgres access from EC2"
  vpc_id      = data.aws_vpc.default.id


}
resource "aws_vpc_security_group_egress_rule" "https" {
  security_group_id = aws_security_group.web_sg.id

  description = "Allow outbound HTTPS"
  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
  cidr_ipv4   = "0.0.0.0/0"
}


resource "aws_vpc_security_group_ingress_rule" "postgres-from-ec2" {
  ip_protocol                  = "tcp"
  security_group_id            = aws_security_group.db_sg.id
  referenced_security_group_id = aws_security_group.web_sg.id
  from_port                    = 5432
  to_port                      = 5432

}

resource "aws_vpc_security_group_egress_rule" "postgres-to-rds" {
  ip_protocol                  = "tcp"
  security_group_id            = aws_security_group.web_sg.id
  referenced_security_group_id = aws_security_group.db_sg.id
  from_port                    = 5432
  to_port                      = 5432
}


# Subnetting

data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

resource "aws_db_subnet_group" "cad" {
  name       = "cad-db-subnet-group"
  subnet_ids = data.aws_subnets.default.ids

  tags = {
    Name = "CAD subnet group for RDS access"
  }
}

# Instances

# EC2 Instance
resource "aws_instance" "web" {
  ami           = var.ami
  instance_type = "t3.micro"
  key_name      = "vockey"
  user_data = templatefile("${path.module}/ec2_init_config.sh",
    {
      admin_db_pass = var.admin_db_pass,
      db_host = aws_db_instance.db_instance.address,
      flask_secret_key = var.flask_secret_key,
      user_db_pass = var.user_db_pass

    })
  vpc_security_group_ids = [aws_security_group.web_sg.id]
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

}

# RDS Instance
resource "aws_db_instance" "db_instance" {
  engine                 = "postgres"
  multi_az               = false
  identifier             = "cad-rds-db-instance"
  username               = "cadrdsdb"
  password               = var.admin_db_pass
  instance_class         = "db.t3.micro"
  allocated_storage      = 20
  storage_type           = "gp3"
  db_subnet_group_name   = aws_db_subnet_group.cad.name
  vpc_security_group_ids = [aws_security_group.db_sg.id]
  db_name                = "cad"
  skip_final_snapshot    = true
  #final_snapshot_identifier = "cad-postgres-final-snapshot"
  publicly_accessible     = false
  storage_encrypted       = true
  backup_retention_period = 1
}
/*
resource "aws_secretsmanager_secret" "db_creds" {
  name = "cad/db-creds"
}

resource "aws_secretsmanager_secret_version" "db_creds" {
  secret_id = aws_secretsmanager_secret.db_creds.id

  secret_string = jsonencode({
    username = "cadrdsdb"
    password = var.admin_db_pass
    host     = aws_db_instance.db_instance.address
    database = "cad"
  })
}

# IAM Policy

resource "aws_iam_policy" "read_db_creds" {
  name        = "cad-read-db-secret"
  description = "Allow EC2 to get RDS Creds"

  policy = jsonencode({
    Statement = [{
      Effect = "Allow"
      Action = [
        "secretsmanager:GetSecretValue"
      ]
      Resource = aws_secretsmanager_secret.db_creds.arn
    }]
  })
}
# IAM Role for secret access
resource "aws_iam_role" "ec2_secrets_role" {
  name = "cad-ec2-secrets-role"
  assume_role_policy = jsonencode({
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "ec2.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })
}

# Attach IAM Policy
resource "aws_iam_role_policy_attachment" "ec2_secrets" {
  role       = aws_iam_role.ec2_secrets_role.name
  policy_arn = aws_iam_policy.read_db_creds.arn
}

resource "aws_iam_instance_profile" "ec2_secrets" {
  name = "cad-ec2-secrets-profile"
  role = aws_iam_role.ec2_secrets_role.name
}
*/
