# Vedic Astrology Microservices Application

A 3-tier microservices application that calculates Vedic astrology kundali (birth chart), rashi (zodiac), and recommends suitable career fields based on user input.

## Architecture

### Tier 1: Frontend (Client-Facing)
- **React.js** web interface
- **Node.js Express** server for serving static files
- Port: 3000
- Services: User input form, results display, API orchestration

### Tier 2: API Services
**User Service:**
- Python Flask/FastAPI backend
- Port: 5000
- Responsibilities: User data validation, storage, retrieval
- Database connection management

**Astrology Service:**
- Python with astronomical calculations
- Port: 5001
- Responsibilities: Kundali calculation, Rashi determination, Career recommendations
- Stateless and scalable

### Tier 3: Data Layer
- PostgreSQL/MongoDB: User profiles and results
- ConfigMaps: Astrology constants (zodiac dates, career mappings)

## Prerequisites

- Docker & Docker Compose
- Kubernetes cluster (local: minikube/Docker Desktop K8s, or remote)
- kubectl CLI
- Node.js v16+ (for local development)
- Python 3.8+ (for local development)

## Quick Start - Local Development

### 1. Clone/Setup Project
```bash
cd astrology-app
```

### 2. Build Docker Images
```bash
# Build all services
docker-compose build

# Or individual builds
docker build -t astrology-frontend:latest ./frontend
docker build -t astrology-user-service:latest ./user-service
docker build -t astrology-astrology-service:latest ./astrology-service
```

### 3. Run with Docker Compose (Local Testing)
```bash
docker-compose up -d

# Check services
docker-compose ps

# View logs
docker-compose logs -f frontend
docker-compose logs -f user-service
docker-compose logs -f astrology-service

# Stop
docker-compose down
```

**Access the app:**
- Frontend: http://localhost:3000
- User Service API docs: http://localhost:5000/api/docs (if using FastAPI)
- Astrology Service API docs: http://localhost:5001/api/docs

## Kubernetes Deployment

### 1. Create Namespace
```bash
kubectl create namespace astrology
```

### 2. Create ConfigMap (Astrology Constants)
```bash
kubectl apply -f k8s/configmap-astrology.yaml -n astrology
```

### 3. Create Database Secret
```bash
kubectl create secret generic db-credentials \
  --from-literal=db_user=postgres \
  --from-literal=db_password=your_secure_password \
  -n astrology
```

### 4. Deploy Services
```bash
# Deploy in order: dependencies first
kubectl apply -f k8s/deployment-user-service.yaml -n astrology
kubectl apply -f k8s/deployment-astrology-service.yaml -n astrology
kubectl apply -f k8s/deployment-frontend.yaml -n astrology

# Or all at once
kubectl apply -f k8s/ -n astrology
```

### 5. Expose Services (Choose One)

**Option A: Port Forward (Development)**
```bash
kubectl port-forward -n astrology svc/frontend 3000:3000
kubectl port-forward -n astrology svc/user-service 5000:5000
kubectl port-forward -n astrology svc/astrology-service 5001:5001
```

**Option B: LoadBalancer (Cloud)**
```bash
kubectl patch svc frontend -n astrology -p '{"spec":{"type":"LoadBalancer"}}'
# Get external IP
kubectl get svc -n astrology
```

**Option C: Ingress (Production)**
```bash
kubectl apply -f k8s/ingress.yaml -n astrology
# Access via ingress domain
```

### 6. Verify Deployment
```bash
# Check pods
kubectl get pods -n astrology

# Check services
kubectl get svc -n astrology

# View logs
kubectl logs -f deployment/frontend -n astrology
kubectl logs -f deployment/user-service -n astrology
kubectl logs -f deployment/astrology-service -n astrology

# Test connectivity (from inside cluster)
kubectl exec -it pod/frontend-xxxx -n astrology -- curl http://user-service:5000/health
```

## API Endpoints

### User Service (Port 5000)

**POST /api/users**
- Create/register new user
- Body: `{ "name": "string", "dob": "YYYY-MM-DD", "place_of_birth": "string", "latitude": "float", "longitude": "float" }`
- Returns: `{ "user_id": "uuid", "name": "string" }`

**GET /api/users/{user_id}**
- Retrieve user profile
- Returns: User object with stored results

**POST /api/calculate**
- Trigger astrology calculation
- Body: `{ "user_id": "uuid" }`
- Returns: Calculation job ID (async)

**GET /api/results/{user_id}**
- Fetch astrology results
- Returns: `{ "lagna_kundali": {...}, "rashi_kundali": {...}, "career_field": "string" }`

**GET /health**
- Service health check
- Returns: `{ "status": "healthy" }`

### Astrology Service (Port 5001)

**POST /api/calculate**
- Calculate kundali and recommendations
- Body: `{ "dob": "YYYY-MM-DD HH:MM:SS", "place_of_birth": "string", "latitude": "float", "longitude": "float" }`
- Returns: Complete astrology data

