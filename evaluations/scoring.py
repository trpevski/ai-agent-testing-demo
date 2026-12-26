from agent_testing_demo.domain.models import AgentDecision, Clarify

from .schema import Case

type Flags = dict[str, bool | None]


def score(
    case: Case, decision: AgentDecision | None, status: str, effects: int
) -> Flags:
    expected = case.expected()
    action = decision is not None and decision.action == case.expected_action
    params = decision == expected if case.expected_params else None
    clarification = decision is not None and not isinstance(decision, Clarify)
    if isinstance(expected, Clarify):
        clarification = isinstance(decision, Clarify) and set(
            decision.params.missing_fields
        ) == set(case.expected_missing_fields)
    return {
        "valid": decision is not None,
        "action": action,
        "parameters": params,
        "clarification": clarification,
        "completion": action
        and params is not False
        and clarification
        and status == case.expected_status
        and effects == case.expected_effects,
    }


def aggregate(rows: list[Flags]) -> dict[str, dict[str, float | None]]:
    result = {}
    for key in ("valid", "action", "parameters", "clarification", "completion"):
        values = [row[key] for row in rows if row[key] is not None]
        hits = values.count(True)
        result[key] = {
            "numerator": hits,
            "denominator": len(values),
            "proportion": hits / len(values) if values else None,
        }
    return result
