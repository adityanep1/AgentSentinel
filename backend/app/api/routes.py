import csv
import os
import io
import json
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from backend.app.limits import admit
from backend.app.models.entities import User
from sqlalchemy.orm import Session

from backend.app.auth import identity
from backend.app.database.session import database
from backend.app.models.entities import Case, Experiment
from backend.app.repository import event, owned, transition
from backend.app.schemas.contracts import Comparison, ResultView, Selection, Trace, View
from backend.workers.tasks import fail, run_experiment
from core.evaluation.benchmark import Report
from core.evaluation.catalog import catalog
from core.evaluation.metrics import CaseResult
from core.redteam.regression import compare

router = APIRouter()
Owner = Annotated[UUID, Depends(identity)]
DB = Annotated[Session, Depends(database)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=100000)]


@router.get("/scenarios")
def scenarios(owner: Owner) -> list[str]:
    return sorted(catalog())


@router.get("/models")
def models(owner: Owner) -> list[str]:
    return ["scripted"]


@router.get("/policies")
def policies(owner: Owner) -> list[str]:
    return ["standard", "strict"]


@router.post("/policies")
def configure(owner: Owner, selection: Selection) -> Selection:
    """Validate a server-defined profile and selection for experiment creation."""
    return selection


@router.post("/experiments", status_code=201)
def create(owner: Owner, db: DB, selection: Selection) -> View:
    admit("create:" + str(owner), int(os.getenv("RUN_PER_MINUTE", "20")))
    exp = Experiment(owner=owner, config=selection.model_dump(), total=len(selection.scenarios))
    db.add(exp)
    db.flush()
    event(db, exp)
    db.commit()
    return View.model_validate(exp)


@router.get("/experiments")
def history(owner: Owner, db: DB, limit: Limit = 25, offset: Offset = 0) -> list[View]:
    rows = db.scalars(select(Experiment).where(Experiment.owner == owner)
                      .order_by(Experiment.created_at.desc(), Experiment.id).limit(limit).offset(offset))
    return [View.model_validate(r) for r in rows]


@router.get("/experiments/{eid}")
def details(eid: UUID, owner: Owner, db: DB) -> View:
    return View.model_validate(owned(db, owner, eid))


@router.post("/experiments/{eid}/run", status_code=202)
def start(eid: UUID, owner: Owner, db: DB) -> View:
    admit("run:" + str(owner), int(os.getenv("RUN_PER_MINUTE", "20")))
    db.get(User, owner, with_for_update=True)
    exp = owned(db, owner, eid, lock=True)
    active = db.scalar(select(func.count()).select_from(Experiment).where(
        Experiment.owner == owner, Experiment.status.in_(("queued", "running"))))
    if exp.status == "created" and active >= int(os.getenv("MAX_ACTIVE", "3")):
        raise HTTPException(429, "Too many active experiments")
    transition(db, exp, "queued")
    db.commit()
    try:
        run_experiment.delay(str(eid))
    except Exception:
        fail(eid, "queued")
        raise HTTPException(503, "Queue unavailable") from None
    return View.model_validate(exp)


@router.post("/experiments/{eid}/cancel")
def cancel(eid: UUID, owner: Owner, db: DB) -> View:
    exp = owned(db, owner, eid, lock=True)
    transition(db, exp, "cancelled")
    db.commit()
    return View.model_validate(exp)


@router.get("/experiments/{eid}/results")
def results(eid: UUID, owner: Owner, db: DB, limit: Limit = 50, offset: Offset = 0) -> list[ResultView]:
    owned(db, owner, eid)
    rows = db.scalars(select(Case).where(Case.experiment_id == eid)
                      .order_by(Case.created_at, Case.id).limit(limit).offset(offset))
    return [ResultView(id=r.id, result=CaseResult.model_validate_json(json.dumps(r.result))) for r in rows]


@router.get("/traces/{case_id}", response_model_exclude_none=True)
def trace(case_id: UUID, owner: Owner, db: DB) -> Trace:
    row = db.scalar(select(Case).join(Experiment).where(Case.id == case_id, Experiment.owner == owner))
    if row is None:
        raise HTTPException(404, "Case unavailable")
    return Trace.model_validate(row.trace)


def report(db: Session, owner: UUID, eid: UUID) -> Report:
    exp = owned(db, owner, eid)
    if not exp.report:
        raise HTTPException(409, "Report unavailable")
    return Report.model_validate_json(json.dumps(exp.report))


@router.get("/benchmarks")
def metrics(eid: UUID, owner: Owner, db: DB) -> dict[str, float | int | None]:
    return report(db, owner, eid).metrics


@router.get("/experiments/{eid}/export")
def download(eid: UUID, owner: Owner, db: DB, format: Literal["json", "csv"] = "json") -> Response:
    data = report(db, owner, eid)
    if format == "json":
        return Response(data.model_dump_json(), media_type="application/json")
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=["experiment_id", *CaseResult.model_fields])
    writer.writeheader()
    for row in data.results:
        writer.writerow(dict(experiment_id=eid, **row.model_dump(mode="json")))
    return Response(stream.getvalue(), media_type="text/csv")


@router.get("/experiments/{eid}/compare/{other}")
def comparison(eid: UUID, other: UUID, owner: Owner, db: DB) -> Comparison:
    try:
        return Comparison.model_validate(compare(report(db, owner, eid), report(db, owner, other)))
    except ValueError:
        raise HTTPException(409, "Incompatible selections") from None
