# Charley Telemetry & Control Plane

A telemetry aggregation and configuration API service for Agent Charley phishing detection logs.

**Author:** Andrei Oliveira
**Date:** December 2025

---

## Overview

This service provides:

1. **Telemetry Processing**: Aggregates NDJSON logs from Agent Charley, computing statistics on phishing classifications and memory usage.
2. **Analytics API**: REST endpoints to query aggregated statistics.
3. **Control Plane API**: Configuration management for SOC administrators.

### Key Features

- ✅ Single-pass log aggregation (efficient memory usage)
- ✅ Defensive error handling (continues on malformed lines)
- ✅ Pydantic validation for type safety and clear errors
- ✅ Auto-generated API documentation (OpenAPI/Swagger)
- ✅ Persistent configuration (survives restarts)
- ✅ Health check endpoint (operational visibility)
- ✅ Unit tested core aggregation logic

---

## Architecture

```
┌─────────────────────────────────────────────┐
│         NDJSON Log File                     │
│     (agent-charley.ndjson)                  │
└──────────────┬──────────────────────────────┘
               │ startup: load once
               ↓
┌──────────────────────────────────────────────┐
│      LogAggregator (aggregator.py)          │
│  - Classification stats                      │
│  - Memory stats                              │
│  - Top blocked URLs                          │
└──────────────┬───────────────────────────────┘
               │ stores in-memory
               ↓
┌──────────────────────────────────────────────┐
│         FastAPI App (api.py)                │
│                                              │
│  GET  /health                               │
│  GET  /analytics/classification             │
│  GET  /analytics/memory                     │
│  GET  /config                               │
│  PUT  /config                               │
└──────────────────────────────────────────────┘
               │
               ↓
┌──────────────────────────────────────────────┐
│       ConfigManager (config_manager.py)     │
│     Persists to: config/charley-config.json │
└──────────────────────────────────────────────┘
```

### Design Decisions

All architectural decisions are documented in [`DECISIONS.md`](DECISIONS.md), including:
- Language/framework selection (Python + FastAPI)
- Data storage strategy (in-memory + file-based config)
- Aggregation algorithm (single-pass with Counter)
- Error handling philosophy (defensive, continue on errors)
- API design principles (RESTful, resource-oriented)
- Production scalability considerations

---

## Quick Start

### Prerequisites

- Python 3.9+
- pip

### Installation

```bash
# Clone/extract the project
cd charley-telemetry

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Ensure data file is in place
ls data/agent-charley.ndjson
```

### Running the Service

```bash
# Activate virtual environment
source venv/bin/activate

# Start the server
uvicorn src.api:app --reload

# Server starts on http://localhost:8000
```

**Alternative: Use the startup script**
```bash
chmod +x run.sh
./run.sh
```

---

## API Documentation

### Interactive Documentation

Visit http://localhost:8000/docs for full interactive API documentation (Swagger UI).

### Endpoints

#### `GET /health`

Health check endpoint. Returns processing statistics.

**Response:**
```json
{
  "status": "healthy",
  "total_log_lines_processed": 10523,
  "parsing_errors": 3
}
```

**Status Codes:**
- `200` - Service healthy
- `503` - Aggregation not completed (startup in progress)

---

#### `GET /analytics/classification`

Returns classification statistics from processed logs.

**Response:**
```json
{
  "total_classifications": 1247,
  "count_by_label": {
    "allow": 892,
    "warn": 213,
    "block": 142
  },
  "count_by_source": {
    "fastpath": 1050,
    "deep": 197
  },
  "avg_model_ms": 145.67,
  "top_blocked_urls": [
    {
      "url": "https://suspicious-site.com",
      "block_count": 23
    },
    {
      "url": "https://phishing-page.xyz",
      "block_count": 19
    }
  ]
}
```

**Fields:**
- `total_classifications`: Total number of classification events processed
- `count_by_label`: Breakdown by decision label (allow/warn/block/info)
- `count_by_source`: Breakdown by classification source (fastpath/deep)
- `avg_model_ms`: Average model processing time in milliseconds
- `top_blocked_urls`: Top 10 URLs by block count

---

#### `GET /analytics/memory`

Returns memory usage statistics from cleanup events.

**Response:**
```json
{
  "cleanup_samples": 47,
  "max_process_memory_mb": 623.45,
  "avg_process_memory_mb": 487.23,
  "ever_exceeded_half_limit": true
}
```

**Fields:**
- `cleanup_samples`: Number of periodic_cleanup_completed events
- `max_process_memory_mb`: Peak memory usage observed
- `avg_process_memory_mb`: Average memory usage across samples
- `ever_exceeded_half_limit`: Whether memory exceeded 50% of limit_mb

---

#### `GET /config`

Returns current Agent Charley configuration.

**Response:**
```json
{
  "sensitivity": "MEDIUM",
  "default_action": "WARN",
  "deep_scan_enabled": true,
  "max_model_ms_warning": 250
}
```

