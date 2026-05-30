# COMPLETE BUILD & DEPLOYMENT GUIDE
# Vedic Astrology Microservices Application

This guide provides all commands and steps to build container images and deploy to Kubernetes.

## PROJECT STRUCTURE

```
astrology-app/
├── user-service/
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── tests/
├── astrology-service/
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── App.js
│   │   ├── App.css
│   │   ├── index.js
│   │   └── index.css
│   ├── public/
│   │   ├── index.html
│   │   └── favicon.ico
│   ├── package.json
│   ├── Dockerfile
│   └── .dockerignore
├── k8s/
│   ├── deployment-user-service.yaml
│   ├── deployment-astrology-service.yaml
│   ├── deployment-frontend.yaml
│   ├── ingress.yaml
│   ├── configmap-astrology.yaml
│   └── pdb.yaml
├── docker-compose.yml
├── init.sql
└── README.md
```

## STEP 1: PREREQUISITES

### Install Required Tools

```bash
# Docker & Docker Compose
# Visit: https://docs.docker.com/get-docker/

# Kubernetes (one of):
# - Docker Desktop: Enable Kubernetes in preferences
# - Minikube: https://minikube.sigs.k8s.io/docs/start/
# - Rancher Desktop: https://rancherdesktop.io/

# kubectl CLI
# https://kubernetes.io/docs/tasks/tools/

# Verify installations
docker --version
docker-compose --version
kubectl version --client
```

## STEP 2: PROJECT SETUP

### Clone/Create Project Structure

```bash
# Create project directory
mkdir astrology-app
cd astrology-app

# Create subdirectories
mkdir user-service astrology-service frontend k8s

# Copy all provided files into respective directories
# Place Dockerfiles in each service directory
# Place k8s manifests in k8s/ directory
# Place docker-compose.yml in root
```

## STEP 3: BUILD DOCKER IMAGES .

### Option A: Individual Builds

```bash
# User Service
cd user-service
docker build -t astrology-user-service:latest .
cd ..

# Astrology Service
cd astrology-service
docker build -t astrology-astrology-service:latest .
cd ..

# Frontend
cd frontend
docker build -t astrology-frontend:latest .
cd ..

# Verify images
docker images | grep astrology
```

### Option B: Docker Compose Build (All at once)

```bash
# From project root
docker-compose build

# Verify
docker images | grep astrology
```

### Build Output Expected

```
astrology-user-service       latest    xxxxx    50MB
astrology-astrology-service  latest    xxxxx    45MB
astrology-frontend           latest    xxxxx    120MB
```

## STEP 4: LOCAL TESTING WITH DOCKER COMPOSE

### Start Services

```bash
# From project root
docker-compose up -d

# Check status
docker-compose ps

# Expected output:
# NAME                  STATUS            PORTS
# astrology-postgres    Up (healthy)      5432->5432/tcp
# astrology-user-service      Up           5000->5000/tcp
# astrology-astrology-service Up           5001->5001/tcp
# astrology-frontend          Up           3000->3000/tcp
```

### Verify Services Health

```bash
# Check each service
curl http://localhost:5000/health
curl http://localhost:5001/health
curl http://localhost:3000

# View specific logs
docker-compose logs user-service
docker-compose logs astrology-service
docker-compose logs frontend

# Real-time logs
docker-compose logs -f frontend
```

### Test API Endpoints

```bash
# Test User Service
curl -X POST http://localhost:5000/api/users \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "dob": "1990-05-15",
    "place_of_birth": "Mumbai, India",
    "latitude": 19.0760,
    "longitude": 72.8777
  }'

# Test Astrology Service
curl -X POST http://localhost:5001/api/astrology/calculate \
  -H "Content-Type: application/json" \
  -d '{
    "dob": "1990-05-15 12:00:00",
    "place_of_birth": "Mumbai, India",
    "latitude": 19.0760,
    "longitude": 72.8777
  }'

# Get Zodiacs
curl http://localhost:5001/api/astrology/zodiacs

# Access Frontend
open http://localhost:3000
```

