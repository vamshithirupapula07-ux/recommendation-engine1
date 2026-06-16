"""
Production Recommendation Engine - FastAPI Application
Real-time personalization with cold-start handling
"""

import asyncio
import time
from contextlib import asynccontextmanager
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
import os

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .database import engine, Base
from .dependencies import get_user_repo, get_movie_repo, get_interaction_repo, get_recommendation_repo
from .services.feature_store import FeatureStore
from .services.candidate_generator import CandidateGenerator
from .services.ranker import DLRMRanker
from .services.cold_start_handler import ColdStartHandler
from .services.diversity_ranker import DiversityRanker
from .services.fairness_enforcer import FairnessEnforcer
from .services.ab_testing import ABTestingEngine
from .utils.monitoring import MetricsCollector
from .utils.cache import CacheManager
from .logging_config import setup_logging

# Initialize logging
setup_logging()
logger = logging.getLogger(__name__)

# Initialize services
feature_store = None
candidate_generator = None
ranker = None
cold_start_handler = None
diversity_ranker = None
fairness_enforcer = None
ab_testing_engine = None
metrics_collector = None
cache_manager = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup services on startup/shutdown"""
    global feature_store, candidate_generator, ranker, cold_start_handler
    global diversity_ranker, fairness_enforcer, ab_testing_engine, metrics_collector, cache_manager
    
    logger.info("Initializing database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database tables: {e}")
        
    logger.info("Initializing services...")
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))

    feature_store = FeatureStore(redis_host=redis_host, redis_port=redis_port)
    candidate_generator = CandidateGenerator()
    ranker = DLRMRanker()
    cold_start_handler = ColdStartHandler()

    diversity_ranker = DiversityRanker()
    fairness_enforcer = FairnessEnforcer()
    ab_testing_engine = ABTestingEngine()
    metrics_collector = MetricsCollector()
    cache_manager = CacheManager()
    
    await feature_store.initialize()
    await candidate_generator.initialize()
    await ranker.initialize()
    
    logger.info("All services initialized successfully")
    yield
    
    logger.info("Shutting down services...")
    await feature_store.close()
    await candidate_generator.close()
    logger.info("Shutdown complete")


app = FastAPI(
    title="Production Recommendation Engine",
    description="Real-time personalized recommendations with cold-start handling",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Request/Response Models
# ============================================================================

class UserContext(BaseModel):
    user_id: str
    session_id: str
    device: str = "web"
    location: Optional[str] = None
    context_features: Optional[dict] = None


class RecommendationRequest(BaseModel):
    user_context: UserContext
    num_recommendations: int = 10
    diversity_weight: float = 0.3
    explore_exploit_ratio: float = 0.1
    filter_category: Optional[str] = None
    exclude_items: Optional[List[str]] = None


class ItemRecommendation(BaseModel):
    item_id: str
    item_name: str
    score: float
    rank: int
    explanation: List[str]
    diversity_boost: float
    fairness_adjusted: bool


class RecommendationResponse(BaseModel):
    request_id: str
    user_id: str
    recommendations: List[ItemRecommendation]
    experiment_variant: str
    latency_ms: float
    cache_hit: bool


class UserInteractionEvent(BaseModel):
    user_id: str
    session_id: str
    item_id: str
    interaction_type: str  # "click", "view", "purchase", "rating"
    timestamp: float
    value: Optional[float] = None


class UserCreate(BaseModel):
    user_id: str
    name: Optional[str] = None
    email: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    segment: Optional[str] = None


class MovieCreate(BaseModel):
    movie_id: str
    title: str
    genres: Optional[str] = None
    release_year: Optional[int] = None
    provider_id: Optional[str] = None


class RatingCreate(BaseModel):
    user_id: str
    movie_id: str
    rating: float


class ExperimentConfig(BaseModel):
    experiment_id: str
    name: str
    start_time: float
    end_time: float
    control_variant: str
    treatment_variant: str
    traffic_split: float = 0.5
    primary_metric: str
    guardrail_metrics: List[str]


class MetricsSnapshot(BaseModel):
    timestamp: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    throughput_rps: float
    error_rate: float
    cache_hit_rate: float
    model_quality_metrics: dict


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0"
    }


@app.post("/users")
async def create_user(user_data: UserCreate, user_repo = Depends(get_user_repo)):
    """Create or load user in the DB"""
    user = user_repo.get_or_create(
        user_id=user_data.user_id,
        name=user_data.name,
        email=user_data.email,
        age=user_data.age,
        gender=user_data.gender,
        segment=user_data.segment
    )
    return {"status": "success", "user_id": user.user_id}


@app.post("/movies")
async def create_movie(movie_data: MovieCreate, movie_repo = Depends(get_movie_repo)):
    """Create or load movie/item in the DB"""
    movie = movie_repo.get_or_create(
        movie_id=movie_data.movie_id,
        title=movie_data.title,
        genres=movie_data.genres,
        release_year=movie_data.release_year,
        provider_id=movie_data.provider_id
    )
    return {"status": "success", "movie_id": movie.movie_id}


@app.post("/ratings")
async def create_rating(
    rating_data: RatingCreate,
    interaction_repo = Depends(get_interaction_repo),
    user_repo = Depends(get_user_repo)
):
    """Submit a movie rating"""
    interaction = interaction_repo.create(
        user_id=rating_data.user_id,
        movie_id=rating_data.movie_id,
        interaction_type="rating",
        value=rating_data.rating
    )
    user_repo.increment_interaction_count(rating_data.user_id)
    return {"status": "success", "interaction_id": interaction.interaction_id}


@app.post("/recommend", response_model=RecommendationResponse)
async def get_recommendations(
    request: RecommendationRequest,
    background_tasks: BackgroundTasks,
    recommendation_repo = Depends(get_recommendation_repo),
    user_repo = Depends(get_user_repo)
) -> RecommendationResponse:
    """Get personalized recommendations for a user"""
    start_time = time.time()
    request_id = f"{request.user_context.user_id}_{int(start_time * 1000)}"
    
    try:
        # Check cache first
        cache_key = f"rec_{request.user_context.user_id}_{request.user_context.session_id}"
        cached_result = cache_manager.get(cache_key)
        cache_hit = False
        
        if cached_result:
            cached_result['request_id'] = request_id
            cached_result['latency_ms'] = (time.time() - start_time) * 1000
            cached_result['cache_hit'] = True
            metrics_collector.record_cache_hit()
            return RecommendationResponse(**cached_result)
        
        metrics_collector.record_cache_miss()
        
        # Get or compute user features
        user_features = await feature_store.get_user_features(
            request.user_context.user_id,
            request.user_context.session_id
        )
        
        # Query database to sync is_cold_start status
        db_user = user_repo.get_by_id(request.user_context.user_id)
        if db_user:
            user_features['interaction_count'] = db_user.interaction_count
            is_cold_start = db_user.is_cold_start
        else:
            # Fallback if user doesn't exist in DB yet
            is_cold_start = user_features.get('interaction_count', 0) < 5
        
        if is_cold_start:
            logger.info(f"Cold-start detected for user {request.user_context.user_id}")
            candidates = await cold_start_handler.get_candidates(
                user_context=request.user_context,
                num_candidates=request.num_recommendations * 3,
                strategy="popularity_explore"
            )
        else:
            # Standard candidate generation via ANN
            candidates = await candidate_generator.get_candidates(
                user_features=user_features,
                user_context=request.user_context,
                num_candidates=request.num_recommendations * 3,
                filter_category=request.filter_category,
                exclude_items=request.exclude_items
            )
        
        # DLRM re-ranking
        scored_candidates = await ranker.score_candidates(
            candidates=candidates,
            user_features=user_features,
            user_context=request.user_context
        )
        
        # Apply diversity constraints
        if request.diversity_weight > 0:
            diverse_candidates = diversity_ranker.rerank_mmr(
                candidates=scored_candidates,
                user_features=user_features,
                lambda_diversity=request.diversity_weight,
                top_k=request.num_recommendations
            )
        else:
            diverse_candidates = scored_candidates[:request.num_recommendations]
        
        # Apply fairness constraints
        final_recommendations = fairness_enforcer.enforce_parity(
            candidates=diverse_candidates,
            constraint_type="demographic_parity",
            tolerance=0.1
        )
        
        # A/B test assignment
        experiment_variant = ab_testing_engine.assign_variant(
            user_id=request.user_context.user_id,
            experiment_id="default_experiment"
        )
        
        # Format response
        recommendations = [
            ItemRecommendation(
                item_id=c['item_id'],
                item_name=c['item_name'],
                score=c['score'],
                rank=idx + 1,
                explanation=c.get('explanation', []),
                diversity_boost=c.get('diversity_boost', 0.0),
                fairness_adjusted=c.get('fairness_adjusted', False)
            )
            for idx, c in enumerate(final_recommendations)
        ]
        
        latency_ms = (time.time() - start_time) * 1000
        
        response = RecommendationResponse(
            request_id=request_id,
            user_id=request.user_context.user_id,
            recommendations=recommendations,
            experiment_variant=experiment_variant,
            latency_ms=latency_ms,
            cache_hit=cache_hit
        )
        
        # Cache the response
        cache_manager.set(cache_key, response.model_dump(), ttl=300)
        
        # Save recommendations asynchronously or in background task to database
        try:
            items_to_save = [
                {"item_id": r.item_id, "score": r.score, "rank": r.rank}
                for r in recommendations
            ]
            background_tasks.add_task(
                recommendation_repo.save_batch,
                request_id=request_id,
                user_id=request.user_context.user_id,
                items=items_to_save,
                experiment_variant=experiment_variant
            )
        except Exception as db_err:
            logger.error(f"Error saving recommendations to DB: {db_err}")
        
        # Record metrics
        background_tasks.add_task(
            metrics_collector.record_recommendation,
            request_id=request_id,
            latency_ms=latency_ms,
            num_recommendations=len(recommendations),
            is_cold_start=is_cold_start
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error in recommendation pipeline: {str(e)}")
        metrics_collector.record_error(request_id)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/track")
@app.post("/events")
async def track_user_interaction(
    event: UserInteractionEvent,
    background_tasks: BackgroundTasks,
    interaction_repo = Depends(get_interaction_repo),
    user_repo = Depends(get_user_repo)
):
    """Track user interactions and stream to downstream pipelines"""
    try:
        # Save interaction to DB
        try:
            interaction_repo.create(
                user_id=event.user_id,
                movie_id=event.item_id,
                interaction_type=event.interaction_type,
                session_id=event.session_id,
                value=event.value,
                timestamp=datetime.utcfromtimestamp(event.timestamp) if event.timestamp else None
            )
            user_repo.increment_interaction_count(event.user_id)
        except Exception as db_err:
            logger.warning(f"Failed to persist interaction: {db_err}")

        # Send to Kafka for streaming processing
        background_tasks.add_task(
            feature_store.publish_interaction_event,
            event
        )
        
        # Update online features immediately
        background_tasks.add_task(
            feature_store.update_user_features,
            user_id=event.user_id,
            interaction_event=event
        )
        
        return {
            "status": "recorded",
            "event_id": f"{event.user_id}_{event.item_id}_{int(event.timestamp * 1000)}"
        }
    except Exception as e:
        logger.error(f"Error tracking interaction: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/experiments")
async def create_experiment(config: ExperimentConfig):
    """Create a new A/B testing experiment"""
    try:
        experiment_id = ab_testing_engine.create_experiment(config)
        return {
            "experiment_id": experiment_id,
            "status": "created",
            "message": f"Experiment '{config.name}' created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/experiments/{experiment_id}/results")
async def get_experiment_results(experiment_id: str):
    """Get statistical results for an experiment"""
    try:
        results = ab_testing_engine.get_experiment_results(experiment_id)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/metrics")
async def get_metrics_snapshot() -> MetricsSnapshot:
    """Get current system metrics snapshot"""
    try:
        snapshot = metrics_collector.get_snapshot()
        return MetricsSnapshot(**snapshot)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/fairness-audit")
async def run_fairness_audit():
    """Run fairness audit on current recommendations"""
    try:
        audit_results = await fairness_enforcer.run_audit()
        return {
            "timestamp": time.time(),
            "audit_results": audit_results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/cold-start-simulation")
async def simulate_cold_start_progression(user_id: str, num_interactions: int = 5):
    """Simulate how recommendations evolve as a new user interacts"""
    try:
        progression = await cold_start_handler.simulate_progression(
            user_id=user_id,
            num_interactions=num_interactions
        )
        return {
            "user_id": user_id,
            "progression": progression
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        access_log=True
    )
