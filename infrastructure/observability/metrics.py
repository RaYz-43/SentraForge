from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

SIMULATION_COUNTER = Counter(
    "sentraforge_simulations_total",
    "Total simulation runs",
)

POLICY_BLOCK_COUNTER = Counter(
    "sentraforge_policy_blocks_total",
    "Total policy-blocked automated actions",
)

SIMULATION_LATENCY = Histogram(
    "sentraforge_simulation_latency_seconds",
    "Simulation processing latency",
)


def prometheus_metrics_response() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
