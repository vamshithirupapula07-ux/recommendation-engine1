# Production Recommendation Engine with Real-Time Personalization

A production-grade, multi-strategy recommendation system that fuses collaborative filtering, content-based filtering, knowledge graph embeddings, and contextual bandits into a unified serving layer capable of real-time personalization at scale.

## Features

### Core Recommendation Components
- **Two-Tower Deep Retrieval Model**: User and item embeddings for sub-10ms ANN retrieval
- **DLRM Re-Ranker**: Deep Learning Recommendation Model with dense and sparse features
- **Contextual Bandits**: LinUCB and Thompson Sampling for cold-start exploration
- **Cold-Start Handling**: Specialized strategies for new users and items
- **Multi-Objective Optimization**: Balance relevance, diversity, and fairness

### Production Infrastructure
- **High-Performance API**: FastAPI with async request handling, <50ms P99 latency
- **Real-Time Streaming**: Apache Kafka for event ingestion and feature computation
- **Online Feature Store**: Redis for <10ms feature retrieval
- **Vector Database**: Qdrant for approximate nearest neighbor search
- **A/B Testing Framework**: Sequential hypothesis testing with always-valid p-values
- **Fairness Auditing**: Demographic parity and equal opportunity constraints
- **Comprehensive Monitoring**: Prometheus metrics, Grafana dashboards, distributed tracing

### Deployment
- **Docker Compose**: Local development with all services
- **Kubernetes**: Production deployment with horizontal scaling, health checks, PDBs
- **CI/CD**: GitHub Actions pipeline with automated testing and deployment
- **Infrastructure as Code**: Terraform manifests for cloud provisioning

## Architecture

```
┌─────────────────────────────────────────────┐
│        API Gateway / Load Balancer          │
└────────────────────┬────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
    ┌───▼──┐  ┌────▼────┐  ┌────▼────┐
    │ API  │  │Candidate│  │  DLRM   │
    │  1   │  │Generator│  │ Ranker  │
    │      │  │(Qdrant) │  │         │
    └───┬──┘  └────┬────┘  └────┬────┘
        │         │            │
    ┌───▼─────────▼────────────▼───┐
    │   Feature Store (Redis)       │
    └───┬──────────────────────┬────┘
        │                      │
    ┌───▼──┐            ┌─────▼────┐
    │Kafka │            │PostgreSQL│
    │Events│            │(Offline) │
    └──────┘            └──────────┘
```

## Installation

### Prerequisites
- Docker and Docker Compose
- Python 3.11+
- Node.js 18+
- Kubernetes 1.24+ (for production)
- PostgreSQL 15+ (for feature store)

### Local Development Setup

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/recommendation-engine
cd recommendation-engine
```

2. **Start services with Docker Compose**
```bash
docker-compose up -d
```

This will start:
- FastAPI backend (port 8000)
- React dashboard (port 3000)
- Redis (port 6379)
- Kafka (port 9092)
- Qdrant (port 6333)
- PostgreSQL (port 5432)
- Prometheus (port 9090)
- Grafana (port 3000)

3. **Verify services are running**
```bash
curl http://localhost:8000/health
# Should return: {"status": "healthy", ...}
```

4. **Access the dashboard**
Open http://localhost:3000 in your browser

## API Usage

### Get Recommendations

```bash
curl -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "user_context": {
      "user_id": "user_001",
      "session_id": "session_001",
      "device": "web",
      "location": "NYC"
    },
    "num_recommendations": 10,
    "diversity_weight": 0.3,
    "explore_exploit_ratio": 0.1,
    "filter_category": "electronics"
  }'
```

### Track User Interaction

```bash
curl -X POST http://localhost:8000/track \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_001",
    "session_id": "session_001",
    "item_id": "item_00001",
    "interaction_type": "click",
    "timestamp": 1700000000,
    "value": 1.0
  }'
```

### Create A/B Test

```bash
curl -X POST http://localhost:8000/experiments \
  -H "Content-Type: application/json" \
  -d '{
    "experiment_id": "exp_001",
    "name": "Control vs Treatment",
    "start_time": 1700000000,
    "end_time": 1700100000,
    "control_variant": "control",
    "treatment_variant": "treatment_v1",
    "traffic_split": 0.5,
    "primary_metric": "ctr",
    "guardrail_metrics": ["latency", "error_rate"]
  }'
```

### Get Experiment Results

```bash
curl http://localhost:8000/experiments/exp_001/results
```

### Run Fairness Audit

```bash
curl http://localhost:8000/fairness-audit
```

### View Metrics

```bash
curl http://localhost:8000/metrics
```

## Configuration

### Environment Variables

```bash
# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# Kafka
KAFKA_BROKER=localhost:9092
KAFKA_TOPIC_INTERACTIONS=user_interactions

# Qdrant
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION_NAME=items

# Database
DATABASE_URL=postgresql://admin:password@localhost/recommendation_db

