output "ec2_public_ip" {
  description = "Public IP address of the CAD server"
  value       = aws_instance.web.public_ip
}