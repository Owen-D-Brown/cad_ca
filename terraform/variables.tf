variable "admin_ip" {
  description = "private ip address"
  type = string
  sensitive = true
}
variable "bucket_id" {
  description = "s3 bucket instance"
  type = string
  sensitive = true
}
variable "ami" {
  description = "ami"
  type = string
  sensitive = true
}