**GET /api/zodiac/{date}**
- Get zodiac sign for a date
- Returns: `{ "rashi": "Aries", "element": "Fire", "traits": [...] }`

**GET /health**
- Service health check
- Returns: `{ "status": "healthy" }`

## Scaling & Horizontal Pod Autoscaling (HPA)

```bash
# Enable HPA for Astrology Service (CPU-intensive)
kubectl autoscale deployment astrology-service --min=2 --max=10 --cpu-percent=70 -n astrology

# Or use HPA manifest
kubectl apply -f k8s/hpa.yaml -n astrology

# Monitor HPA
kubectl get hpa -n astrology
```

## Database Setup

### PostgreSQL (If using relational DB)
```bash
# Create database and tables
psql -U postgres -h localhost

CREATE DATABASE astrology_db;
\c astrology_db

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(255) NOT NULL,
  dob DATE NOT NULL,
  place_of_birth VARCHAR(255) NOT NULL,
  latitude FLOAT,
  longitude FLOAT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE astrology_results (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  lagna_kundali JSONB,
  rashi_kundali JSONB,
  career_field VARCHAR(255),
  calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_user_results ON astrology_results(user_id);
```

## Monitoring & Logging

### Prometheus Metrics
Services expose metrics on `/metrics` endpoint
- Request count
- Response latency
- Error rates
- Database connection pool

### Log Aggregation
Logs are written to stdout/stderr (container logs)
Integrate with ELK stack or Cloud logging for production

### Health Checks
```bash
# Liveness probe
curl http://localhost:5000/health

# Readiness probe
curl http://localhost:5000/ready
```

## Development Workflow

### Local Testing (without Docker)

**User Service:**
```bash
cd user-service
pip install -r requirements.txt
export FLASK_APP=app.py
export FLASK_ENV=development
flask run --port=5000
```

**Astrology Service:**
```bash
cd astrology-service
pip install -r requirements.txt
python app.py
```

**Frontend:**
```bash
cd frontend
npm install
npm start
```

### Testing

```bash
# Run unit tests
docker-compose exec user-service pytest tests/
docker-compose exec astrology-service pytest tests/

# Load testing
ab -n 100 -c 10 http://localhost:3000/
```

## Troubleshooting

### Services can't communicate
```bash
# Check DNS resolution within cluster
kubectl exec -it pod/<pod-name> -n astrology -- nslookup user-service

# Check service endpoints
kubectl get endpoints -n astrology

# Check NetworkPolicy
kubectl get networkpolicy -n astrology
```

### Database connection fails
```bash
# Verify secret is mounted
kubectl describe pod user-service-xxxx -n astrology | grep -A 5 Environment

# Check database service
kubectl get svc -n astrology | grep postgres
```

### High latency / timeouts
- Check pod resource limits in deployments
- Monitor CPU/memory: `kubectl top pods -n astrology`
- Increase replicas: `kubectl scale deployment astrology-service --replicas=3 -n astrology`

## Production Checklist

- [ ] Use managed database (AWS RDS, Azure DB, Google Cloud SQL)
- [ ] Enable pod resource limits and requests
- [ ] Set up ConfigMaps for environment-specific config
- [ ] Use Secrets for sensitive data (no hardcoding)
- [ ] Enable HTTPS with cert-manager
- [ ] Set up proper logging and monitoring (Prometheus + Grafana)
- [ ] Configure database backups
- [ ] Set up CI/CD pipeline (GitHub Actions, GitLab CI, Jenkins)
- [ ] Use private container registry (ECR, GCR, ACR)
- [ ] Enable pod security policies
- [ ] Set resource quotas per namespace
- [ ] Configure network policies for service mesh (Istio/Linkerd)
- [ ] Use external secrets operator for sensitive data
- [ ] Set up alerts and incident response

## Performance Optimization

### Caching
- Frontend: Cache API responses (React Query/Redux)
- Services: Redis cache for astrology calculations
- Database: Query result caching

### Async Processing
- Offload heavy calculations to job queue (Celery + RabbitMQ)
- User receives email when calculation completes

### CDN
- Serve static frontend assets via CDN
- Cache astrology constants

## Cost Optimization (Kubernetes)

```bash
# Pod disruption budgets (prevent eviction)
kubectl apply -f k8s/pdb.yaml

# Spot instances (if cloud provider supports)
# Node auto-scaling based on resource demands
```

## CI/CD Integration

### GitHub Actions Example
```yaml
name: Build and Deploy
on: [push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Build Docker images
        run: docker-compose build
      - name: Push to registry
        run: docker push $REGISTRY/astrology-*
      - name: Deploy to K8s
        run: kubectl apply -f k8s/
```

## License
MIT

## Support
For issues and questions, refer to service-specific documentation in each service directory.
