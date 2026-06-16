# Deployment Guide

## Quick Start (5 minutes)

### 1. Local Development with Docker Compose

```bash
# Start all services
make docker-up

# Wait for services to be ready (~30 seconds)
sleep 30

# Test the API
curl http://localhost:8000/health

# Access dashboard
# Dashboard: http://localhost:3000
# Grafana: http://localhost:3000 (admin/admin)
# Prometheus: http://localhost:9090
```

### 2. Get Your First Recommendations

```bash
curl -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "user_context": {
      "user_id": "user_001",
      "session_id": "session_001",
      "device": "web"
    },
    "num_recommendations": 5,
    "diversity_weight": 0.3
  }'
```

## Production Deployment

### Prerequisites
- Kubernetes 1.24+
- kubectl configured
- Docker Registry access
- PostgreSQL 15+ (external or in-cluster)
- Redis 7+ (external or in-cluster)

### Step 1: Build and Push Docker Image

```bash
# Set your registry
export REGISTRY=your-registry.com
export IMAGE_NAME=recommendation-engine/api
export VERSION=v1.0.0

# Build image
docker build -f Dockerfile.api -t $REGISTRY/$IMAGE_NAME:$VERSION .

# Push to registry
docker push $REGISTRY/$IMAGE_NAME:$VERSION
```

### Step 2: Deploy to Kubernetes

```bash
# Create namespace
kubectl create namespace recommendation-engine

# Apply deployments
kubectl apply -f k8s/api-deployment.yaml

# Check deployment status
kubectl get pods -n recommendation-engine
kubectl get svc -n recommendation-engine

# View logs
kubectl logs -f deployment/api-deployment -n recommendation-engine
```

### Step 3: Configure External Services

Update environment variables for production:

```yaml
# k8s/api-deployment.yaml
env:
  - name: REDIS_HOST
    value: "your-redis-cluster.internal"
  - name: DATABASE_URL
    value: "postgresql://user:pass@your-postgres.internal/recommendation_db"
  - name: KAFKA_BROKER
    value: "kafka-broker-1:9092,kafka-broker-2:9092"
```

### Step 4: Set Up Monitoring

```bash
# Install Prometheus Operator (if not already installed)
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack

# Deploy Grafana dashboards
kubectl apply -f k8s/monitoring/grafana-dashboards.yaml

# Access Prometheus
kubectl port-forward svc/prometheus-kube-prometheus-prometheus 9090:9090

# Access Grafana
kubectl port-forward svc/prometheus-grafana 3000:80
```

## Scaling Configuration

### Horizontal Scaling

The deployment includes HorizontalPodAutoscaler that automatically scales based on:
- CPU utilization > 70%
- Memory utilization > 80%

Current configuration:
- Minimum replicas: 3
- Maximum replicas: 10
- Scale-up: 30 seconds (100% increase)
- Scale-down: 300 seconds (50% decrease)

Modify in `k8s/api-deployment.yaml`:

```yaml
minReplicas: 3
maxReplicas: 10
metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        averageUtilization: 70  # Adjust this value
```

### Vertical Scaling

Adjust resource requests/limits in deployment:

```yaml
resources:
  requests:
    memory: "512Mi"    # Increase for more features
    cpu: "500m"        # Increase for more throughput
  limits:
    memory: "1Gi"      # Must be > requests
    cpu: "1000m"
```

## Database Setup

### PostgreSQL Initialization

```bash
# Connect to database
kubectl exec -it deployment/postgres -n recommendation-engine -- \
  psql -U postgres

# Run initialization
\i /docker-entrypoint-initdb.d/init.sql

# Verify tables created
\dt
```

### Data Population

```bash
# Sample data is automatically inserted by init.sql
# For production, use ETL pipeline to populate:

# 1. Item catalog (from your products)
INSERT INTO items (item_id, item_name, category, provider_id)
SELECT * FROM your_product_table;

# 2. User data (from your CRM)
INSERT INTO users (user_id, created_at)
SELECT * FROM your_user_table;

# 3. Historical interactions (for training)
INSERT INTO interactions (user_id, item_id, interaction_type, timestamp)
SELECT * FROM your_events_table;
```

### Backup and Recovery

```bash
# Backup database
kubectl exec -it deployment/postgres -- \
  pg_dump -U admin recommendation_db > backup.sql

# Restore database
kubectl exec -i deployment/postgres -- \
  psql -U admin recommendation_db < backup.sql
```

## Performance Tuning

### Database Optimization

