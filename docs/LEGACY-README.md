# Flask CRUD App — Kubernetes Setup

A full-stack student management CRUD application deployed on Kubernetes (Minikube).

---

## Prerequisites

| Tool | Version (tested) | Install |
|------|-----------------|---------|
| Docker | 20+ | [docs.docker.com](https://docs.docker.com/get-docker/) |
| Minikube | v1.30+ | [minikube.sigs.k8s.io](https://minikube.sigs.k8s.io/docs/start/) |
| kubectl | v1.28+ | [kubernetes.io](https://kubernetes.io/docs/tasks/tools/) |

---

## Project Structure

```
.
├── backend/
│   ├── app.py               # Flask API
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── *.html               # Static pages (login, signup, dashboard, students)
│   ├── css/style.css
│   ├── js/                  # Page-specific JS (API calls)
│   ├── nginx/default.conf   # Nginx reverse proxy config
│   └── Dockerfile
├── k8/
│   ├── configmap.yml
│   ├── secret.yml
│   ├── mysql-pvc.yml
│   ├── mysql-deployment.yml
│   ├── mysql-service.yml
│   ├── backend-deployment.yml
│   ├── backend-service.yml
│   ├── frontend-deployment.yml
│   ├── frontend-service.yml
│   └── ingress.yml
├── docker-compose.yml       # Local development (without k8s)
└── README.md
```

---

## Tech Stack

| Layer     | Technology          |
|-----------|---------------------|
| Frontend  | HTML, CSS, JS + Nginx |
| Backend   | Python Flask + SQLAlchemy |
| Database  | MySQL 5.7 (StatefulSet) |
| Platform  | Kubernetes (Minikube) |

---

## Architecture

```
Browser
  │
  ▼
[NodePort :30007]
  │
  ▼
[Frontend Pod - Nginx :80]
  │  /api/* → proxy_pass to backend-service:5000
  ▼
[Backend Pod - Flask :5000]
  │  SQLAlchemy ORM
  ▼
[MySQL Pod - StatefulSet :3306]
  │
  ▼
[PersistentVolume - 1Gi]
```

---

## Kubernetes Resources

### ConfigMap (`configmap.yml`)
Stores **non-sensitive** configuration shared across pods:
```yaml
DB_HOST: mysql         # Backend connects to MySQL via service name
DB_NAME: flaskdb       # Database name used by Flask
MYSQL_DATABASE: flaskdb  # Database auto-created by MySQL on first run
```

### Secret (`secret.yml`)
Stores **sensitive** credentials (base64-encoded in cluster):
```yaml
DB_USER: root
DB_PASSWORD: root
MYSQL_ROOT_PASSWORD: root
```

### Backend Deployment (`backend-deployment.yml`)
- Runs `flask-backend:v1` image on port `5000`
- Injects all env vars from ConfigMap and Secret using `envFrom`:
  ```yaml
  envFrom:
  - configMapRef:
      name: app-config
  - secretRef:
      name: db-secret
  ```

### Backend Service (`backend-service.yml`)
- Type: `ClusterIP` (internal only)
- Exposes port `5000` inside the cluster
- Accessible by Nginx as `http://backend-service:5000`

### Frontend Deployment (`frontend-deployment.yml`)
- Runs `flask-frontend:v1` (Nginx serving static HTML/JS/CSS) on port `80`
- Nginx proxies `/api/*` requests to the backend:
  ```nginx
  location /api/ {
      proxy_pass http://backend-service:5000;
  }
  ```

### Frontend Service (`frontend-service.yml`)
- Type: `NodePort`
- Exposes the app externally on port `30007`
- Access via: `http://<minikube-ip>:30007`

### MySQL StatefulSet (`mysql-deployment.yml`)
- Runs `mysql:5.7`
- Uses `MYSQL_DATABASE` from ConfigMap → auto-creates `flaskdb` on first start
- Uses `MYSQL_ROOT_PASSWORD` from Secret
- Mounts a PersistentVolume at `/var/lib/mysql` for data durability

### MySQL PVC (`mysql-pvc.yml`)
- Requests `1Gi` storage with `ReadWriteOnce` access
- Managed automatically by the StatefulSet via `volumeClaimTemplates`

### MySQL Service (`mysql-service.yml`)
- Type: `ClusterIP`
- Exposes port `3306` internally under the name `mysql`
- Backend connects using `DB_HOST=mysql` (Kubernetes DNS resolves the service name)

### Ingress (`ingress.yml`)
- Routes external HTTP traffic for host `myapp.local` to the frontend service
- Requires the Minikube **ingress addon** to be enabled
- Maps all paths (`/`) to `frontend-service:80`
- Alternative to the NodePort — provides clean hostname-based access

---

## Deploy

### 1. Start Minikube

```bash
minikube start
```

### 2. Point Docker to Minikube's daemon

> **Required** — images must be built inside Minikube's Docker so the cluster can find them with `imagePullPolicy: IfNotPresent`.

```bash
eval $(minikube docker-env)
```

### 3. Build images

```bash
docker build -t flask-backend:v1 ./backend/
docker build -t flask-frontend:v1 ./frontend/
```

### 4. Apply manifests in order

```bash
kubectl apply -f k8/secret.yml
kubectl apply -f k8/configmap.yml
kubectl apply -f k8/mysql-pvc.yml
kubectl apply -f k8/mysql-deployment.yml
kubectl apply -f k8/mysql-service.yml
kubectl apply -f k8/backend-deployment.yml
kubectl apply -f k8/backend-service.yml
kubectl apply -f k8/frontend-deployment.yml
kubectl apply -f k8/frontend-service.yml
```

### 5. (Optional) Enable Ingress

```bash
minikube addons enable ingress
kubectl apply -f k8/ingress.yml

# Add hosts entry (run once)
echo "$(minikube ip)  myapp.local" | sudo tee -a /etc/hosts
```

---

## Access the App

**Via NodePort** (simpler, no extra setup):
```bash
minikube service frontend-service --url
# or directly:
echo "http://$(minikube ip):30007"
```

**Via Ingress** (after enabling above):
```
http://myapp.local
```

---

## Rebuild & Redeploy Images

> Run `eval $(minikube docker-env)` first in any new terminal session before building.

```bash
# Backend
eval $(minikube docker-env)
docker build -t flask-backend:v1 ./backend/
kubectl rollout restart deployment/backend-service

# Frontend
eval $(minikube docker-env)
docker build -t flask-frontend:v1 ./frontend/
kubectl rollout restart deployment/frontend-deployment
```

---

## Cleanup / Teardown

```bash
# Remove all deployed k8s resources (Minikube keeps running)
kubectl delete -f k8/

# Stop Minikube (resources preserved, resumes on next start)
minikube stop

# Delete the entire cluster (all data lost)
minikube delete
```

---

## Troubleshooting

### MySQL Lost Connection
If Flask throws `Lost connection to MySQL server during query`:
1. Delete the StatefulSet and PVC (stale data issue):
   ```bash
   kubectl delete statefulset mysql
   kubectl delete pvc mysql-storage-mysql-0
   kubectl apply -f k8/mysql-deployment.yml
   kubectl rollout restart deployment/backend-service
   ```

### 404 on `/api/*`
- Ensure nginx `proxy_pass` has **no trailing slash**:
  ```nginx
  proxy_pass http://backend-service:5000;  ✅
  proxy_pass http://backend-service:5000/; ❌
  ```

### Old JS/HTML in Browser
Hard refresh: `Ctrl + Shift + R`  
Or verify deployed file:
```bash
kubectl exec -it <frontend-pod> -- cat /usr/share/nginx/html/js/students.js
```

---

## AWS Deployment

This project is deployed on AWS using EC2 instances behind an **Application Load Balancer (ALB)**. Docker images are hosted on **Docker Hub** and pulled onto EC2 at runtime.

### VPC Layout

```
VPC: 10.0.0.0/16
│
├── Public Subnet (10.0.1.0/24)
│     ├── Application Load Balancer (ALB)
│     ├── Frontend EC2  (pulls flask-frontend image from Docker Hub)
│     ├── NAT Gateway   (outbound internet for private subnet)
│     └── Internet Gateway
│
└── Private Subnet (10.0.2.0/24)
      ├── Backend EC2   (pulls flask-backend image from Docker Hub)
      └── MySQL EC2     (MySQL server)
```

### Traffic Flow

```
Browser
   ↓  (HTTP port 80)
ALB (Application Load Balancer)
   ↓  forwards to Target Group: frontend-tg (port 80)
Frontend EC2 — Nginx container (pulled from Docker Hub)
   ↓  /api/* proxy_pass (internal, port 5000)
Backend EC2 — Flask API container (pulled from Docker Hub)
   ↓  SQLAlchemy (internal, port 3306)
MySQL EC2 — MySQL server
```

### ALB & Target Groups

| Target Group | Protocol | Port | Targets |
|---|---|---|---|
| `frontend-tg` | HTTP | 80 | Frontend EC2 |

- ALB **listener** on port 80 forwards all traffic to `frontend-tg`
- Health check path: `/` on port 80
- Frontend EC2 registered as a target and verified healthy

### Docker Hub Image Workflow

Images are built locally, pushed to Docker Hub, and pulled on EC2 — no registry needed on the instances.

```bash
# Build and push (from local machine)
docker build -t <your-dockerhub-username>/flask-backend:v1 ./backend/
docker build -t <your-dockerhub-username>/flask-frontend:v1 ./frontend/

docker push <your-dockerhub-username>/flask-backend:v1
docker push <your-dockerhub-username>/flask-frontend:v1
```

```bash
# On each EC2 instance (pull and run)

# Frontend EC2
docker pull <your-dockerhub-username>/flask-frontend:v1
docker run -d -p 80:80 <your-dockerhub-username>/flask-frontend:v1

# Backend EC2
docker pull <your-dockerhub-username>/flask-backend:v1
docker run -d -p 5000:5000 \
  -e DB_HOST=<mysql-ec2-private-ip> \
  -e DB_NAME=flaskdb \
  -e DB_USER=root \
  -e DB_PASSWORD=root \
  <your-dockerhub-username>/flask-backend:v1
```

### Security Groups

| Resource | Inbound Rule | Source |
|---|---|---|
| ALB SG | HTTP 80 | `0.0.0.0/0` |
| Frontend EC2 SG | HTTP 80 | ALB SG |
| Backend EC2 SG | TCP 5000 | Frontend EC2 SG |
| MySQL EC2 SG | TCP 3306 | Backend EC2 SG |

> Frontend EC2 does **not** need a public IP — all traffic enters through the ALB.
