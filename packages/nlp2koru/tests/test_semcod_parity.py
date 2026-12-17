"""Semcod requests keep one meaning: the registry's, never a control verb."""

import builtins

import pytest
from nlp2koru import apply
from nlp2koru.to_dsl import to_dsl, to_dsl_lines

from koru.semcod_slm import DIRECT
from koruapi.semcod_execute import _INTENTS
from koruapi.semcod_protocol import ROLES, phrases

PHRASES = [
    (text, name, action)
    for name in ROLES
    for action, langs in phrases(name).items()
    for words in langs.values()
    for text in words
]


@pytest.mark.parametrize(("text", "name", "action"), PHRASES)
def test_every_registry_phrase_is_refused_with_its_operation(text, name, action) -> None:
    for convert in (to_dsl, to_dsl_lines):
        with pytest.raises(ValueError, match=rf"semcod\.{name} is a registry operation") as refusal:
            convert(text)
        assert f'{{"action":"{action}"}}' in str(refusal.value)


@pytest.mark.parametrize("name", DIRECT)
def test_unaccented_check_never_becomes_an_installation(name, monkeypatch) -> None:
    monkeypatch.setattr(apply, "_execute_line", lambda *a, **k: pytest.fail("unexpected dispatch"))
    monkeypatch.setattr(apply, "dispatch", lambda *a, **k: pytest.fail("unexpected dispatch"))
    assert _INTENTS[f"sprawdz {name}"] == (name, "check")
    for result in (apply.apply_prompt(f"sprawdz {name}"), apply.apply_nl(f"sprawdz {name}")):
        assert not result.ok and not result.results
        assert f"koru api invoke semcod.{name}" in result.error


def test_a_model_is_not_asked_about_a_registry_phrase() -> None:
    class Backend:
        def __getattr__(self, name):
            pytest.fail("unexpected model call")

    with pytest.raises(ValueError, match="registry operation"):
        to_dsl("opisz regix", use_llm=True, llm_backend=Backend())


@pytest.mark.parametrize(
    ("text", "line"),
    [("sprawdz srodowisko", "ENSURE --install"), ("check status", "STATUS"), ("doctor", "DOCTOR")],
)
def test_control_requests_keep_their_meaning(text, line) -> None:
    assert to_dsl(text) == line


def test_the_package_still_works_without_koruapi(monkeypatch) -> None:
    real = builtins.__import__

    def without_koruapi(name, *args, **kwargs):
        if name.startswith("koruapi"):
            raise ModuleNotFoundError("No module named 'koruapi'", name="koruapi")
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", without_koruapi)
    assert to_dsl("show regix") == "STATUS"
