# ---------------------------------------------------------------------------
# Input variables
# ---------------------------------------------------------------------------
variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "ap-south-1" # Mumbai – closest free-tier region for PK
}

variable "project" {
  description = "Project tag"
  type        = string
  default     = "sna-agentic-ai"
}

variable "vpc_cidr" {
  description = "VPC CIDR block"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  description = "Public subnet CIDR (web server tier)"
  type        = string
  default     = "10.0.1.0/24"
}

variable "private_subnet_cidr" {
  description = "Private subnet CIDR (database / worker tier)"
  type        = string
  default     = "10.0.2.0/24"
}

variable "instance_type" {
  description = "EC2 instance type (free tier: t2.micro)"
  type        = string
  default     = "t2.micro"
}

variable "root_volume_gb" {
  description = "Root EBS volume size in GiB (free tier up to 30)"
  type        = number
  default     = 20
}

variable "admin_cidr" {
  description = "Administrator public IP in CIDR form (x.x.x.x/32) allowed to SSH"
  type        = string
  default     = "0.0.0.0/0" # tighten before applying: your-ip/32
}

variable "key_name" {
  description = "Name of the AWS key pair for SSH"
  type        = string
  default     = "agentic-admin"
}

variable "public_key_path" {
  description = "Path to the SSH public key uploaded to AWS"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}