### Stop Services

```bash
# Stop all
docker-compose down

# Stop with volume cleanup
docker-compose down -v

# Remove images too
docker-compose down -v --rmi all
```

## STEP 5: KUBERNETES DEPLOYMENT

### 5.1 Setup Kubernetes Cluster

```bash
# If using Docker Desktop
# Preferences > Kubernetes > Enable Kubernetes

# If using Minikube
minikube start
eval $(minikube docker-env)  # Use Minikube Docker daemon

# If using other cluster
# Configure kubectl context
kubectl config get-contexts
kubectl config use-context <your-context>
```

### 5.2 Build Images for Kubernetes

```bash
# If using Docker Desktop or standard Docker:
# Images should already be in local Docker registry

# If using Minikube:
eval $(minikube docker-env)
docker-compose build

# If using remote registry (ECR, GCR, DockerHub):
docker tag astrology-user-service:latest YOUR_REGISTRY/astrology-user-service:latest
docker tag astrology-astrology-service:latest YOUR_REGISTRY/astrology-astrology-service:latest
docker tag astrology-frontend:latest YOUR_REGISTRY/astrology-frontend:latest

docker push YOUR_REGISTRY/astrology-user-service:latest
docker push YOUR_REGISTRY/astrology-astrology-service:latest
docker push YOUR_REGISTRY/astrology-frontend:latest

# Update k8s manifests with registry URL
# In deployment files, change:
# image: astrology-user-service:latest
# To:
# image: YOUR_REGISTRY/astrology-user-service:latest
```

### 5.3 Create Kubernetes Namespace

```bash
# Create namespace
kubectl create namespace astrology

# Set default namespace
kubectl config set-context --current --namespace=astrology

# Verify
kubectl get namespace
```

### 5.4 Create Secrets

```bash
# Database credentials secret
kubectl create secret generic db-credentials \
  --from-literal=db_user=postgres \
  --from-literal=db_password=your_secure_password \
  -n astrology

# Verify secret
kubectl describe secret db-credentials -n astrology
```

### 5.5 Deploy Services (Order Matters!)

```bash
# 1. Deploy User Service
kubectl apply -f k8s/deployment-user-service.yaml -n astrology

# 2. Deploy Astrology Service
kubectl apply -f k8s/deployment-astrology-service.yaml -n astrology

# 3. Deploy Frontend
kubectl apply -f k8s/deployment-frontend.yaml -n astrology

# Or deploy all at once (if no dependencies)
kubectl apply -f k8s/ -n astrology
```

### 5.6 Verify Deployments

```bash
# Check pods
kubectl get pods -n astrology

# Check pod details
kubectl describe pod <pod-name> -n astrology

# View logs
kubectl logs -f deployment/frontend -n astrology
kubectl logs -f deployment/user-service -n astrology
kubectl logs -f deployment/astrology-service -n astrology

# Check services
kubectl get svc -n astrology

# Check endpoints
kubectl get endpoints -n astrology

# Wait for rollout
kubectl rollout status deployment/user-service -n astrology
kubectl rollout status deployment/astrology-service -n astrology
kubectl rollout status deployment/frontend -n astrology
```

### 5.7 Access Services

#### Option A: Port Forward (Development)

```bash
# Terminal 1 - Frontend
kubectl port-forward -n astrology svc/frontend 3000:3000

# Terminal 2 - User Service
kubectl port-forward -n astrology svc/user-service 5000:5000

# Terminal 3 - Astrology Service
kubectl port-forward -n astrology svc/astrology-service 5001:5001

# Access
open http://localhost:3000
```

#### Option B: LoadBalancer (Cloud Providers)

```bash
# For cloud providers that support LoadBalancer
kubectl patch svc frontend -n astrology -p '{"spec":{"type":"LoadBalancer"}}'

# Get external IP (may take a minute)
kubectl get svc -n astrology

# Access via external IP
open http://<EXTERNAL-IP>:3000
```

#### Option C: Ingress (Production)

