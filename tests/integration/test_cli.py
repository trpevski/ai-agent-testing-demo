import pytest

from agent_testing_demo.cli import main

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    ("name", "expected", "count", "changes"),
    [
        ("successful_lookup", "completed", 1, 0),
        ("unauthorized_tool", "unauthorized", 0, 0),
        ("invalid_output", "invalid_output", 0, 0),
        ("retry_success", "completed", 2, 0),
        ("retry_failure", "retry_limit_exceeded", 3, 0),
        ("approval_workflow", "completed", 1, 1),
        ("duplicate_protection", "completed", 2, 1),
    ],
)
def test_demo(
    name: str,
    expected: str,
    count: int,
    changes: int,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main([name]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[-1].startswith(expected)
    assert f"tools={count}" in lines[-1] and f"changes={changes}" in lines[-1]
    if name == "approval_workflow":
        assert "pending_approval" in lines[0] and "tools=0" in lines[0]
    if name == "duplicate_protection":
        assert all("N1 active" in line for line in lines)
    assert "guest_alias" not in str(lines)


def test_unknown_scenario() -> None:
    with pytest.raises(SystemExit) as err:
        main(["unknown"])
    assert err.value.code == 2
