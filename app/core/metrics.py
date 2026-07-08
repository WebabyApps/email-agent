from prometheus_client import Counter, Gauge, Histogram, generate_latest
from starlette.responses import Response


emails_processed_total = Counter(
    "mail_agent_emails_processed_total",
    "Number of emails processed by the supervisor graph.",
    ["category"],
)
actions_created_total = Counter(
    "mail_agent_actions_created_total",
    "Number of human-in-the-loop actions proposed by agents.",
    ["action_type"],
)
tenant_users_gauge = Gauge(
    "mail_agent_tenant_users",
    "Number of active users per tenant loaded by the app.",
    ["tenant_id"],
)
agent_run_seconds = Histogram(
    "mail_agent_agent_run_seconds",
    "Supervisor graph run duration in seconds.",
)


def metrics_response() -> Response:
    return Response(generate_latest(), media_type="text/plain; version=0.0.4")
