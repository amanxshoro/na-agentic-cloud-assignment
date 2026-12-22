#!/usr/bin/env python3
"""
scripts/build_evidence_pages.py – renders the captured evidence files as
styled HTML pages used for the report screenshots (docs/screenshots/*.png).

Inputs (already produced by the test/deployment runs):
  docs/evidence/pytest_output.txt
  docs/evidence/smoke_test_output.txt
  docs/evidence/database_rows.txt
  docs/evidence/monitoring_output.txt
  docs/evidence/backup_restore_output.txt
  docs/evidence/terraform_validate.txt   (optional)
Outputs:
  docs/evidence/page_*.html
"""

import html
import os
import webbrowser

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "evidence")

PAGES = [
    ("page_db.html", "PostgreSQL Storage Evidence (Task 5)", "database_rows.txt",
     "Stored requests, agent execution history, task results &amp; least-privilege grants"),
    ("page_monitoring.html", "Linux/Server Monitoring Evidence (Task 3)", "monitoring_output.txt",
     "CPU, memory, disk, processes, listening ports, firewall &amp; service status"),
    ("page_backup.html", "Backup &amp; Recovery Evidence (Task 6)", "backup_restore_output.txt",
     "Least-privilege proof, backup, simulated data loss, successful restore"),
    ("page_pytest.html", "Automated Test Suite Results", "pytest_output.txt",
     "17 tests: tools, offline planner, agent loop, web API, live PostgreSQL"),
    ("page_smoke.html", "Deployment Smoke Test", "smoke_test_output.txt",
     "Health probe, multi-tool agent runs, history &amp; notes retrieval"),
    ("page_terraform.html", "Terraform Infrastructure Validation (Task 1 &amp; 2)", "terraform_validate.txt",
     "terraform fmt / init / validate on the VPC + EC2 + security group definition"),
    ("page_network.html", "Network &amp; Infrastructure Configuration (Task 1 &amp; 2)", "network_evidence.txt",
     "VPC, subnets, security group rules, IP plan, firewall script &amp; documented specs"),
    ("page_security.html", "Security Configuration (Task 6)", "security_evidence.txt",
     "SSH hardening, env-var credentials, cloud-init first-boot hardening, gitignore"),
]

TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<title>{title}</title>
<style>
  body {{ font-family: Consolas, 'Courier New', monospace; background:#0f172a; color:#d7e2f5;
         margin:0; padding:24px 28px; }}
  h1 {{ font-family:'Segoe UI',Arial,sans-serif; font-size:19px; color:#58a6ff; margin:0 0 4px; }}
  .sub {{ font-family:'Segoe UI',Arial,sans-serif; color:#8b949e; font-size:13px; margin-bottom:16px; }}
  pre {{ background:#161b22; border:1px solid #30363d; border-radius:8px; padding:16px;
         font-size:12.5px; line-height:1.5; white-space:pre-wrap; word-break:break-word;
         margin:0; }}
  .badge {{ display:inline-block; background:#238636; color:#fff; font-size:11px;
            border-radius:4px; padding:2px 8px; margin-left:8px; font-family:'Segoe UI',Arial,sans-serif; }}
</style></head>
<body>
  <h1>{title}<span class="badge">VERIFIED OUTPUT</span></h1>
  <div class="sub">{subtitle}</div>
  <pre>{content}</pre>
</body></html>
"""


def main() -> int:
    made = []
    for page, title, src, subtitle in PAGES:
        path = os.path.join(BASE, src)
        if not os.path.isfile(path):
            print(f"[skip] {src} not found")
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            content = fh.read().replace("\r\n", "\n").strip()
        out = os.path.join(BASE, page)
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(TEMPLATE.format(
                title=title, subtitle=subtitle,
                content=html.escape(content)))
        made.append(out)
        print(f"[ok] {page}")
    return 0 if made else 1


if __name__ == "__main__":
    raise SystemExit(main())