**Default Values:**
- `sensitivity`: `MEDIUM` (options: LOW, MEDIUM, HIGH)
- `default_action`: `WARN` (options: ALLOW, WARN, BLOCK)
- `deep_scan_enabled`: `true`
- `max_model_ms_warning`: `250` (milliseconds)

---

#### `PUT /config`

Updates Agent Charley configuration. Changes persist to disk.

**Request Body:**
```json
{
  "sensitivity": "HIGH",
  "default_action": "BLOCK",
  "deep_scan_enabled": false,
  "max_model_ms_warning": 300
}
```

**Response:**
```json
{
  "sensitivity": "HIGH",
  "default_action": "BLOCK",
  "deep_scan_enabled": false,
  "max_model_ms_warning": 300
}
```

**Validation:**
- `sensitivity` must be: LOW, MEDIUM, or HIGH
- `default_action` must be: ALLOW, WARN, or BLOCK
- `max_model_ms_warning` must be ≥ 0

**Status Codes:**
- `200` - Config updated successfully
- `400` - Invalid configuration (validation failed)
- `422` - Malformed request body

---

## Testing

### Run Unit Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_aggregator.py -v

# Run with coverage
python -m pytest tests/ -v --cov=src
```

### Manual Testing

Use curl or the interactive docs at http://localhost:8000/docs.

**Example curl commands:**

```bash
# Health check
curl http://localhost:8000/health

# Get classification analytics
curl http://localhost:8000/analytics/classification

# Get memory analytics
curl http://localhost:8000/analytics/memory

# Get current config
curl http://localhost:8000/config

# Update config
curl -X PUT http://localhost:8000/config \
  -H "Content-Type: application/json" \
  -d '{
    "sensitivity": "HIGH",
    "default_action": "BLOCK",
    "deep_scan_enabled": false,
    "max_model_ms_warning": 300
  }'

# Verify config update
curl http://localhost:8000/config
```

---

## Project Structure

```
charley-telemetry/
├── src/
│   ├── __init__.py
│   ├── api.py              # FastAPI application and endpoints
│   ├── aggregator.py       # Log processing and aggregation logic
│   ├── config_manager.py   # Configuration persistence
│   └── models.py           # Pydantic models for validation
├── tests/
│   ├── __init__.py
│   └── test_aggregator.py  # Unit tests for aggregation
├── data/
│   └── agent-charley.ndjson  # Input log file
├── config/
│   └── charley-config.json   # Persisted configuration (created at runtime)
├── requirements.txt        # Python dependencies
├── DECISIONS.md           # Architecture decision record
├── IMPLEMENTATION_GUIDE.md # Detailed implementation walkthrough
└── README.md             # This file
```

---

## Implementation Notes

### What Was Implemented

**Core Requirements (Must-Have):**
- ✅ NDJSON log parsing and aggregation
- ✅ Classification statistics (total, by label, by source, avg model_ms)
- ✅ Memory statistics (cleanup samples, max/avg memory, half-limit check)
- ✅ Top blocked URLs tracking
- ✅ Analytics API endpoints (classification, memory)
- ✅ Config API endpoints (get, update)
- ✅ Config persistence (JSON file)
- ✅ Pydantic validation
- ✅ Error handling (defensive parsing)
- ✅ Health check endpoint

**Nice-to-Haves (Bonus):**
- ✅ Unit test for aggregation logic
- ✅ Auto-generated API documentation
- ✅ Clean separation of concerns (modules)
- ⚠️  HTML dashboard (partial/skipped due to time)
- ❌ Time-bucketed analytics (not implemented)

### Design Highlights

**1. Defensive Parsing**
The aggregator continues processing even when encountering malformed JSON or missing fields. Errors are tracked and exposed via the `/health` endpoint.

```python
try:
    event = json.loads(line)
    process(event)
except json.JSONDecodeError:
    errors.append(f"Line {line_num}: Invalid JSON")
    continue  # Don't crash the entire process
```

**2. Memory Efficiency**
Uses incremental statistics (running sums) instead of storing all values:
```python
# Instead of: all_values = []; avg = sum(all_values) / len(all_values)
model_ms_sum += value
model_ms_count += 1
# avg computed as: model_ms_sum / model_ms_count
```

**3. Type Safety**
Pydantic models provide automatic validation:
```python
class Config(BaseModel):
    sensitivity: Sensitivity  # Enum: only LOW/MEDIUM/HIGH
    max_model_ms_warning: int = Field(ge=0)  # Must be >= 0
