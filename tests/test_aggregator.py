import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
import tempfile
from src.aggregator import LogAggregator

def test_basic_aggregation():
    test_data = [
        {
            "ts": "2025-12-03T20:18:38.096432+00:00",
            "level": "INFO",
            "msg": "batch_item",
            "url": "https://example.com",
            "label": "block",
            "confidence": 1.0,
            "model_ms": 100.0,
            "source": "fastpath"
        },
        {
            "ts": "2025-12-03T20:18:39.096432+00:00",
            "level": "INFO",
            "msg": "batch_item",
            "url": "https://example.com",
            "label": "block",
            "confidence": 1.0,
            "model_ms": 200.0,
            "source": "model"
        },
        {
            "ts": "2025-12-03T20:20:12.925538+00:00",
            "level": "INFO",
            "msg": "periodic_cleanup_completed",
            "process_memory_mb": 491.48,
            "limit_mb": 1000
        }
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.ndjson') as f:
        for item in test_data:
            f.write(json.dumps(item) + '\n')
        temp_path = f.name
    
    try:
        aggregator = LogAggregator()
        result = aggregator.process_file(temp_path)
        
        assert result.total_lines == 3
        assert result.total_classifications == 2
        assert result.count_by_label['block'] == 2
        assert result.count_by_source['fastpath'] == 1
        assert result.count_by_source['model'] == 1
        assert result.avg_model_ms == 150.0
        assert result.cleanup_samples == 1
        assert result.max_process_memory_mb == 491.48
        assert result.blocked_urls['https://example.com'] == 2
        
        print("✅ All tests passed!")
        
    finally:
        Path(temp_path).unlink()

if __name__ == "__main__":
    test_basic_aggregation()