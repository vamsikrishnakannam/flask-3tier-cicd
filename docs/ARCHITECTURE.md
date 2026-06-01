# Architecture

Detailed view of the system's networking, security, deployment, and CI/CD flow.

---

## 1. AWS Network Topology

```
                      ┌────────────────────── VPC 10.0.0.0/16 ──────────────────────┐
                      │                                                              │
                      │   Internet Gateway                                           │
                      │        ▲                                                     │
                      │        │                                                     │
           ┌──────────┴────────┴────────────┐  ┌─────────────────────────────────┐   │
           │  Public Subnet AZ-a 10.0.1.0/24│  │ Public Subnet AZ-b 10.0.3.0/24  │   │
           │   • ALB (frontend-tg)          │  │   • ALB (frontend-tg)           │   │
           │   • Frontend EC2 (Nginx)       │  │                                 │   │
           │   • NAT Gateway                │  │                                 │   │
           └────────────────┬───────────────┘  └─────────────────────────────────┘   │
                            │                                                        │
                            │  NAT (egress)                                          │
                            ▼                                                        │
           ┌─────────────────────────────────┐                                       │
           │ Private Subnet AZ-a 10.0.2.0/24 │                                       │
           │   • Backend EC2 (Flask)         │                                       │
           │   • MySQL EC2                   │                                       │
           └─────────────────────────────────┘                                       │
                                                                                     │
                      └──────────────────────────────────────────────────────────────┘
```

### Why this layout

- **Multi-AZ public subnets** — required by Application Load Balancer (it needs ≥ 2 subnets in different AZs).
- **Single private subnet** for backend + DB to keep costs low (one NAT). Production would mirror it across AZs.
- **NAT Gateway** allows the private subnet to pull Docker images, OS updates, etc., without being publicly reachable.
- **No public IPs on backend / DB** — only the frontend has one (acts as a bastion for SSH).

---

## 2. Security Group Chain (least privilege)

```
              ┌─────────┐
   Internet ─▶│ ALB SG  │── allow 80 from 0.0.0.0/0
              └────┬────┘
                   │ allow 80 from ALB SG only
                   ▼
              ┌──────────────┐
              │ frontend SG  │── allow 22 from admin_cidr only (your IP /32)
              └──────┬───────┘
                     │ allow 5000 from frontend SG only
                     │ allow 22   from frontend SG only (bastion SSH)
                     ▼
              ┌──────────────┐
              │ backend SG   │
              └──────┬───────┘
                     │ allow 3306 from backend SG only
                     │ allow 22   from frontend SG only (bastion SSH)
                     ▼
              ┌──────────────┐
              │ mysql SG     │
              └──────────────┘
```

Source: [`infra/main/modules/security/main.tf`](../infra/main/modules/security/main.tf)

### Why this matters

- The MySQL DB is **not directly reachable from the internet** — only the backend security group can reach it on port 3306.
- SSH access is **gated by your home/office IP** (`admin_cidr`) on the frontend, then funneled inward through the bastion pattern. Avoids the common `0.0.0.0/0` SSH anti-pattern.
- Each tier's SG references the **previous tier's SG** rather than IP ranges. As servers scale up/down, no SG rules need to change.

---

## 3. Application Architecture

```
                    ┌──────────────────────────────────────┐
                    │ Browser                              │
                    └──────────────┬───────────────────────┘
                                   │ HTTPS / HTTP 80
                                   ▼
                    ┌──────────────────────────────────────┐
                    │ Application Load Balancer            │
                    │   listener :80  -> frontend-tg :80   │
                    │   health: GET / on port 80           │
                    └──────────────┬───────────────────────┘
                                   │ HTTP 80
                                   ▼
                    ┌──────────────────────────────────────┐
                    │ Frontend (Nginx)                     │
                    │   serves /usr/share/nginx/html/*     │
                    │   /api/* -> backend-service:5000     │
                    └──────────────┬───────────────────────┘
                                   │ HTTP 5000
                                   ▼
                    ┌──────────────────────────────────────┐
                    │ Backend (Flask + Gunicorn)           │
                    │   /api/register, /api/login          │
                    │   /api/students                      │
                    │   /healthz   (DB ping)               │
                    │   /metrics   (Prometheus exposition) │
                    │   bcrypt password hashing            │
                    └──────────────┬───────────────────────┘
                                   │ MySQL 3306
                                   ▼
                    ┌──────────────────────────────────────┐
                    │ MySQL                                │
                    │   single replica, 1Gi PVC (K8s)      │
                    │   or RDS in production               │
                    └──────────────────────────────────────┘
```

### Backend hardening highlights

- **bcrypt** with 12 rounds for password hashing (`User.set_password`).
- **Connection pooling** with `pool_pre_ping` to survive idle drops.
- **`wait_for_db()`** with bounded retries to handle out-of-order container start-up.
- **`/healthz`** runs `SELECT 1` against the DB — used by ALB and K8s probes.
- **`/metrics`** Prometheus exposition (lightweight, no extra deps).
- **`FLASK_DEBUG`** is gated by env var — never on by default.
- **Gunicorn** workers (2 × 4 threads) for production.

---

## 4. Deployment Modes

The same artifacts deploy to three different runtime environments:

| Mode | Where it runs | Config | When to use |
|---|---|---|---|
| **Local** | Docker Compose | `docker-compose.yml` | Development, debugging, demos |
| **AWS EC2** | Terraform-provisioned VMs behind an ALB | `infra/main/` | Single-region production / staging |
| **Kubernetes** | Any cluster (Minikube, EKS) | `k8s/manifests/` | Scalable production with rolling updates |

The Jenkins pipeline currently targets EC2 via Terraform; EKS/Helm is on the roadmap.

---

## 5. CI/CD Flow

See [README — CI/CD Flow](../README.md#cicd-flow) and [`ci/Jenkinsfile`](../ci/Jenkinsfile).

### Build artifact promotion

```
git commit  -> jenkins build #N
              -> docker build  -> dockerhub.io/<user>/flask-backend:<env>-<sha>-<N>
              -> docker push
              -> terraform plan -> approval -> terraform apply
              -> (future) kubectl set image / helm upgrade
```

Image tags follow `<env>-<sha>-<build>` (e.g. `dev-a3f9c2b-42`) for traceability — never `latest` only.

---

## 6. Roadmap (in build order)

1. Ansible role provisioning the Jenkins controller + agents from a clean AMI.
2. Helm chart wrapping the K8s manifests; `values-{env}.yaml` per environment.
3. EKS migration: replace EC2 backend tier with EKS, ALB Ingress Controller, IRSA.
4. Prometheus + Grafana via `kube-prometheus-stack` Helm chart, custom dashboards committed to repo.
5. External Secrets Operator pulling from AWS Secrets Manager.
6. Test stage (`pytest`) added to the Jenkins pipeline.
