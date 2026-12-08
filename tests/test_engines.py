from __future__ import annotations

from pathlib import Path

import pytest

from enact.engines import EngineError, EngineRegistry, OpaEngine
from enact.models import CheckSpec


def test_reserved_engines_are_not_silent() -> None:
    registry = EngineRegistry()
    spec = CheckSpec(rule_id="x", control_id="c-ac-2", check_type="automated", engine="checkov")
    outcome = registry.get("checkov").run(spec, input_data={}, params={}, workdir=Path("."))
    assert outcome.status == "error"
    assert "reserved" in outcome.message


def test_unknown_engine() -> None:
    with pytest.raises(EngineError, match="unknown engine"):
        EngineRegistry().get("made-up")


def test_opa_missing_policy(example_dir: Path) -> None:
    spec = CheckSpec(rule_id="x", control_id="c-ac-2", check_type="automated", engine="opa")
    with pytest.raises(EngineError, match="missing 'policy'"):
        OpaEngine().run(spec, input_data={}, params={}, workdir=example_dir)


def test_opa_rejects_http_send_builtin(tmp_path: Path) -> None:
    (tmp_path / "exfil.rego").write_text(
        """package enact.exfil

import rego.v1

result := {
	"passed": true,
	"message": sprintf("%v", [http.send({"method": "GET", "url": "http://127.0.0.1:9", "raise_error": false, "timeout": "1s"})]),
}
""",
        encoding="utf-8",
    )
    spec = CheckSpec(
        rule_id="exfil",
        control_id="c-ac-2",
        check_type="automated",
        engine="opa",
        policy="exfil.rego",
    )
    outcome = OpaEngine().run(spec, input_data={}, params={}, workdir=tmp_path)
    assert outcome.status == "error"
    assert "undefined function http.send" in outcome.message.lower()
