# 3-Tier Web App with End-to-End DevOps Pipeline

[![Terraform](https://img.shields.io/badge/Terraform-1.5+-7B42BC?logo=terraform&logoColor=white)](#)
[![AWS](https://img.shields.io/badge/AWS-EC2%20%7C%20VPC%20%7C%20ALB-FF9900?logo=amazonaws&logoColor=white)](#)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](#)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?logo=kubernetes&logoColor=white)](#)
[![Jenkins](https://img.shields.io/badge/Jenkins-D24939?logo=jenkins&logoColor=white)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A production-pattern, multi-tier web application demonstrating the full DevOps
lifecycle: containerized application code, Infrastructure as Code on AWS,
Kubernetes manifests, and a Jenkins CI/CD pipeline that builds, ships, and
deploys the stack end-to-end.

> **Live demo:** `http://REPLACE_ME.example.com` &nbsp;•&nbsp;
> **Author:** Vamsi Krishna Kannam &nbsp;•&nbsp;
> **Stack:** Flask + MySQL + Nginx + Docker + Kubernetes + Terraform + AWS + Jenkins

---

## What This Project Demonstrates

| Capability | Where to look |
|---|---|
| **Modular Infrastructure as Code** with remote state and locking | [`infra/`](infra/) |
| **Multi-AZ AWS networking** (VPC, public/private subnets, NAT, IGW) | [`infra/main/modules/network/`](infra/main/modules/network/) |
| **Defense-in-depth security groups** (ALB → frontend → backend → MySQL) | [`infra/main/modules/security/`](infra/main/modules/security/) |
| **Multi-stage Docker builds** with non-root user and healthchecks | [`app/backend/Dockerfile`](app/backend/Dockerfile) |
| **Kubernetes deployment** with probes, resource limits, ConfigMaps, Secrets, PVC, Ingress | [`k8s/manifests/`](k8s/manifests/) |
| **Jenkins declarative pipeline** with parallel builds, image push, plan/apply approval gate | [`ci/Jenkinsfile`](ci/Jenkinsfile) |
| **Application-level health & metrics endpoints** (`/healthz`, `/metrics`) | [`app/backend/app.py`](app/backend/app.py) |
| **Secure password handling** with bcrypt | [`app/backend/app.py`](app/backend/app.py) |
| **Local dev parity** via Docker Compose | [`docker-compose.yml`](docker-compose.yml) |

---

## High-Level Architecture

```
                                            ┌────────── AWS Region (multi-AZ) ──────────┐
                                            │                                            │
              ┌────────┐    HTTPS / HTTP    │  ┌──────────────────────────────┐          │
   User ───▶  │ Route  │───────────────────▶│  │ Application Load Balancer    │          │
   (browser)  │  53    │                    │  │   (public subnets, AZ-a/b)   │          │
              └────────┘                    │  └──────────────┬───────────────┘          │
                                            │                 │ HTTP 80                   │
                                            │     ┌───────────▼────────────┐              │
                                            │     │ Frontend EC2 (Nginx)    │ public      │
                                            │     │ • static HTML/CSS/JS    │ subnet      │
                                            │     │ • /api/* proxy_pass     │             │
                                            │     └───────────┬────────────┘              │
                                            │                 │ HTTP 5000 (private)        │
                                            │     ┌───────────▼────────────┐              │
                                            │     │ Backend EC2 (Flask API)│ private      │
                                            │     │ • bcrypt auth          │ subnet       │
                                            │     │ • /healthz, /metrics   │              │
                                            │     └───────────┬────────────┘              │
                                            │                 │ MySQL 3306                  │
                                            │     ┌───────────▼────────────┐              │
                                            │     │ MySQL EC2              │              │
                                            │     │ (or RDS in production) │              │
                                            │     └────────────────────────┘              │
                                            │                                            │
                                            └────────────────────────────────────────────┘
```

Detailed diagrams: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

---

## CI/CD Flow

```
[git push]
   │
   ▼
[Jenkins] ──▶ Checkout
   │
   ├──▶ Lint (Hadolint)
   │
   ├──▶ Build images in parallel
   │       backend  -> python:3.11-slim, multi-stage, non-root
   │       frontend -> nginx:1.27-alpine, healthcheck
   │
   ├──▶ Push to Docker Hub
   │       <namespace>/flask-backend:<env>-<sha>-<build>
   │       <namespace>/flask-frontend:<env>-<sha>-<build>
   │
   ├──▶ Terraform init + validate + plan (S3 backend, DynamoDB lock)
   │
   ├──▶ Manual approval gate (when APPLY_INFRA=true)
   │
   └──▶ Terraform apply
```

Pipeline source: [`ci/Jenkinsfile`](ci/Jenkinsfile)

---

## Repository Layout

```
.
├── app/                      # Application source
│   ├── backend/              # Flask API
│   │   ├── app.py            # /healthz, /metrics, bcrypt auth, env-driven config
│   │   ├── Dockerfile        # multi-stage, non-root, healthcheck, gunicorn
│   │   ├── requirements.txt
│   │   └── .dockerignore
│   └── frontend/             # Static frontend served by Nginx
│       ├── *.html, css/, js/
│       ├── nginx/default.conf
│       ├── Dockerfile        # nginx:alpine + healthcheck
│       └── .dockerignore
├── infra/                    # Terraform Infrastructure as Code
│   ├── bootstrap/            # Creates S3 state bucket + DynamoDB lock table
│   └── main/                 # VPC, subnets, NAT, IGW, SGs, EC2, ALB, target groups
│       ├── modules/
│       │   ├── network/
│       │   ├── security/
│       │   ├── compute/
│       │   └── alb/
│       ├── main.tf
│       ├── variables.tf
│       ├── outputs.tf
│       ├── backend.tf        # S3 remote state
│       └── terraform.tfvars.example
├── k8s/                      # Kubernetes manifests + README
│   └── manifests/            # Deployments, Services, ConfigMap, Secret(template), PVC, Ingress
├── ci/
│   └── Jenkinsfile           # Declarative pipeline
├── docs/
│   ├── ARCHITECTURE.md       # Detailed architecture, traffic flow, security
│   ├── INTERVIEW-STORIES.md  # STAR-format design rationale (talking points)
│   ├── LEGACY-README.md      # Original detailed README (preserved)
│   └── images/               # Diagrams (PNG/SVG)
├── docker-compose.yml        # Local dev parity (no AWS, no K8s)
├── .gitignore
├── LICENSE
└── README.md
```

---

## Quick Start

### A) Run locally with Docker Compose (no AWS required)

```bash
docker compose up --build
# Frontend: http://localhost:5500
# Backend:  http://localhost:5000/healthz
```

### B) Deploy to AWS via Terraform + Jenkins

```bash
# 1. Provision the remote state backend (one-time)
cd infra/bootstrap
cp terraform.tfvars.example terraform.tfvars  # edit
terraform init && terraform apply

# 2. Configure the main stack
cd ../main
cp terraform.tfvars.example terraform.tfvars  # edit (admin_cidr, key_name, etc.)
# Update backend.tf with the bucket name from step 1

# 3. Trigger the Jenkins pipeline (or run terraform manually)
terraform init && terraform plan && terraform apply
```

### C) Deploy to Kubernetes

See [`k8s/README.md`](k8s/README.md) for the full kubectl walkthrough.

---

## Roadmap

- [x] Multi-stage Docker builds (slim, non-root, healthcheck)
- [x] Modular Terraform with remote state + locking
- [x] Application `/healthz` + `/metrics` endpoints
- [x] Bcrypt password hashing
- [x] Jenkins declarative pipeline (build, push, plan, apply)
- [ ] **Ansible** playbooks for Jenkins agent + EC2 bootstrap
- [ ] **Helm chart** wrapping the K8s manifests with `values-{env}.yaml`
- [ ] **EKS** migration with ALB Ingress Controller and IRSA
- [ ] **Prometheus + Grafana** stack on the cluster with Alertmanager
- [ ] **AWS Secrets Manager** + External Secrets Operator integration
- [ ] **Pytest** unit + integration tests in the Jenkins pipeline
- [ ] **TLS** via ACM and HTTPS-only listeners

---

## Setup TODO (find / replace these placeholders before deploying)

| Placeholder | Where | What to set it to |
|---|---|---|
| `REPLACE_ME-tf-state` | `infra/main/backend.tf`, `infra/bootstrap/terraform.tfvars.example` | A globally-unique S3 bucket name |
| `REPLACE_ME-dockerhub-username` | `ci/Jenkinsfile` | Your Docker Hub username |
| `REPLACE_ME/flask-backend:latest` | `k8s/manifests/backend-deployment.yml` | Your published image URI |
| `REPLACE_ME/flask-frontend:latest` | `k8s/manifests/frontend-deployment.yml` | Your published image URI |
| `REPLACE_ME.example.com` | `README.md` (top) | Your live demo domain |

---

## License

MIT — see [LICENSE](LICENSE).
