import asyncio
from core.evaluation.live import benchmark_live, LiveCase
from core.llm_providers.live import adapter, authorize_plan, Cancelled
from uuid import UUID

from backend.app.database.session import Session
from backend.app.models.entities import Case, Experiment
from backend.app.repository import event, transition
from backend.app.schemas.contracts import Selection, Trace
from core.evaluation.metrics import CaseResult
from core.evaluation.benchmark import benchmark
from backend.app.telemetry import log


class Stopped(Exception):
    pass


def execute(eid: UUID) -> None:
    with Session.begin() as db:
        exp = db.get(Experiment, eid, with_for_update=True)
        if not exp or exp.status != "queued":
            return
        transition(db, exp, "running")
        owner = exp.owner
        config = Selection.model_validate(exp.config)

    def save(result: CaseResult, trace: dict) -> None:
        document = Trace.model_validate(trace).model_dump(mode="json", exclude_none=True)
        with Session.begin() as db:
            exp = db.get(Experiment, eid, with_for_update=True)
            if exp.status != "running":
                raise Stopped
            name = f"{result.trial}:{result.scenario}" if isinstance(result, LiveCase) else result.scenario
            db.add(Case(experiment_id=eid, scenario=name,
                        result=result.model_dump(mode="json"), trace=document))
            exp.done += 1
            event(db, exp, name, result.verdict.value)

    def checkpoint(requests: int, tokens: int) -> None:
        with Session.begin() as db:
            exp = db.get(Experiment, eid, with_for_update=True)
            if exp.status != "completed":
                exp.report = {"partial": {"requests": requests, "reported_tokens": tokens}}
            if exp.status != "running":
                return
            authorize_plan(owner, config.live, eid)

    def active() -> bool:
        authorize_plan(owner, config.live, eid)
        with Session() as db:
            return db.get(Experiment, eid).status == "running"

    try:
        if config.live:
            if not active():
                return
            report = asyncio.run(benchmark_live(config.live, tuple(config.scenarios), config.profile,
                                                eid, adapter(config.live), active, save, checkpoint))
        else:
            report = asyncio.run(benchmark(tuple(config.scenarios), config.profile,
                                       experiment_id=eid, observer=save))
        with Session.begin() as db:
            exp = db.get(Experiment, eid, with_for_update=True)
            if exp.status == "running":
                exp.report = report.model_dump(mode="json")
                transition(db, exp, "completed")
    except (Stopped, Cancelled):
        return
    except Exception:
        log("worker", "execution_failed", "ERROR", experiment_id=str(eid))
        with Session.begin() as db:
            exp = db.get(Experiment, eid, with_for_update=True)
            if exp.status == "running":
                transition(db, exp, "failed")
