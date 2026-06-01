# Interview Stories — STAR-Format Talking Points

Use these when asked about specific design decisions in technical interviews.
Each story follows the **S**ituation → **T**ask → **A**ction → **R**esult format.

---

## 1. "Why did you split your Terraform into modules?"

**Situation:** Started with a single `main.tf` containing VPC, SGs, EC2s, and ALB. As the
project grew it became hard to read and easy to break.

**Task:** Make the IaC reusable across environments (dev / staging / prod) without
copy-pasting blocks.

**Action:** Refactored into four modules under `infra/main/modules/`:
- `network/` — VPC, subnets, IGW, NAT, route tables.
- `security/` — Layered security groups (ALB → frontend → backend → MySQL).
- `compute/` — EC2 instances per tier.
- `alb/` — Load balancer, target group, listener, attachment.

The root `main.tf` now wires modules together by passing IDs between them
(e.g. `module.security.frontend_sg_id`).

**Result:**
- Adding a staging environment requires only a new `terraform.tfvars`.
- A new module (e.g., RDS) can be added without touching existing modules.
- Reviewers can audit changes per concern (networking vs. security vs. compute).

---

## 2. "How does your remote state setup work?"

**Situation:** Local `terraform.tfstate` files were a recipe for disaster — they get
committed by accident, can be lost, and break for team work.

**Task:** Centralize state with locking to support multiple operators safely.

**Action:**
- Built a separate `infra/bootstrap/` Terraform stack that creates an S3 bucket
  (versioned, encrypted, public access blocked) and a DynamoDB table with
  hash key `LockID`.
- Configured the main stack's `backend "s3"` to use that bucket and lock table.
- Added `*.tfstate` and `terraform.tfvars` to `.gitignore`.

**Result:**
- State is encrypted at rest, versioned (point-in-time recovery), and locked
  during applies.
- Concurrent `terraform apply` runs fail fast instead of corrupting state.
- New team members run `terraform init` and immediately see the same state.

---

## 3. "Walk me through your Docker image strategy"

**Situation:** First Dockerfile used `FROM python:3.10` (~900 MB), no user, no
healthcheck, ran the dev server.

**Task:** Make images small, secure, and production-ready.

**Action:**
- Switched to `python:3.11-slim` and split into a **multi-stage** build:
  builder layer compiles wheels with build-essentials; runtime layer copies
  the prebuilt `/install` directory only.
- Added a non-root user (`appuser`, UID 10001) and `USER appuser`.
- Added a `HEALTHCHECK` curl-ing `/healthz`.
- Replaced `python app.py` with `gunicorn` (2 workers × 4 threads).
- Added a `.dockerignore` (cuts build context from MBs to KBs).
- Tagged images as `<env>-<sha>-<build>` instead of `latest`.

**Result:**
- Image shrunk from ~900 MB to ~150 MB.
- Containers no longer run as root.
- Failing healthcheck triggers ALB target deregistration / K8s probe restart.

---

## 4. "How do your security groups work?"

**Situation:** Default AWS ergonomics push you toward CIDR-based SG rules; many
projects end up with `0.0.0.0/0` SSH or DBs reachable from the world.

**Task:** Implement least-privilege networking with no public DB.

**Action:** Built a four-tier chain where each SG references the SG above it as
the source — not an IP range:

```
ALB SG  (HTTP 80 from world)
    └─▶ frontend SG (HTTP 80 from ALB SG, SSH from admin_cidr only)
            └─▶ backend SG  (5000 from frontend SG, SSH via frontend bastion)
                    └─▶ mysql SG (3306 from backend SG, SSH via frontend bastion)
```

The admin SSH allow-list is parameterized as `var.admin_cidr` and defaults to a
single `/32`.

**Result:**
- The DB is unreachable from the public internet — only the backend tier
  can talk to it.
- Auto Scaling Group expansion / replacement requires no SG rule changes.
- Audit-friendly: every rule references a named SG, not a magic IP block.

---

## 5. "Describe your Jenkins pipeline"

**Situation:** Manual `docker build && docker push && terraform apply` — slow,
error-prone, no audit trail.

**Task:** Automate the full path from `git push` to running infrastructure.

**Action:** Wrote a declarative `Jenkinsfile` with these stages:
- **Checkout** — also computes a unique image tag `<env>-<sha>-<build>`.
- **Lint** — `hadolint` on Dockerfiles.
- **Build Images** — backend and frontend in parallel.
- **Push to Docker Hub** — uses Jenkins `usernamePassword` credential, never
  exposed in logs.
