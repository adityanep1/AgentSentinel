from datetime import timedelta
import os
from pathlib import Path
from redis import Redis, RedisError
from backend.app.telemetry import log
from uuid import UUID

from celery.signals import worker_ready
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from backend.app.database.session import Session
from backend.app.models.entities import Event, Experiment
from backend.app.repository import transition
from backend.app.services.experiments import execute
from backend.workers.celery_app import app


def fail(eid: UUID, expected: str) -> None:
    with Session.begin() as db:
        exp = db.get(Experiment, eid, with_for_update=True)
        if exp and exp.status == expected:
            transition(db, exp, "failed")


@app.task(bind=True, max_retries=2)
def run_experiment(self, identifier: str) -> None:
    eid = UUID(identifier)
    log("worker", "delivery", experiment_id=str(eid))
    try:
        execute(eid)
    except OperationalError:
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=2 ** self.request.retries) from None
        fail(eid, "queued")
    except Exception:
        fail(eid, "queued")


def pulse() -> None:
    try:
        with Redis.from_url(app.conf.broker_url, socket_connect_timeout=1, socket_timeout=1) as broker:
            broker.set("lab:heartbeat", "1", ex=40)
        if os.name == "posix":
            Path("/tmp/worker").touch()
    except RedisError:
        log("worker", "heartbeat_failed", "WARNING")


def recover() -> None:
    """Expire abandoned claims without replaying partially persisted cases."""
    latest = select(func.max(Event.created_at)).where(
        Event.experiment_id == Experiment.id).scalar_subquery()
    try:
        with Session.begin() as db:
            stale = select(Experiment).where(
                Experiment.status.in_(("queued", "running")),
                latest < func.now() - timedelta(seconds=max(10, int(os.getenv("STALE_SECONDS", "300"))))
            ).limit(100).with_for_update(skip_locked=True)
            for exp in db.scalars(stale):
                transition(db, exp, "failed")
                log("worker", "stale_claim", "WARNING", experiment_id=str(exp.id))
    except SQLAlchemyError:
        return  # Retry on the next timer tick.


@worker_ready.connect
def schedule_recovery(sender, **kwargs) -> None:
    pulse()
    sender.timer.call_repeatedly(10, pulse)
    sender.timer.call_repeatedly(10, recover)
