#!/usr/bin/env python3
"""
scripts/gen_config_evidence.py – concatenates the real configuration files
into evidence texts for the report screenshots (network & security).
"""

import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EV = os.path.join(ROOT, "docs", "evidence")

NETWORK_SOURCES = [
    ("infra/main.tf — VPC, subnets, internet gateway, routes (Task 2)", "infra/main.tf",
     ("resource \"aws_vpc\"", "resource \"aws_instance\"")),  # stop before instance
    ("infra/main.tf — security group rules (Task 2)", "infra/main.tf",
     ("# ===========================================================================\n# Task 2 – Security groups", None)),
    ("infra/variables.tf — IP plan variables", "infra/variables.tf", None),
    ("infra/outputs.tf — documented infrastructure specifications (Task 1)", "infra/outputs.tf", None),
    ("deploy/firewall/ufw_rules.sh — host firewall (Task 2/6)", "deploy/firewall/ufw_rules.sh", None),
]

SECURITY_SOURCES = [
    ("deploy/security/ssh_hardening.sh — SSH key-based authentication (Task 6)", "deploy/security/ssh_hardening.sh", None),
    ("deploy/security/env_secrets.sh — credentials via environment variables (Task 6)", "deploy/security/env_secrets.sh", None),
    (".env.example — no secrets in source code", ".env.example", None),
    ("deploy/cloud-init.yaml — first-boot hardening (ssh/fail2ban/ufw)", "deploy/cloud-init.yaml",
     ("  - path: /etc/ssh", "  - path: /opt/agentic-ai")),
    (".gitignore — secrets excluded from the repository", ".gitignore", None),
]


def slice_file(path: str, start: str | None, stop: str | None) -> str:
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if start:
        i = text.find(start)
        if i >= 0:
            text = text[i:]
    if stop:
        j = text.find(stop)
        if j >= 0:
            text = text[:j]
    return text.rstrip() + "\n"


def build(name: str, title: str, sources: list) -> None:
    parts = [f"===== {title} =====", ""]
    for header, rel, rng in sources:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            continue
        if rng:
            content = slice_file(path, rng[0], rng[1])
        else:
            with open(path, encoding="utf-8") as fh:
                content = fh.read().rstrip() + "\n"
        parts += [f"----- {header} -----", content.rstrip(), ""]
    out = os.path.join(EV, name)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))
    print(f"[ok] {name}")


if __name__ == "__main__":
    os.makedirs(EV, exist_ok=True)
    build("network_evidence.txt", "NETWORK & INFRASTRUCTURE CONFIGURATION (Task 1 + Task 2)",
          NETWORK_SOURCES)
    build("security_evidence.txt", "SECURITY CONFIGURATION (Task 6)", SECURITY_SOURCES)
