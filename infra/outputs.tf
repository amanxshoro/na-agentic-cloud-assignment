# ---------------------------------------------------------------------------
# Outputs – infrastructure specifications & IP configuration (Task 1/2 docs)
# ---------------------------------------------------------------------------
output "instance_id" {
  description = "EC2 instance ID"
  value       = aws_instance.server.id
}

output "public_ip" {
  description = "Elastic public IP of the server (SSH / demo access)"
  value       = aws_eip.server.public_ip
}

output "vpc_id" {
  value = aws_vpc.agentic.id
}

output "public_subnet_cidr" {
  value = aws_subnet.public.cidr_block
}

output "private_subnet_cidr" {
  value = aws_subnet.private.cidr_block
}

output "private_subnet_has_internet" {
  description = "Private subnet deliberately has no internet gateway route"
  value       = false
}

output "ssh_command" {
  description = "Ready-to-use SSH command"
  value       = "ssh -i <private_key> ubuntu@${aws_eip.server.public_ip}"
}

output "infrastructure_specifications" {
  description = "Documented VM specifications (Task 1 deliverable)"
  value = {
    os             = "Ubuntu Server 24.04 LTS (HVM, gp3)"
    instance_type  = aws_instance.server.instance_type
    vcpus          = 1
    ram_gib        = 1
    root_volume_gb = var.root_volume_gb
    region         = var.aws_region
    public_ip      = aws_eip.server.public_ip
    public_subnet  = aws_subnet.public.cidr_block
    private_subnet = aws_subnet.private.cidr_block
    security_group = aws_security_group.server.name
  }
}
