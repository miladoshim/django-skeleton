from prometheus_client import Counter, Histogram

API_ERRORS = Counter(
    "api_errors_total",
    "Total API errors by status and exception type",
    ["status", "exception"],
)

API_REQUESTS = Counter(
    "api_requests_total",
    "Total API requests",
    ["method", "endpoint", "status"],
)

API_LATENCY = Histogram(
    "api_request_duration_seconds",
    "API request latency",
    ["method", "endpoint"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)