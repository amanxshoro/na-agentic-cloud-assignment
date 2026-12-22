# ☁️ Cloud Launch Guide — go live in ~30 minutes

Everything in this repository is validated and ready. This guide takes you from
a brand-new AWS account to a live, publicly accessible agentic AI system, and
lists exactly which screenshots to capture for the report.

---

## Step 0 — Create your AWS free account (10 min, one time)

1. Go to **https://aws.amazon.com/free/** → **Create an AWS Free Account**.
2. Use your own email + phone number (verification SMS/call — this must be you;
   AWS requires it and I cannot do this part for you).
3. Payment card is required for identity but **you stay in the Free Tier** —
   all resources below are free-tier eligible. Set a **billing alarm**
   (Billing → Budgets → $5 alert) for peace of mind.
4. Sign in to the **AWS Console**.

> ⏱ Deadline note: the assignment deadline (18 Dec 2026) has passed — submit
> as soon as possible; this guide is designed for a fast, free launch.

---

## Step 1 — Launch the infrastructure (Task 1 + Task 2)

On your PC (Terraform is already installed):

```powershell
cd "C:\Users\mR_aMaaanY\OneDrive\Documents\Default Project\sna-agentic-cloud-assignment\infra"

# SSH key pair for admin access (skip if you already have ~/.ssh/id_ed25519.pub)
ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\id_ed25519" -N '""'

# Your current public IP (so SSH is only open to you)
$myip = (Invoke-RestMethod https://checkip.amazonaws.com)

terraform init
terraform plan
terraform apply -var="admin_cidr=$myip/32" -var="public_key_path=$env:USERPROFILE\.ssh\id_ed25519.pub"
```

**📸 Screenshot 1 (report §9.5):** the `terraform apply` output showing
`public_ip = "..."` and `infrastructure_specifications = { ... }`.
**📸 Screenshot 2 (report §9.5):** AWS Console → **EC2 → Instances** showing
the running `agentic-ai-server` (t2.micro, 20 GiB).
**📸 Screenshot 3 (report §9.5):** AWS Console → **VPC → Subnets** showing
`agentic-public-1a (10.0.1.0/24)` and `agentic-private-1a (10.0.2.0/24)`.
**📸 Screenshot 4 (report §9.5):** AWS Console → **EC2 → Security Groups →
agentic-ai-sg → Inbound rules** (22 from your IP, 80/443 from anywhere).

---

## Step 2 — Deploy the application (Task 3 + 4 + 5 + 6)

```powershell
$ip = '<public_ip from terraform output>'
$key = "$env:USERPROFILE\.ssh\id_ed25519"

# copy the repository to the server
scp -i $key -r "..\sna-agentic-cloud-assignment" ubuntu@${ip}:~/repo

# SSH in
ssh -i $key ubuntu@$ip
```

On the server:

```bash
# Linux server administration: packages, users, permissions, nginx, firewall
sudo ~/repo/scripts/setup_server.sh

# Database: create agentic_ai_db + least-privilege role (Task 5)
export PG_APP_PASSWORD=$(openssl rand -hex 16)
sudo -u postgres bash ~/repo/database/init_db.sh
#   (when it asks for the app password: paste the same $PG_APP_PASSWORD)

# Secrets file (Task 6): generates SECRET_KEY + writes .env, chmod 600
sudo ~/repo/deploy/security/env_secrets.sh "<your-LLM-key-or-empty>"
# then edit /opt/agentic-ai/.env and set PG_PASSWORD = $PG_APP_PASSWORD

# Deploy the app (clone -> venv -> nginx -> systemd) (Task 4)
sudo ~/repo/deploy/deploy.sh https://github.com/<you>/<repo>.git

# Harden SSH (only AFTER you verified `ssh` works in a second window) (Task 6)
sudo ~/repo/deploy/security/ssh_hardening.sh
```

**📸 Screenshot 5 (report §9.6):** on the server run
`bash ~/repo/scripts/monitoring_demo.sh` → open
`docs/evidence/monitoring_output.txt` (Linux version).
**📸 Screenshot 6 (report §9.7):** `sudo ufw status verbose` +
`ls -l /opt/agentic-ai/.env` (shows `-rw------- agenticapp`).

---

## Step 3 — Verify from the browser (deliverable 1 & 5)

Open `http://<public_ip>/` → run the example prompt
*"Calculate 15*37+4 and save the result as math_result"* → verify the
PostgreSQL history panel updates.

**📸 Screenshot 7 (report §9.1/9.2):** the web interface with a completed run.
**📸 Screenshot 8 (report §9.3):** `http://<public_ip>/api/health` JSON.
**📸 Screenshot 9 (report §9.4):**
`sudo -u postgres psql -d agentic_ai_db -c "SELECT id,instruction,status FROM agent_requests ORDER BY id DESC LIMIT 5;"`

---

## Step 4 — Publish to GitHub (submission requirement)

```powershell
cd "C:\Users\mR_aMaaanY\OneDrive\Documents\Default Project\sna-agentic-cloud-assignment"

# create the repo on github.com first (empty, no README), then:
git config user.name "Aman"
git config user.email "your-email@users.noreply.github.com"   # or your real email
git commit -m "SNA assignment: cloud infrastructure for an agentic AI system"
git branch -M main
git remote add origin https://github.com/<you>/sna-agentic-cloud-assignment.git
git push -u origin main
```

Then **put the repository URL into** `SUBMISSION/GITHUB_REPOSITORY_LINK.txt`
(replace the placeholder line) — that file is what you share with the sir.

> No secrets are committed: `.env` is git-ignored, `.env.example` has empty
> values, and all passwords live only on the server.

---

## Step 5 — Final submission package

| Deliverable | Where |
|---|---|
| Working cloud-hosted app | `http://<public_ip>/` |
| Infrastructure & network config | `infra/` + report §2–3 |
| Screenshots | `docs/screenshots/` (replace with cloud captures above) |
| Technical report (PDF) | `docs/TECHNICAL_REPORT.pdf` |
| Source code | GitHub repo → link file in `SUBMISSION/` |

**Backup/restore on the server (Task 6 demo):**
```bash
sudo ~/repo/deploy/backup/backup.sh                 # pg_dump + app archive
sudo ~/repo/deploy/backup/restore.sh /var/backups/agentic-ai/db_<stamp>.dump
```

**Daily backup (optional cron):**
```bash
sudo crontab -e
# 0 3 * * * /root/repo/deploy/backup/backup.sh >> /var/log/agentic-backup.log 2>&1
```
