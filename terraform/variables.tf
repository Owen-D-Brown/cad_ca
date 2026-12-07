variable "admin_ip" {
  description = "private ip address"
  type        = string
  sensitive   = true
}

variable "ami" {
  description = "ami"
  type        = string
  sensitive   = true
}

variable "admin_db_pass" {
  description = "postgres db password"
  type        = string
  sensitive   = true
}

variable "flask_secret_key" {
  type      = string
  sensitive = true
}

variable "user_db_pass" {
  type = string
  sensitive = true
}