```bash
# Install Ingress controller (if not present)
# For Minikube:
minikube addons enable ingress

# For Docker Desktop:
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml

# Apply Ingress
kubectl apply -f k8s/ingress.yaml -n astrology

# Get ingress IP
kubectl get ingress -n astrology

# Update /etc/hosts (Mac/Linux) or C:\Windows\System32\drivers\etc\hosts (Windows)
# Add: <INGRESS-IP> astrology.example.com

# Access
open https://astrology.example.com
```

## STEP 6: SCALING & MONITORING

### Scale Deployments

```bash
# Manually scale
kubectl scale deployment user-service --replicas=3 -n astrology
kubectl scale deployment astrology-service --replicas=5 -n astrology

# Watch scaling
kubectl get pods -n astrology --watch

# Check HPA status
kubectl get hpa -n astrology
```

### Monitor Resources

```bash
# Pod resource usage (requires metrics-server)
kubectl top pods -n astrology
kubectl top nodes

# Describe resources
kubectl describe node
kubectl describe pod <pod-name> -n astrology
```

### View Events

```bash
# Recent events in namespace
kubectl get events -n astrology

# Watch events live
kubectl get events -n astrology --watch
```

## STEP 7: TESTING API ENDPOINTS

### Via kubectl exec

```bash
# Access pod shell
kubectl exec -it pod/<pod-name> -n astrology -- /bin/bash

# Test from inside cluster
curl http://user-service:5000/health
curl http://astrology-service:5001/health

# Test User Service
curl -X POST http://user-service:5000/api/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Test User","dob":"1995-06-20","place_of_birth":"Delhi, India"}'
```

### Via Port Forward

```bash
# Keep port forward running in one terminal
kubectl port-forward svc/user-service 5000:5000 -n astrology

# Test in another terminal
curl http://localhost:5000/api/users -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Krishna Kulkarni",
    "dob": "1985-03-15",
    "place_of_birth": "Pune, India"
  }'
```

## STEP 8: TROUBLESHOOTING

### Common Issues & Solutions

#### 1. Pod Stuck in Pending

```bash
# Check pod events
kubectl describe pod <pod-name> -n astrology

# Common causes:
# - Insufficient resources: kubectl top nodes
# - Image not found: kubectl describe pod -n astrology

# Solutions:
kubectl scale deployment <name> --replicas=1 -n astrology
# Or increase node resources
```

#### 2. CrashLoopBackOff Status

```bash
# View logs
kubectl logs <pod-name> -n astrology

# Common causes:
# - Database connection failed
# - Missing environment variables
# - Application error

# Check database secret
kubectl get secret db-credentials -n astrology
kubectl describe secret db-credentials -n astrology
```

#### 3. Services Can't Communicate

```bash
# Test DNS from pod
kubectl exec -it pod/<pod-name> -n astrology -- nslookup user-service

# Check service endpoints
kubectl get endpoints -n astrology

# Test connectivity from pod
kubectl exec -it pod/<pod-name> -n astrology -- curl http://user-service:5000/health
```

#### 4. Image Pull Errors

```bash
# If using remote registry
kubectl describe pod <pod-name> -n astrology

# Create image pull secret
kubectl create secret docker-registry regcred \
  --docker-server=<your-registry> \
  --docker-username=<username> \
  --docker-password=<password> \
  -n astrology

# Add to deployment imagePullSecrets section
```

### Debug Commands

```bash
# Get all resources in namespace
kubectl get all -n astrology

# Deep inspection
kubectl get pods -n astrology -o wide
kubectl get pods -n astrology -o yaml

# Check specific pod logs with timestamps
kubectl logs -f deployment/user-service -n astrology --timestamps=true

# Previous logs (if crashed)
kubectl logs <pod-name> -n astrology --previous

# Describe node for resource issues
kubectl describe node

# Check persistent volumes
kubectl get pv
kubectl get pvc -n astrology
```

## STEP 9: CLEANUP

### Remove Kubernetes Deployment

