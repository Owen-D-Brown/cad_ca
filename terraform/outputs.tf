output "ec2_public_ip" {
  description = "Public IP address of the CAD server"
  value       = aws_eip.ec2-ip.public_ip
}
