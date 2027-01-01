import os
from urllib.parse import quote

from celery import Celery

from backend.app.config import secret

password = quote(secret("SENTINEL_REDIS_PASSWORD"), safe="")
address = os.getenv("REDIS_ADDRESS", "127.0.0.1:56379")
app = Celery("sentinel", broker=f"redis://:{password}@{address}/0",
             include=["backend.workers.tasks"])
app.conf.update(
    task_default_queue=os.getenv("SENTINEL_QUEUE", "celery"),
    accept_content=["json"], task_serializer="json", task_ignore_result=True,
    task_acks_late=True, worker_prefetch_multiplier=1, worker_enable_remote_control=False,
    task_publish_retry=False, broker_connection_max_retries=3,
    broker_transport_options={"visibility_timeout": 120, "socket_connect_timeout": 2,
                              "socket_timeout": 3, "max_retries": 1},
)