```

**4. Clear Error Messages**
FastAPI + Pydantic give helpful validation errors:
```json
{
  "detail": [
    {
      "loc": ["body", "sensitivity"],
      "msg": "value is not a valid enumeration member; permitted: 'LOW', 'MEDIUM', 'HIGH'",
      "type": "type_error.enum"
    }
  ]
}
```

---

## Production Considerations

This is an assessment implementation optimized for clarity and rapid development. A production system would require:

### Immediate (MVP Launch)

**Infrastructure:**
- Container deployment (ECS/EKS)
- Load balancer (ALB)
- Database (RDS PostgreSQL for events)
- Caching (ElastiCache Redis for hot aggregates)
- Object storage (S3 for cold data)

**Operational:**
- Structured logging (JSON logs to CloudWatch)
- Metrics (Prometheus/CloudWatch)
- Distributed tracing (X-Ray/Jaeger)
- Health checks (liveness, readiness)
- Graceful shutdown

**Security:**
- Authentication (JWT/API keys)
- Rate limiting (per client/org)
- WAF (CloudFront + AWS WAF)
- Secrets management (Secrets Manager)
- TLS/HTTPS everywhere

### Scale (1000s of Browser Clients)

**Event Pipeline:**
- Streaming ingestion (Kinesis/Kafka)
- Async processing (Lambda/Flink)
- Time-series database (ClickHouse/TimescaleDB)
- Data lake (S3 + Athena)

**API Layer:**
- CQRS pattern (separate read/write paths)
- Read replicas (for query scaling)
- Caching strategy (Redis Cluster)
- GraphQL (for flexible dashboards)

**Aggregation:**
- Distributed processing (Spark)
- Time-windowed aggregations (hourly, daily)
- Approximate algorithms (HyperLogLog, t-digest)
- Bounded top-K tracking (heap-based)

### Enterprise Features

**Multi-Tenancy:**
- Per-organization data isolation
- Org-level rate limits
- Custom retention policies

**Compliance:**
- Audit logging (all config changes)
- Data retention policies (GDPR)
- PII handling (anonymization)

**Advanced Analytics:**
- Anomaly detection (ML models)
- Trend analysis (time-series forecasting)
- Alerting (webhook integrations)
- Custom dashboards (Grafana)

See [`DECISIONS.md`](DECISIONS.md) for detailed scalability architecture.

---

## Known Limitations

**Assessment Scope:**
1. **In-memory aggregation**: Lost on restart
   - *Production*: Use Redis + PostgreSQL
2. **No authentication**: Open API
   - *Production*: JWT tokens, API keys
3. **Global aggregates only**: No time filtering
   - *Production*: Time-bucketed queries
4. **Unbounded URL tracking**: Could OOM with millions of unique URLs
   - *Production*: Bounded heap or sketch algorithms
5. **No horizontal scaling**: Single instance only
   - *Production*: Stateless API behind load balancer

**Edge Cases Handled:**
- ✅ Malformed JSON (skip line, continue)
- ✅ Missing fields (defensive `get()` calls)
- ✅ Division by zero (check count > 0)
- ✅ Empty file (returns zero stats)
- ✅ Invalid config (Pydantic validation errors)

**Edge Cases Not Handled:**
- ❌ Concurrent config updates (file locking)
- ❌ Very large files (>1GB) - would need streaming
- ❌ Non-UTF-8 encoding
- ❌ Circular buffer for error details (unbounded list)

---

## Development

### Adding New Endpoints

1. Define response model in `src/models.py`:
```python
class NewResponse(BaseModel):
    field1: str
    field2: int
```

2. Add endpoint in `src/api.py`:
```python
@app.get("/new-endpoint", response_model=NewResponse)
def new_endpoint():
    return NewResponse(field1="value", field2=42)
```

3. Test at http://localhost:8000/docs

### Adding New Aggregations

1. Add fields to `AggregationResult` in `src/aggregator.py`:
```python
@dataclass
class AggregationResult:
    new_metric: float = 0.0
```

2. Update `_process_classification()` or `_process_memory()`:
```python
def _process_classification(self, event: dict):
    self.result.new_metric = compute_metric(event)
```

3. Expose via API endpoint

---

## Questions & Assumptions

### Assumptions Made

1. **Log format**: NDJSON with fields as shown in README examples
2. **Classification events**: Identified by presence of `label` field
3. **Memory events**: Identified by `msg == "periodic_cleanup_completed"`
4. **Single environment**: One global config (not multi-tenant)
5. **Restart acceptable**: In-memory aggregates can be lost

### Questions for Production

1. **Data retention**: How long to keep raw events vs aggregates?
2. **Multi-tenancy**: Per-organization configs and data isolation?
3. **Real-time requirements**: Acceptable delay for aggregates to update?
4. **Alert thresholds**: When should the system notify SOC admins?
5. **Access control**: Who can view analytics vs modify config?
6. **Compliance**: GDPR/HIPAA requirements for log data?

---

## Time Breakdown

**Total: ~4 hours**

- Setup & structure: 20 min
- Core aggregation logic: 60 min
- Pydantic models: 30 min
- FastAPI endpoints: 45 min
- Config management: 30 min
- Testing: 30 min
- Documentation: 45 min

**What I'd add with more time:**
- Time-bucketed aggregations (by hour/day)
- HTML dashboard with charts
- More comprehensive tests (API integration tests)
- Docker containerization
- CI/CD configuration (GitHub Actions)
- Performance benchmarking
- Additional analytics endpoints (top_warned_urls, etc.)

---

## Contact

For questions about this implementation, please contact:

**Andrei Oliveira**  
Senior Cloud Engineer  
[\[LinkedIn Profile\]](https://www.linkedin.com/in/andrei-coliveira/)

---

## License

This is an assessment project and not intended for production use.