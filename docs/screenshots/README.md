# Screenshots directory

Required screenshots for the technical report (`../TECHNICAL_REPORT.html` → PDF).

## Captured from the running system (local test / cloud demo)

| File | Shows |
|------|-------|
| `01_web_interface.png` | Agentic AI web chat interface (`http://<ip>/`) |
| `02_agent_multitool.png` | Agent executing ≥2 tool tasks in one instruction |
| `03_api_response.png` | `POST /api/agent` JSON response with step trace |
| `04_database_rows.png` | PostgreSQL rows: requests / execution history / results |
| `05_infra_terraform.png` | Terraform output / EC2 instance specifications |
| `06_network_security.png` | VPC, subnets, security groups, ufw status |
| `07_linux_monitoring.png` | systemctl / ss / ufw / free / df monitoring output |
| `08_security.png` | SSH hardening, env-var credentials (masked), backup files |

## How to capture the cloud screenshots (after `terraform apply`)

1. AWS Console → EC2 → Instances → select `agentic-ai-server` (specs screenshot).
2. AWS Console → VPC → Subnets/Route tables → screenshot topology.
3. AWS Console → EC2 → Security Groups → `agentic-ai-sg` inbound rules.
4. SSH into the server and run `scripts/monitoring_demo.sh`.
5. Browser → `http://<public-ip>/` → run an example prompt → screenshot.
6. `psql -d agentic_ai_db -c "SELECT * FROM agent_requests ORDER BY id DESC LIMIT 5;"` → screenshot.

> No real credentials appear in any screenshot (passwords/API keys are masked).