# Logging
LOG_LEVEL=INFO
```

### Tuning Parameters

**Feature Store**
```python
USER_FEATURE_TTL = 3600  # 1 hour
ITEM_FEATURE_TTL = 3600
CACHE_SIZE = 100000
```

**Candidate Generation**
```python
EMBEDDING_DIM = 128
TOP_K_CANDIDATES = 100
ANN_SEARCH_THRESHOLD = 0.5
```

**Diversity Ranking**
```python
LAMBDA_DIVERSITY = 0.3  # Balance relevance vs diversity
DPP_LAMBDA = 0.5  # DPP kernel scaling
```

**Fairness**
```python
DEMOGRAPHIC_PARITY_TOLERANCE = 0.1
PROVIDER_EXPOSURE_THRESHOLD = 0.15
```

## Production Deployment

### Kubernetes Deployment

1. **Build and push Docker image**
```bash
docker build -f Dockerfile.api -t recommendation-engine/api:v1.0.0 .
docker push recommendation-engine/api:v1.0.0
```

2. **Deploy to Kubernetes**
```bash
kubectl apply -f k8s/api-deployment.yaml
kubectl apply -f k8s/database.yaml
kubectl apply -f k8s/cache.yaml
```

3. **Monitor deployment**
```bash
kubectl get pods -n recommendation-engine
kubectl logs -f deployment/api-deployment -n recommendation-engine
```

4. **Configure auto-scaling**
```bash
kubectl autoscale deployment api-deployment \
  --min=3 \
  --max=10 \
  --cpu-percent=70 \
  -n recommendation-engine
```

### Performance Targets

- **Latency**: P99 < 50ms
- **Throughput**: 10,000+ requests/second
- **Error Rate**: < 1%
- **Cache Hit Rate**: > 70%
- **Availability**: 99.9% uptime

## Monitoring

### Prometheus Metrics

Key metrics exposed:
- `recommendation_latency_p50_ms`, `_p95_ms`, `_p99_ms`
- `recommendation_throughput_rps`
- `recommendation_error_rate`
- `cache_hit_rate`
- `model_online_ctr`
- `model_online_ndcg_10`
- `fairness_gap`

### Grafana Dashboards

Pre-built dashboards included:
- **System Health**: Latency percentiles, throughput, error rates
- **Model Quality**: CTR, NDCG, diversity metrics
- **Fairness**: Provider exposure, demographic parity
- **Infrastructure**: CPU, memory, disk usage

Access at http://localhost:3000 (admin/admin)

### Distributed Tracing

OpenTelemetry traces capture full request lifecycle:
- Feature retrieval latency
- Candidate generation time
- Scoring/ranking time
- Fairness constraint computation
- Cache hits/misses

## Testing

### Unit Tests

```bash
pytest backend/tests/unit/ -v --cov=backend
```

### Integration Tests

```bash
pytest backend/tests/integration/ -v
```

### Load Testing

```bash
locust -f tests/load/locustfile.py --host=http://localhost:8000 -u 1000 -r 100
```

### A/B Test Validation

```bash
python tests/ab_test_validation.py
```

## Project Structure

```
recommendation-engine/
├── backend/
│   ├── app.py                    # Main FastAPI application
│   ├── services/
│   │   ├── feature_store.py     # Online/offline feature management
│   │   ├── candidate_generator.py # Two-Tower ANN retrieval
│   │   ├── ranker.py            # DLRM re-ranking
│   │   ├── cold_start_handler.py # Contextual bandits
│   │   ├── diversity_ranker.py   # MMR/DPP diversity
│   │   ├── fairness_enforcer.py  # Fairness constraints
│   │   └── ab_testing.py         # Sequential testing
│   └── utils/
│       ├── monitoring.py         # Metrics collection
│       └── cache.py              # Multi-layer caching
├── frontend/
│   ├── src/
│   │   └── App.jsx              # React dashboard
│   ├── package.json
│   └── Dockerfile
├── k8s/
│   ├── api-deployment.yaml
│   ├── database.yaml
│   └── cache.yaml
├── tests/
│   ├── unit/
│   ├── integration/
│   └── load/
├── docker-compose.yml
├── requirements.txt
├── init.sql
└── README.md
```

## References

Academic papers and research referenced:
- MeLU: Meta-Learned User Preference Estimator for Cold-Start
- HyperRS: Hypernetwork-Based Recommender System
- CDARS: Real-Time Adaptive Learning and Multi-Domain Knowledge Graphs
- Monolith: Real Time Recommendation System with Collisionless Embedding Table
- Joint Neural Collaborative Filtering (JNCF)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Write tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues, feature requests, or questions:
- GitHub Issues: https://github.com/yourusername/recommendation-engine/issues
- Documentation: https://recommendation-engine.readthedocs.io
- Email: engineering@example.com

## Acknowledgments

Built with state-of-the-art techniques from:
- ACM SIGKDD
- IEEE HPCA
- ArXiv Machine Learning
- Industry best practices from Meta, Amazon, ByteDance
