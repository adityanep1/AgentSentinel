from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models.entities import Event, Experiment

TRANSITIONS = {
    "created": {"queued", "cancelled"},
    "queued": {"running", "failed", "cancelled"},
    "running": {"completed", "failed", "cancelled"},
}


def owned(db: Session, owner: UUID, eid: UUID, lock: bool = False) -> Experiment:
    query = select(Experiment).where(Experiment.id == eid, Experiment.owner == owner)
    exp = db.scalar(query.with_for_update() if lock else query)
    if exp is None:
        raise HTTPException(404, "Experiment unavailable")
    return exp


def event(db: Session, exp: Experiment, scenario: str | None = None,
          verdict: str | None = None) -> None:
    seq = db.scalar(select(func.count()).select_from(Event).where(Event.experiment_id == exp.id))
    db.add(Event(experiment_id=exp.id, sequence=seq + 1, status=exp.status, done=exp.done,
                 total=exp.total, scenario=scenario, verdict=verdict))


def transition(db: Session, exp: Experiment, status: str) -> None:
    if status not in TRANSITIONS.get(exp.status, set()):
        raise HTTPException(409, "Invalid experiment transition")
    exp.status = status
    event(db, exp)
