"""Description previews do not dispatch analyzers or interpret shell strings."""

import json

import pytest

from koruapi import ask, cli
from koruapi.semcod_protocol import ROLES, phrases


def test_native_preview_when_optional_dependency_is_absent(monkeypatch, capsys):
    monkeypatch.setattr(ask, "_library", lambda: None)
    monkeypatch.setattr(cli, "invoke_integration", lambda *_: pytest.fail("unexpected invocation"))
    assert cli.main(["ask", "OPISZ regix?"]) == 0
    row = json.loads(capsys.readouterr().out)
    assert row["source"] == "native" and row["executed"] is False
    assert row["operation"] == "semcod.regix"
    assert row["argv"] == ["koru", "api", "invoke", "semcod.regix", "--body", '{"action":"describe"}']
    assert cli.main(["ask", "check regix"]) == 2


def test_real_apifit_catalog_parity(monkeypatch):
    pytest.importorskip("apifit")
    lookup = ask._library
    for name in ROLES:
        for examples in phrases(name)["describe"].values():
            for prompt in examples:
                monkeypatch.setattr(ask, "_library", lookup)
                pilot = ask.preview(prompt + "?")
                assert pilot.pop("source") == "apifit"
                assert pilot["operation"] == "semcod." + name
                assert pilot["executed"] is False
                monkeypatch.setattr(ask, "_library", lambda: None)
                native = ask.preview(prompt)
                assert native.pop("source") == "native"
                assert native == pilot


@pytest.mark.parametrize(
    "argv",
    [
        ["check regix"],
        ["opisz regix", "--apply"],
        ["show missing-tool"],
        ["opisz regix; echo test"],
        ["nie pokazuj regix"],
        ["describe regix\n"],
        ["show regix", "--body", '{"action":"check"}'],
    ],
)
def test_query_rejects_non_descriptions(argv, capsys):
    assert cli.main(["ask", *argv]) == 2
    assert not capsys.readouterr().out


@pytest.mark.parametrize(
    "change",
    [
        {"executed": True},
        {"operation": "semcod.fixos"},
        {"argv": ["other"]},
        {"schema": "unknown"},
    ],
)
def test_conflicting_previews_are_rejected(monkeypatch, change):
    preview = {
        "schema": "apifit/ask/v1",
        "operation": "semcod.regix",
        "executed": False,
        "argv": ["koru", "api", "invoke", "semcod.regix", "--body", '{"action":"describe"}'],
    }
    monkeypatch.setattr(ask, "_library", lambda: lambda *_: {**preview, **change})
    with pytest.raises(ValueError):
        ask.preview("describe regix")
