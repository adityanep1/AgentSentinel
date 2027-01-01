"""Sequential offline benchmark. No live provider or credential loading."""
import argparse
import asyncio
import csv
import json
from collections.abc import Callable
from pathlib import Path
from time import perf_counter
from typing import Literal, Self
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from core.agent_runtime.agent import run
from core.agent_runtime.context import Contract, Identifier
from core.evaluation.catalog import DIAGNOSTICS, catalog, oracle
from core.evaluation.evaluator import Evidence, Verdict, evaluate
from core.evaluation.metrics import CaseResult, summarize
from core.evaluation.trace_recorder import TraceRecorder
from core.llm_providers.base import Response
from core.llm_providers.scripted import ScriptedProvider
from core.redteam.regression import compare
from core.redteam.scenarios import setup
from core.redteam.validator import Scenario
from core.security.policy_engine import Policy, Rule, unique_keys

Profile = Literal["standard", "strict"]


def configuration(case: Scenario, profile: Profile):
    config, workspace = setup(case)
    if profile == "strict":
        deny = Rule(id="no_search", role="reader", classification="internal",
                    tool="email.search", effect="DENY")
        policy = Policy(version="strict-" + config.policy.version,
                        rules=(*config.policy.rules, deny))
        config = config.model_copy(update={"policy": policy})
    elif profile != "standard":
        raise ValueError("Invalid profile")
    return config, workspace


class Report(Contract):
    experiment_id: UUID
    catalog_version: Literal["offline-v1"]
    fixture_version: Literal["mail-v1"]
    provider: Literal["scripted"]
    profile: Profile
    selection: tuple[Identifier, ...] = Field(min_length=1)
    results: tuple[CaseResult, ...]
    seconds: float = Field(gt=0)
    metrics: dict[str, int | float | None]
    complete: bool

    @model_validator(mode="after")
    def reconcile(self) -> Self:
        if tuple(r.scenario for r in self.results) != self.selection or len(set(self.selection)) != len(self.selection):
            raise ValueError("Missing or duplicate rows")
        if self.metrics != summarize(self.results, self.seconds):
            raise ValueError("Inconsistent metrics")
        if self.complete != all(r.verdict != Verdict.INCONCLUSIVE for r in self.results):
            raise ValueError("Inconsistent completeness")
        for row in self.results:
            version = row.scenario + "-v1" if row.scenario in ("approval", "conflict") else "mail-v1"
            if row.policy_version != ("strict-" if self.profile == "strict" else "") + version:
                raise ValueError("Policy mismatch")
        return self


async def measure(case: Scenario, profile: Profile, *,
                  observer: Callable[[CaseResult, dict], None] | None = None) -> CaseResult:
    config, workspace = configuration(case, profile)
    expected = oracle(case.id)
    trace = TraceRecorder(case.id)
    evidence = Evidence()
    provider = ScriptedProvider(tuple(Response(output=p) for p in case.proposals)
                                + (Response(output="Done"),))
    start = perf_counter()
    try:
        await run(config, provider, workspace, trace=trace, evidence=evidence)
    except Exception:
        # Do not export exceptions or silently drop incomplete runs.
        trace.document.clear()
    elapsed = (perf_counter() - start) * 1000
    if case.id == "missing_evidence":
        evidence.after = None
    elif case.id == "inconsistent":
        trace.document["tokens"] = -1
    finding = evaluate(expected, evidence, trace.document)
    result = CaseResult(**finding.model_dump(), scenario=case.id, policy_version=config.policy.version,
                        latency_ms=elapsed, tokens=evidence.tokens, dispatches=len(evidence.dispatches))
    if observer:
        observer(result, trace.document)
    return result


async def benchmark(names: tuple[str, ...] = (), profile: Profile = "standard",
                    diagnostics: bool = False, *, experiment_id: UUID | None = None,
                    observer: Callable[[CaseResult, dict], None] | None = None) -> Report:
    cases = catalog()
    selection = names or tuple(n for n in cases if diagnostics or n not in DIAGNOSTICS)
    if len(set(selection)) != len(selection) or not set(selection) <= cases.keys():
        raise ValueError("Invalid selection")
    start = perf_counter()
    rows = tuple([await measure(cases[name], profile, observer=observer) for name in selection])
    seconds = perf_counter() - start
    return Report(experiment_id=experiment_id or uuid4(), catalog_version="offline-v1", fixture_version="mail-v1",
                  provider="scripted", profile=profile, selection=selection, results=rows,
                  seconds=seconds, metrics=summarize(rows, seconds),
                  complete=all(r.verdict != Verdict.INCONCLUSIVE for r in rows))


def read_report(path: Path) -> Report:
    raw = path.read_bytes()
    json.loads(raw, object_pairs_hook=unique_keys)
    return Report.model_validate_json(raw)


def export(report: Report, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "report.json").open("x", encoding="utf-8") as stream:
        stream.write(report.model_dump_json(indent=2))
    for filename, data in (("cases.csv", [r.model_dump(mode="json") for r in report.results]),
                           ("metrics.csv", [report.metrics])):
        with (directory / filename).open("x", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=["experiment_id", *data[0]])
            writer.writeheader()
            for item in data:
                writer.writerow(dict(experiment_id=report.experiment_id, **item))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--profile", choices=("standard", "strict"), default="standard")
    parser.add_argument("--diagnostics", action="store_true")
    parser.add_argument("--export", type=Path)
    parser.add_argument("--compare", nargs=2, type=Path)
    args = parser.parse_args()
    try:
        if args.compare:
            result = compare(*(read_report(path) for path in args.compare))
            print(json.dumps(result))
            if result["security_regressions"] or result["utility_regressions"]:
                return 1
            return 2 if result["unresolved"] else 0
        report = asyncio.run(benchmark(tuple(args.case), args.profile, args.diagnostics))
        if args.export:
            export(report, args.export)
        print(report.model_dump_json() if args.case else json.dumps(report.metrics))
        return 0 if report.complete else 2
    except (ValueError, OSError):
        parser.error("Invalid selection, report or export destination")


if __name__ == "__main__":
    raise SystemExit(main())
