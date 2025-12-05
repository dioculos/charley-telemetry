import json
from collections import defaultdict, Counter
from typing import Optional
from dataclasses import dataclass, field

@dataclass
class AggregationResult:
    total_classifications: int = 0
    count_by_label: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    count_by_source: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    model_ms_sum: float = 0.0
    model_ms_count: int = 0
    blocked_urls: Counter = field(default_factory=Counter)
    warned_urls: Counter = field(default_factory=Counter)
    
    cleanup_samples: int = 0
    memory_samples: list[float] = field(default_factory=list)
    limit_samples: list[float] = field(default_factory=list)
    
    total_lines: int = 0
    parsing_errors: int = 0
    error_details: list[str] = field(default_factory=list)
    
    @property
    def avg_model_ms(self) -> float:
        if self.model_ms_count == 0:
            return 0.0
        return self.model_ms_sum / self.model_ms_count
    
    @property
    def max_process_memory_mb(self) -> float:
        return max(self.memory_samples) if self.memory_samples else 0.0
    
    @property
    def avg_process_memory_mb(self) -> float:
        if not self.memory_samples:
            return 0.0
        return sum(self.memory_samples) / len(self.memory_samples)
    
    @property
    def ever_exceeded_half_limit(self) -> bool:
        for memory, limit in zip(self.memory_samples, self.limit_samples):
            if limit > 0 and memory > (limit * 0.5):
                return True
        return False


class LogAggregator:
    
    def __init__(self):
        self.result = AggregationResult()
    
    def process_file(self, filepath: str) -> AggregationResult:
        with open(filepath, 'r') as f:
            for line_num, line in enumerate(f, start=1):
                self.result.total_lines += 1
                
                try:
                    event = json.loads(line.strip())
                    
                    if self._is_classification_event(event):
                        self._process_classification(event)
                    elif self._is_memory_event(event):
                        self._process_memory(event)
                        
                except json.JSONDecodeError as e:
                    self.result.parsing_errors += 1
                    error_msg = f"Line {line_num}: Invalid JSON - {str(e)}"
                    self.result.error_details.append(error_msg)
                    continue
                except Exception as e:
                    self.result.parsing_errors += 1
                    error_msg = f"Line {line_num}: Unexpected error - {str(e)}"
                    self.result.error_details.append(error_msg)
                    continue
        
        return self.result
    
    def _is_classification_event(self, event: dict) -> bool:
        return 'label' in event
    
    def _is_memory_event(self, event: dict) -> bool:
        return event.get('msg') == 'periodic_cleanup_completed'
    
    def _process_classification(self, event: dict):
        self.result.total_classifications += 1
        
        label = event.get('label')
        if label:
            self.result.count_by_label[label] += 1
            
            url = event.get('url')
            if url:
                if label == 'block':
                    self.result.blocked_urls[url] += 1
                elif label == 'warn':
                    self.result.warned_urls[url] += 1
        
        source = event.get('source')
        if source:
            self.result.count_by_source[source] += 1
        
        model_ms = event.get('model_ms')
        if model_ms is not None:
            try:
                ms_value = float(model_ms)
                self.result.model_ms_sum += ms_value
                self.result.model_ms_count += 1
            except (ValueError, TypeError):
                pass
    
    def _process_memory(self, event: dict):
        self.result.cleanup_samples += 1
        
        process_memory = event.get('process_memory_mb')
        if process_memory is not None:
            try:
                self.result.memory_samples.append(float(process_memory))
            except (ValueError, TypeError):
                pass
        
        limit = event.get('limit_mb')
        if limit is not None:
            try:
                self.result.limit_samples.append(float(limit))
            except (ValueError, TypeError):
                pass