- **Terraform Init + Plan** — runs against S3 backend with DynamoDB lock.
- **Approval** — `input` gate; only fires when `APPLY_INFRA=true`.
- **Terraform Apply** — applies the saved plan from the previous stage.
- **Post-actions** — `docker image prune` to keep agents clean.

The pipeline uses `disableConcurrentBuilds()` to prevent simultaneous applies.

**Result:**
- Every commit produces an immutable, traceable image (`dev-a3f9c2b-42`).
- Infrastructure changes require human approval before any apply.
- Build history shows who triggered what and when.

---

## 6. "How is your Flask app production-ready?"

**Situation:** Default Flask quickstart uses the dev server, plain-text passwords,
and has no health endpoint.

**Task:** Harden for production-style hosting.

**Action:**
- **bcrypt** (rounds=12) for password hashing; never store plaintext.
- **/healthz** endpoint runs `SELECT 1` against MySQL — wired to ALB & K8s
  probes for self-healing.
- **/metrics** Prometheus exposition (request totals, errors, per-endpoint).
- **`wait_for_db()`** loop handles container start-order race with MySQL.
- SQLAlchemy engine config: `pool_pre_ping`, `pool_recycle=280`, bounded
  pool size — survives idle DB drops.
- All credentials read from env vars, never hardcoded.
- `FLASK_DEBUG` is **opt-in** via env var — debug=False by default.
- Served by **gunicorn** in containers; Flask dev server only when running
  the file directly for local debugging.

**Result:**
- Failing pods get restarted automatically by K8s livenessProbe.
- The ALB removes unhealthy instances from rotation.
- Prometheus can scrape the app without instrumenting third-party libs.

---

## 7. "What are the trade-offs in your design?"

Honest, expected pushback from senior interviewers:

| Choice | Trade-off | Mitigation / Roadmap |
|---|---|---|
| MySQL on EC2 instead of RDS | Self-managed (backups, patching, AZ failover) | Roadmap: replace with RDS; module already isolated |
| Single private subnet | Backend & DB are in one AZ | Add second private subnet + AZ-mirrored compute; use RDS Multi-AZ |
| Lightweight `/metrics` | Hand-rolled, not full `prometheus_client` | Swap in `prometheus_client` once more metrics are needed |
| Static SSH key on instances | Key rotation is manual | Replace with **AWS SSM Session Manager** — no SSH at all |
| K8s Secret YAML template | Manual, not GitOps-friendly | Adopt **External Secrets Operator** + Secrets Manager |
| Single Jenkins controller | SPOF for CI | Add agent pool with EKS-based dynamic agents |
| `latest` tag still pushed alongside SHA | Tag-coupled deploys can drift | Drop `latest` once K8s deploys reference SHA tags only |

Knowing your trade-offs is what separates "I built a tutorial" from "I designed a system."

---

## 8. Quick fire — one-liners to memorize

- *"What's in your `.dockerignore`?"* → `__pycache__`, `.git`, `.env*`, `tests/`, `*.md`, `Dockerfile` itself.
- *"Why two-stage builds?"* → Compile artifacts in a fat builder, ship only `site-packages` in a slim runtime → ~6× smaller image.
- *"How do you handle DB migrations?"* → Roadmap: Alembic, run as a Jenkins pipeline stage before deploy.
- *"How do you rotate secrets?"* → Roadmap: External Secrets Operator + Secrets Manager rotations; pods auto-reload via reloader.
- *"Why DynamoDB for locking and not S3 conditional writes?"* → DynamoDB is the only Terraform-supported lock backend; cheaper and faster than custom S3 logic.
- *"What happens if `terraform apply` is interrupted?"* → State is locked, partial changes recorded; next run reconciles via `terraform plan`.
- *"How do you debug a CrashLoopBackOff?"* → `kubectl describe pod` → `kubectl logs --previous` → check probe paths and resource limits.

---

## 9. The most important answer of all

When asked **"Was this from your day job or a personal project?"** — answer
honestly:

> "My day job at Zoho is CI/CD pipelines, test automation infrastructure, and
> Linux/monitoring work — that's where my Jenkins, Prometheus, Bash, and Linux
> experience comes from. The AWS, EKS, Terraform, Helm hands-on is from a
> serious personal project I built end-to-end and run live — it's all on
> GitHub if you want to walk through the code. I built it specifically to
> round out my DevOps skill set, and I'm now looking for a role where I can
> apply both halves at production scale."

Hiring managers value integrity + initiative more than a faked production story.
