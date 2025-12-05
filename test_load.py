from src.aggregator import LogAggregator

print("Loading and aggregating data...")
aggregator = LogAggregator()
result = aggregator.process_file("data/agent-charley.ndjson")

print(f"\n=== PARSING STATS ===")
print(f"Total lines: {result.total_lines}")
print(f"Parsing errors: {result.parsing_errors}")

print(f"\n=== CLASSIFICATION STATS ===")
print(f"Total classifications: {result.total_classifications}")
print(f"By label: {dict(result.count_by_label)}")
print(f"By source: {dict(result.count_by_source)}")
print(f"Avg model_ms: {result.avg_model_ms:.2f}")

print(f"\n=== TOP BLOCKED URLs ===")
for url, count in result.blocked_urls.most_common(5):
    print(f"  {url}: {count}")

print(f"\n=== TOP WARNED URLs ===")
for url, count in result.warned_urls.most_common(5):
    print(f"  {url}: {count}")

print(f"\n=== MEMORY STATS ===")
print(f"Cleanup samples: {result.cleanup_samples}")
print(f"Max memory: {result.max_process_memory_mb:.2f} MB")
print(f"Avg memory: {result.avg_process_memory_mb:.2f} MB")
print(f"Exceeded half limit: {result.ever_exceeded_half_limit}")

print("\n✅ Aggregation successful!")