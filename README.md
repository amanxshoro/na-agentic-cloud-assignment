# Cloud Infrastructure Setup for an Agentic AI System and Its Network

**Course:** System and Network Administration (SNA) — BS Information Technology, Part IV
**Assignment:** Cloud Infrastructure Setup for an Agentic AI System and Its Network
**Repository link file:** [`SUBMISSION/GITHUB_REPOSITORY_LINK.txt`](SUBMISSION/GITHUB_REPOSITORY_LINK.txt)

---

## 1. What this repository contains

A complete, working **Agentic AI application** plus all infrastructure, network,
Linux administration, database and security configuration required by the
assignment — organised task-by-task:

| Task | Requirement | Where it is implemented |
|------|-------------|-------------------------|
| **Task 1** — Cloud platform setup | Linux VM (Ubuntu 24.04), CPU/RAM/storage settings, documented specs | [`infra/`](infra/) (Terraform: EC2 `t2.micro`, 1 vCPU / 1 GiB / 20 GiB gp3), [`deploy/cloud-init.yaml`](deploy/cloud-init.yaml), specs in the report §2 |
| **Task 2** — Network infrastructure | VPC, public/private IPs, interfaces, security groups, SSH, secure communication | [`infra/main.tf`](infra/main.tf) (VPC `10.0.0.0/16`, public `10.0.1.0/24`, private `10.0.2.0/24`, IGW, routes, EIP, SG), [`deploy/firewall/ufw_rules.sh`](deploy/firewall/ufw_rules.sh) |
| **Task 3** — Linux server administration | Packages, web server, Python environment, user/permission management, monitoring | [`scripts/setup_server.sh`](scripts/setup_server.sh), [`deploy/nginx/agentic-ai.conf`](deploy/nginx/agentic-ai.conf), [`deploy/deploy.sh`](deploy/deploy.sh), [`scripts/monitoring_demo.sh`](scripts/monitoring_demo.sh) |
| **Task 4** — Agentic AI deployment | Agent that receives instructions & performs ≥2 tool tasks, LLM or local model, deployed & web-accessible | [`app/`](app/) (FastAPI + agent loop + 6 tools), [`deploy/systemd/agentic-ai.service`](deploy/systemd/agentic-ai.service) |
| **Task 5** — Database & storage | PostgreSQL, integrated with the app, stores requests/history/results, limited permissions | [`database/schema.sql`](database/schema.sql), [`database/init_db.sh`](database/init_db.sh), [`app/db.py`](app/db.py) |
| **Task 6** — Security & administration | Firewall, SSH keys, env-var credentials, hardening, backup/recovery | [`deploy/security/`](deploy/security/), [`deploy/firewall/`](deploy/firewall/), [`deploy/backup/`](deploy/backup/) |

## 2. The Agentic AI application

The agent receives a natural-language **instruction**, plans a **sequence of
tool calls** (plan → act → observe → repeat), and returns a final answer while
persisting everything to PostgreSQL.

**Tools (6):** `calculate` · `current_datetime` · `text_statistics` · `unit_convert` · `save_note` · `read_note`

**Planner back-ends:**
* **LLM function calling** — any OpenAI-compatible endpoint (`LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`; works with OpenAI, Groq, or a locally hosted Ollama/vLLM model).
* **Offline rule planner** — deterministic fallback so the agent still performs multi-step tool tasks with no API key (ideal for lab demonstration).

Example instruction that performs **two tool tasks in one run**:
> `Calculate 15*37+4 and save the result as math_result`

## 3. Quick start (local)

```bash
# 1. Python environment
python -m venv venv && source venv/bin/activate
pip install -r app/requirements.txt

# 2. Database (requires PostgreSQL)
export PG_APP_PASSWORD=$(openssl rand -hex 16)   # never commit this
sudo -u postgres database/init_db.sh
cp .env.example .env && $EDITOR .env             # fill PG_PASSWORD etc.

# 3. Run
cd app && uvicorn main:app --host 127.0.0.1 --port 8000
# open http://127.0.0.1:8000
```

## 4. Cloud deployment (Tasks 1–6)

**Step-by-step launch instructions (AWS free account → live system →
screenshots):** see [`docs/CLOUD_LAUNCH_GUIDE.md`](docs/CLOUD_LAUNCH_GUIDE.md).

```bash
# Infrastructure (VPC + Ubuntu VM + security groups)
cd infra
terraform init
terraform apply -var="admin_cidr=$(curl -s https://checkip.amazonaws.com)/32" \
                -var="public_key_path=~/.ssh/id_ed25519.pub"

# Server hardening + application
scp -i ~/.ssh/id_ed25519.pub deploy/security/ssh_hardening.sh ubuntu@<public_ip>:~/
ssh -i ~/.ssh/id_ed25519 ubuntu@<public_ip>
sudo scripts/setup_server.sh
git clone <this-repo-url> ~/repo && cd ~/repo
sudo deploy/deploy.sh <this-repo-url>
sudo deploy/security/ssh_hardening.sh     # after key auth verified
```

## 5. Tests

```bash
python -m pytest -v
```
17 tests cover tools, the offline planner, multi-step agent runs, the web API
and (when PostgreSQL is reachable) the full database round-trip.

## 6. Security notes

* No API keys, passwords or tokens are stored in this repository — every
  credential is read from environment variables (`.env` is git-ignored).
* SSH: key-based auth only, root login disabled, fail2ban active.
* Firewall: only 22 (admin IP), 80, 443 open; app port bound to localhost.
* Database: dedicated least-privilege role (`SELECT/INSERT/UPDATE` only).
* Backups: `deploy/backup/backup.sh` (pg_dump + app archive, 7-day retention)
  with `restore.sh` recovery procedure.

## 7. Deliverables checklist

- [x] Working agentic AI application (web UI + API endpoint)
- [x] Cloud infrastructure & network configuration (Terraform + cloud-init)
- [x] Screenshots (see `docs/screenshots/`)
- [x] Technical report → `docs/TECHNICAL_REPORT.pdf`
- [x] Source code in this GitHub repository (link in `SUBMISSION/`)
