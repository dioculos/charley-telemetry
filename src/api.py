from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from src.models import (
    Config, ClassificationSummary, MemorySummary, 
    HealthResponse, URLCount
)
from src.aggregator import LogAggregator
from src.config_manager import ConfigManager

app = FastAPI(
    title="Charley Telemetry & Control",
    description="Analytics and configuration API for Agent Charley telemetry",
    version="1.0.0"
)

aggregation_result = None
config_manager = ConfigManager()

@app.on_event("startup")
async def startup_event():
    global aggregation_result
    print("Loading and aggregating logs...")
    aggregator = LogAggregator()
    aggregation_result = aggregator.process_file("data/agent-charley.ndjson")
    print(f"Processed {aggregation_result.total_lines} lines")
    print(f"Found {aggregation_result.total_classifications} classifications")
    print(f"Parsing errors: {aggregation_result.parsing_errors}")

@app.get("/", response_class=HTMLResponse)
def root():
    return """
    <html>
        <head><title>Charley Telemetry API</title></head>
        <body>
            <h1>Charley Telemetry & Control API</h1>
            <p>Visit <a href="/docs">/docs</a> for interactive API documentation</p>
            <h2>Endpoints:</h2>
            <ul>
                <li><a href="/health">GET /health</a> - Health check</li>
                <li><a href="/analytics/classification">GET /analytics/classification</a> - Classification stats</li>
                <li><a href="/analytics/memory">GET /analytics/memory</a> - Memory stats</li>
                <li><a href="/config">GET /config</a> - Current configuration</li>
                <li>PUT /config - Update configuration</li>
            </ul>
        </body>
    </html>
    """

@app.get("/health", response_model=HealthResponse)
def health():
    if aggregation_result is None:
        raise HTTPException(status_code=503, detail="Aggregation not completed")
    
    return HealthResponse(
        status="healthy",
        total_log_lines_processed=aggregation_result.total_lines,
        parsing_errors=aggregation_result.parsing_errors
    )

@app.get("/analytics/classification", response_model=ClassificationSummary)
def get_classification_analytics():
    if aggregation_result is None:
        raise HTTPException(status_code=503, detail="Aggregation not completed")
    
    top_blocked = [
        URLCount(url=url, block_count=count)
        for url, count in aggregation_result.blocked_urls.most_common(10)
    ]
    
    return ClassificationSummary(
        total_classifications=aggregation_result.total_classifications,
        count_by_label=dict(aggregation_result.count_by_label),
        count_by_source=dict(aggregation_result.count_by_source),
        avg_model_ms=aggregation_result.avg_model_ms,
        top_blocked_urls=top_blocked
    )

@app.get("/analytics/memory", response_model=MemorySummary)
def get_memory_analytics():
    if aggregation_result is None:
        raise HTTPException(status_code=503, detail="Aggregation not completed")
    
    return MemorySummary(
        cleanup_samples=aggregation_result.cleanup_samples,
        max_process_memory_mb=aggregation_result.max_process_memory_mb,
        avg_process_memory_mb=aggregation_result.avg_process_memory_mb,
        ever_exceeded_half_limit=aggregation_result.ever_exceeded_half_limit
    )

@app.get("/config", response_model=Config)
def get_config():
    return config_manager.load_config()

@app.put("/config", response_model=Config)
def update_config(config: Config):
    try:
        config_manager.save_config(config)
        return config
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid configuration: {str(e)}")