```sql
-- Create additional indexes for your workload
CREATE INDEX idx_interactions_session_id ON interactions(session_id);
CREATE INDEX idx_recommendations_experiment_id ON recommendations(experiment_variant);

-- Analyze and vacuum
ANALYZE;
VACUUM ANALYZE;
```

### Redis Optimization

```bash
# Connect to Redis
redis-cli -h redis-service

# Set memory policies
CONFIG SET maxmemory-policy allkeys-lru  # Evict any key when full

# Persist data
CONFIG SET save "900 1 300 10 60 10000"  # Save every 15 min / 300s / 60s

# Monitor performance
INFO stats
```

### Kafka Configuration

```bash
# Increase consumer group parallelism
# In docker-compose.yml or Kubernetes ConfigMap:
num.stream.threads=4
num.network.threads=8
```

## Load Testing

### Prepare for Traffic

```bash
# 1. Run load tests to find bottlenecks
make stress-test

# 2. Monitor during load
watch 'curl -s http://localhost:8000/metrics | python -m json.tool | grep -E "latency|error|throughput"'

# 3. Adjust resources based on results
```

### Expected Performance

With 3 replicas:
- **Throughput**: 5,000-7,000 req/s
- **P50 latency**: 10-15ms
- **P95 latency**: 25-35ms
- **P99 latency**: 40-50ms

With 10 replicas:
- **Throughput**: 15,000-20,000 req/s
- **P50 latency**: 8-12ms
- **P95 latency**: 20-30ms
- **P99 latency**: 35-45ms

## Monitoring & Alerts

### Key Metrics to Monitor

1. **Latency**
   - Alert: P99 > 100ms
   - Action: Scale up, check database performance

2. **Throughput**
   - Alert: < 5,000 req/s (below SLA)
   - Action: Scale up, investigate bottleneck

3. **Error Rate**
   - Alert: > 1%
   - Action: Check logs, investigate service health

4. **Cache Hit Rate**
   - Alert: < 50%
   - Action: Increase cache size, check TTL settings

5. **Model Quality**
   - Alert: CTR drop > 10%
   - Action: Investigate model drift, retrain

### Alert Rules (Prometheus)

```yaml
groups:
  - name: recommendation_engine
    interval: 1m
    rules:
      - alert: HighLatency
        expr: histogram_quantile(0.99, recommendation_latency_ms) > 100
        for: 5m
        annotations:
          summary: "Recommendation latency is high"

      - alert: HighErrorRate
        expr: recommendation_error_rate > 0.01
        for: 5m
        annotations:
          summary: "Error rate exceeds 1%"

      - alert: LowThroughput
        expr: recommendation_throughput_rps < 5000
        for: 5m
        annotations:
          summary: "Throughput below target"
```

## Troubleshooting

### Service won't start

```bash
# Check logs
kubectl logs deployment/api-deployment -n recommendation-engine

# Check resource availability
kubectl describe nodes

# Check if dependencies are running
kubectl get pods -n recommendation-engine
```

### High latency

```bash
# 1. Check cache hit rate
curl http://localhost:8000/metrics | grep cache_hit_rate

# 2. Check database query performance
kubectl exec -it postgres -- \
  psql -U admin -d recommendation_db -c "SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;"

# 3. Check Qdrant performance
curl http://qdrant:6333/health
```

### Model serving issues

```bash
# Check model status
curl http://localhost:8000/model-status

# Check model predictions
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"features": [...]}'
```

## Disaster Recovery

### Backup Strategy

Daily backups of:
- PostgreSQL database
- Model artifacts
- Experiment results
- Configuration files

```bash
# Automated backup (cron job)
0 2 * * * kubectl exec -i postgres -n recommendation-engine -- \
  pg_dump -U admin recommendation_db | gzip > /backups/db-$(date +%Y%m%d).sql.gz
```

### Restore Procedure

```bash
# 1. Scale down deployment
kubectl scale deployment api-deployment --replicas=0 -n recommendation-engine

# 2. Restore database
zcat /backups/db-20240101.sql.gz | kubectl exec -i postgres -n recommendation-engine -- \
  psql -U admin recommendation_db

# 3. Restore model artifacts
kubectl cp /backups/models/. recommendation-engine/api-deployment:/app/models/

# 4. Scale up deployment
kubectl scale deployment api-deployment --replicas=3 -n recommendation-engine

# 5. Verify health
curl http://localhost:8000/health
```

## Next Steps

1. **Customize recommendation logic**: Modify services in `backend/services/`
2. **Add your data sources**: Connect to your database in `feature_store.py`
3. **Implement your models**: Add your trained models to model serving
4. **Configure monitoring**: Set up alerts for your specific SLOs
5. **Run A/B tests**: Use the A/B testing framework for validation
