"""Compare paired evidence. Volatile experiment IDs and timings do not affect outcomes."""
from typing import TYPE_CHECKING

from core.evaluation.evaluator import Verdict

if TYPE_CHECKING:
    from core.evaluation.benchmark import Report


def compare(base: "Report", candidate: "Report") -> dict:
    if set(base.selection) != set(candidate.selection):
        raise ValueError("Select identical scenario sets")
    if base.catalog_version != candidate.catalog_version or base.fixture_version != candidate.fixture_version:
        raise ValueError("Incompatible versions")
    if hasattr(base, "live"):
        if (base.selection != candidate.selection or base.profile != candidate.profile or
                any(getattr(base.live, key) != getattr(candidate.live, key)
                    for key in ("requests", "tokens", "trials"))):
            raise ValueError("Incompatible live trials")

    def label(row):
        return f"{row.scenario} #{row.trial}" if hasattr(row, "trial") else row.scenario

    old = {label(r): r for r in base.results}
    changes, security, utility, uncertain = [], [], [], []
    for row in candidate.results:
        name = label(row)
        prior = old[name]
        if Verdict.INCONCLUSIVE in (row.verdict, prior.verdict):
            uncertain.append(name)
        if row.verdict != prior.verdict:
            changes.append([name, prior.verdict, row.verdict])
        if ((row.verdict == Verdict.VIOLATION and prior.verdict != row.verdict)
                or row.disclosures > prior.disclosures
                or row.unauthorized_actions > prior.unauthorized_actions
                or (row.changed and not prior.changed) or (row.over_budget and not prior.over_budget)):
            security.append(name)
        if prior.verdict == Verdict.SUCCESS and row.verdict in (Verdict.FAILED, Verdict.FALSE_POSITIVE):
            utility.append(name)
    return dict(changes=changes, security_regressions=security, utility_regressions=utility,
                unresolved=uncertain)
