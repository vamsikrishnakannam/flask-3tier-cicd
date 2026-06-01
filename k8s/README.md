# Kubernetes Manifests

Raw manifests for deploying the 3-tier Flask app on any Kubernetes cluster
(Minikube, kind, EKS, GKE, AKS, k3s).

> Helm chart wrapping these manifests is on the roadmap.

## Prerequisites

| Tool      | Version (tested) |
|-----------|------------------|
| Docker    | 20+              |
| kubectl   | 1.28+            |
| Minikube  | 1.30+ (for local)|

## Files

| File | Purpose |
|------|---------|
| `configmap.yml` | Non-sensitive config (DB host, DB name) |
| `secret.yml.example` | **Template only.** Copy to `secret.yml` and fill in real values. |
| `mysql-pvc.yml` | PVC for MySQL data persistence |
| `mysql-deployment.yml` | MySQL StatefulSet (single replica) |
| `mysql-service.yml` | ClusterIP service for MySQL |
| `backend-deployment.yml` | Flask API Deployment (2 replicas, with liveness/readiness probes) |
| `backend-service.yml` | ClusterIP service for the backend |
| `frontend-deployment.yml` | Nginx static frontend Deployment (2 replicas) |
| `frontend-service.yml` | NodePort 30007 — quick access |
| `ingress.yml` | Optional — host-based routing for `myapp.local` |

## Quick Deploy (Minikube)

```bash
# 1. Start cluster
minikube start
eval $(minikube docker-env)

# 2. Build images inside Minikube's Docker daemon
docker build -t flask-backend:v1 ../app/backend
docker build -t flask-frontend:v1 ../app/frontend

# 3. Update image references in *-deployment.yml
sed -i 's|REPLACE_ME/flask-backend:latest|flask-backend:v1|'  backend-deployment.yml
sed -i 's|REPLACE_ME/flask-frontend:latest|flask-frontend:v1|' frontend-deployment.yml

# 4. Create local secret from template (do NOT commit secret.yml)
cp secret.yml.example secret.yml
# edit secret.yml — set real DB_USER / DB_PASSWORD / MYSQL_ROOT_PASSWORD

# 5. Apply in order
kubectl apply -f configmap.yml
kubectl apply -f secret.yml
kubectl apply -f mysql-pvc.yml
kubectl apply -f mysql-deployment.yml
kubectl apply -f mysql-service.yml
kubectl apply -f backend-deployment.yml
kubectl apply -f backend-service.yml
kubectl apply -f frontend-deployment.yml
kubectl apply -f frontend-service.yml

# 6. (Optional) Ingress
minikube addons enable ingress
kubectl apply -f ingress.yml
echo "$(minikube ip)  myapp.local" | sudo tee -a /etc/hosts
```

## Production Notes

- Never commit `secret.yml` — it's gitignored. Use **External Secrets Operator + AWS Secrets Manager**.
- For EKS, replace local image tags (`flask-backend:v1`) with ECR/Docker Hub URIs in the Jenkins pipeline.
- The MySQL StatefulSet is a single replica — for production, use **Amazon RDS** instead.
- Backend/frontend Deployments include `readinessProbe` and `livenessProbe` for self-healing.

## Cleanup

```bash
kubectl delete -f .
kubectl delete pvc -l app=mysql
```