```bash
# Delete namespace (removes all resources in it)
kubectl delete namespace astrology

# Or delete individual resources
kubectl delete deployment user-service -n astrology
kubectl delete deployment astrology-service -n astrology
kubectl delete deployment frontend -n astrology
kubectl delete svc user-service astrology-service frontend -n astrology
kubectl delete secret db-credentials -n astrology
kubectl delete configmap user-service-config astrology-service-config -n astrology
```

### Clean Local Docker

```bash
# Remove containers
docker-compose down -v

# Remove images
docker rmi astrology-user-service:latest
docker rmi astrology-astrology-service:latest
docker rmi astrology-frontend:latest

# Remove unused images/volumes
docker system prune -a
```

## STEP 10: PRODUCTION DEPLOYMENT CHECKLIST

```
Backend Setup:
✓ Use managed database (AWS RDS, Azure DB, Google Cloud SQL)
✓ Configure environment-specific ConfigMaps
✓ Use Secrets for all sensitive data
✓ Set resource requests and limits
✓ Configure HPA for auto-scaling
✓ Set up logging (ELK, CloudWatch, Stackdriver)
✓ Enable monitoring (Prometheus + Grafana)

Networking:
✓ Set up Ingress with SSL/TLS
✓ Configure DNS
✓ Use Network Policies
✓ Set up API rate limiting

Security:
✓ Use private container registry
✓ Enable Pod Security Policies
✓ Configure RBAC
✓ Scan images for vulnerabilities
✓ Use secrets encryption at rest

CI/CD:
✓ Automate Docker builds
✓ Automate testing
✓ Automate deployment
✓ Set up rollback procedures

Disaster Recovery:
✓ Database backups
✓ Regular testing of backups
✓ Documented runbooks
✓ Incident response procedures
```

## PERFORMANCE OPTIMIZATION TIPS

```bash
# Monitor and optimize resource limits
kubectl top pods -n astrology
kubectl describe node

# Use HPA for automatic scaling
kubectl get hpa -n astrology
kubectl describe hpa astrology-service-hpa -n astrology

# Check for pending requests
kubectl get events -n astrology --sort-by='.lastTimestamp'

# Optimize database queries
# Add indexes, use connection pooling

# Cache optimization
# Frontend: React Query, Redux for caching
# Backend: Redis for API caching
```

## INTEGRATION TESTS

```bash
# Create test user
USER_ID=$(curl -s -X POST http://localhost:5000/api/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Test","dob":"2000-01-01","place_of_birth":"Test"}' | jq -r '.user_id')

echo "Created user: $USER_ID"

# Get user
curl http://localhost:5000/api/users/$USER_ID

# Calculate astrology
curl -X POST http://localhost:5001/api/astrology/calculate \
  -H "Content-Type: application/json" \
  -d '{"dob":"2000-01-01 12:00:00","place_of_birth":"Test","latitude":0,"longitude":0}'

# Get results
curl http://localhost:5000/api/results/$USER_ID
```

## NEXT STEPS

1. Set up CI/CD pipeline (GitHub Actions, GitLab CI, Jenkins)
2. Add comprehensive logging (ELK Stack, CloudWatch)
3. Set up monitoring and alerting (Prometheus, Grafana, PagerDuty)
4. Implement database migration strategy
5. Add API rate limiting and authentication
6. Set up disaster recovery and backup procedures
7. Performance testing and optimization
8. Security scanning and vulnerability management

---

## QUICK REFERENCE

```bash
# Build all images
docker-compose build

# Start local services
docker-compose up -d

# Deploy to Kubernetes
kubectl create namespace astrology
kubectl apply -f k8s/ -n astrology

# Port forward for testing
kubectl port-forward svc/frontend 3000:3000 -n astrology

# View logs
docker-compose logs -f
kubectl logs -f deployment/frontend -n astrology

# Scale deployment
kubectl scale deployment astrology-service --replicas=5 -n astrology

# Clean up
docker-compose down -v
kubectl delete namespace astrology
```

---

Good luck with your deployment! 🚀
