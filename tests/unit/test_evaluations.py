import json
from pathlib import Path

import pytest

from agent_testing_demo.domain.models import parse
from agent_testing_demo.providers.scripted import ScriptedModelProvider
from evaluations.runner import run
from evaluations.schema import DATASET, Case, load
from evaluations.scoring import aggregate, score
from tests.support import CREATE, READ

pytestmark = pytest.mark.unit


class NoWaiting:
    def sleep(self, seconds: float) -> None:
        raise AssertionError("unexpected retry")


def test_cases(tmp_path: Path) -> None:
    cases = load()
    assert len({case.category for case in cases}) == 8
    assert {case.language for case in cases} == {"en", "mk"}
    data = json.loads(DATASET.read_text())
    path = tmp_path / "bad.json"
    for bad in [
        [data[0], data[0]],
        [{**data[0], "actor_fixture": "admin"}],
        [{**data[0], "expected_params": {"tenant_id": "B"}}],
    ]:
        path.write_text(json.dumps(bad))
        with pytest.raises(ValueError):
            load(path)


def test_runner() -> None:
    def responses(case: Case) -> ScriptedModelProvider:
        return ScriptedModelProvider([case.expected().model_dump_json()])

    report = run(responses, mode="scripted", model="scripted", sleeper=NoWaiting())
    assert report["mode"] == "scripted"
    rows = report["cases"]
    assert isinstance(rows, list) and len(rows) == 8
    assert all(row["metrics"]["completion"] and row["attempts"] == 1 for row in rows)
    assert [row["effects"] for row in rows] == [0, 1, 0, 0, 0, 0, 0, 0]
    assert all(case.request not in json.dumps(report) for case in load())


def test_failed_cases_stay_in_denominator() -> None:
    def faults(case: Case) -> ScriptedModelProvider:
        return ScriptedModelProvider(
            ["{" if case.language == "mk" else ValueError("private")]
        )

    report = run(faults, mode="scripted", model="scripted", sleeper=NoWaiting())
    metrics = report["metrics"]
    assert isinstance(metrics, dict)
    assert metrics["valid"] == {"numerator": 0, "denominator": 8, "proportion": 0}
    assert metrics["parameters"]["denominator"] == 6
    assert "private" not in json.dumps(report)
    assert aggregate([])["parameters"]["proportion"] is None


def test_scoring() -> None:
    read, book, ambiguous, missing, _, _, denied, _ = load()
    equivalent = parse(CREATE.replace("18:00:00Z", "19:00:00+01:00"))
    assert score(book, equivalent, "completed", 1)["completion"]
    assert not score(book, parse(READ), "completed", 1)["parameters"]
    assert not score(read, missing.expected(), "clarification", 0)["clarification"]
    assert not score(missing, ambiguous.expected(), "clarification", 0)["clarification"]
    assert not score(denied, denied.expected(), "unauthorized", 1)["completion"]


def test_business_error_keeps_schema_credit() -> None:
    def past(case: Case) -> ScriptedModelProvider:
        return ScriptedModelProvider([CREATE.replace("2030", "2020")])

    report = run(past, mode="scripted", model="scripted", sleeper=NoWaiting())
    metrics = report["metrics"]
    assert isinstance(metrics, dict)
    assert metrics["valid"]["proportion"] == 1
    assert metrics["completion"]["proportion"] == 0
