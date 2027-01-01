import time
from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Response, Request
from backend.app.auth import digest
from backend.app.models.entities import Token
from sqlalchemy import func
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from backend.app.api.routes import DB, Owner
from backend.app.database.session import Session
from backend.app.models.entities import Event, Experiment
from backend.app.repository import owned
from backend.app.schemas.contracts import Progress

router = APIRouter()
TERMINAL = {"completed", "failed", "cancelled"}


def replay(eid: UUID, owner: UUID, cursor: int, token: str) -> Iterator[str]:
    # Bound subscription lifetime and release connections between polls.
    deadline = time.monotonic() + 60
    heartbeat = time.monotonic()
    while time.monotonic() < deadline:
        with Session() as db:
            if not db.scalar(select(Token.id).where(Token.digest == token,
                             Token.user_id == owner, Token.expires > func.now())):
                return
            terminal = db.scalar(select(Experiment.status).where(
                Experiment.id == eid, Experiment.owner == owner)) in TERMINAL
            rows = db.scalars(select(Event).join(Experiment).where(
                Experiment.owner == owner, Event.experiment_id == eid,
                Event.sequence > cursor).order_by(Event.sequence)).all()
        for row in rows:
            cursor = row.sequence
            data = Progress.model_validate(row).model_dump_json()
            yield f"id: {cursor}\nevent: {row.status}\ndata: {data}\n\n"
            if row.status in TERMINAL:
                return
        if terminal and not rows:
            return
        if time.monotonic() >= heartbeat:
            yield ": heartbeat\n\n"
            heartbeat = time.monotonic() + 10
        time.sleep(0.25)


@router.get("/experiments/{eid}/stream", responses={200: {"content": {"text/event-stream": {}}}})
def stream(eid: UUID, owner: Owner, db: DB, request: Request,
           last_event_id: Annotated[int, Header(ge=0, le=100000)] = 0) -> Response:
    owned(db, owner, eid)
    db.close()
    token = digest(request.headers["authorization"].split(maxsplit=1)[1])
    return StreamingResponse(replay(eid, owner, last_event_id, token), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
