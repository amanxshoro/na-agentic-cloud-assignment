# ============================================================================
# Task 1 + Task 2: Cloud Platform Setup & Network Infrastructure
#
# Provisions on AWS (free-tier eligible resources):
#   * VPC with public + private subnets across two AZs
#   * Internet gateway, route tables, Elastic IP
#   * Ubuntu Server 24.04 LTS virtual machine (t2.micro = free tier)
#   * Security groups (SSH restricted, HTTP/HTTPS open, app on localhost)
#   * Key pair for SSH administration
#
#   terraform init
#   terraform plan
#   terraform apply -var="admin_cidr=$(curl -s https://checkip.amazonaws.com)/32"
# ============================================================================

terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# ---------------------------------------------------------------------------
# Data: latest official Ubuntu 24.04 LTS AMI (free-tier eligible)
# ---------------------------------------------------------------------------
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

data "aws_availability_zones" "available" {
  state = "available"
}

# ===========================================================================
# Task 2 – Network infrastructure (VPC / subnets / gateways / IPs)
# ===========================================================================
resource "aws_vpc" "agentic" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = { Name = "agentic-ai-vpc", Project = var.project }
}

resource "aws_internet_gateway" "agentic" {
  vpc_id = aws_vpc.agentic.id
  tags   = { Name = "agentic-ai-igw", Project = var.project }
}

resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.agentic.id
  cidr_block              = var.public_subnet_cidr
  availability_zone       = data.aws_availability_zones.available.names[0]
  map_public_ip_on_launch = true

  tags = { Name = "agentic-public-1a", Project = var.project }
}

resource "aws_subnet" "private" {
  vpc_id            = aws_vpc.agentic.id
  cidr_block        = var.private_subnet_cidr
  availability_zone = data.aws_availability_zones.available.names[0]

  tags = { Name = "agentic-private-1a", Project = var.project }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.agentic.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.agentic.id
  }
  tags = { Name = "agentic-public-rt", Project = var.project }
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

# Private subnet has NO route to the internet gateway – instances inside
# cannot be reached from outside (used for future DB / worker tiers).
resource "aws_route_table" "private" {
  vpc_id = aws_vpc.agentic.id
  tags   = { Name = "agentic-private-rt", Project = var.project }
}

resource "aws_route_table_association" "private" {
  subnet_id      = aws_subnet.private.id
  route_table_id = aws_route_table.private.id
}

# Elastic IP for the public network interface of the server
resource "aws_eip" "server" {
  domain = "vpc"
  tags   = { Name = "agentic-server-eip", Project = var.project }
}

# ===========================================================================
# Task 1 – Linux virtual machine (Ubuntu Server, free-tier sizing)
# ===========================================================================
resource "aws_key_pair" "admin" {
  key_name   = var.key_name
  public_key = file(var.public_key_path)
  tags       = { Project = var.project }
}

resource "aws_instance" "server" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.instance_type # t2.micro: 1 vCPU, 1 GiB RAM
  subnet_id                   = aws_subnet.public.id
  key_name                    = aws_key_pair.admin.id
  associate_public_ip_address = false # EIP attached below
  vpc_security_group_ids      = [aws_security_group.server.id]

  root_block_device {
    volume_size = var.root_volume_gb # 20 GiB gp3 (free tier: up to 30 GiB)
    volume_type = "gp3"
    encrypted   = true
  }

  user_data = file("${path.module}/../deploy/cloud-init.yaml")

  metadata_options {
    http_tokens = "required" # IMDSv2 only – hardening
  }

  tags = { Name = "agentic-ai-server", Project = var.project }
}

resource "aws_eip_association" "server" {
  instance_id   = aws_instance.server.id
  allocation_id = aws_eip.server.id
}

# ===========================================================================
# Task 2 – Security groups / firewall rules / access policies
# ===========================================================================
resource "aws_security_group" "server" {
  name        = "agentic-ai-sg"
  description = "SSH (admin IP only), HTTP/HTTPS public, app on localhost"
  vpc_id      = aws_vpc.agentic.id

  # SSH – restricted to the administrator's public IP
  ingress {
    description = "SSH from administrator only"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.admin_cidr]
  }

  # HTTP / HTTPS – public web access (nginx reverse proxy)
  ingress {
    description = "HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # Application port is NOT exposed publicly – only reachable from the
  # instance itself / VPC via the nginx reverse proxy on 127.0.0.1:8000.
  ingress {
    description     = "App port from inside the VPC only"
    from_port       = 8000
    to_port         = 8000
    protocol        = "tcp"
    security_groups = [aws_security_group.server.id]
  }

  egress {
    description = "All outbound (apt, pip, LLM API calls)"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "agentic-ai-sg", Project = var.project }
}
