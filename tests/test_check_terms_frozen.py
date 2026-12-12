import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_terms_frozen.py"
spec = importlib.util.spec_from_file_location("check_terms_frozen", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

PATH = "terms/biometrics/height.json"


def _term(**extra):
    return json.dumps({"TermID": "prism:height", "Label": "height", "Units": "cm", "MaxValue": 250, **extra})


def _run(changes, base=None, head=None):
    return mod.check(changes, (base or {}).get, (head or {}).get)


def test_new_term_and_text_changes_pass():
    assert _run([("A", "terms/biometrics/new.json")], head={"terms/biometrics/new.json": _term()}) == []
    assert _run([("M", PATH)], base={PATH: _term()}, head={PATH: _term(Label="body height", Description="x")}) == []


def test_deprecating_with_a_replacement_passes():
    head = _term(Status="deprecated", ReplacedBy="prism:body-height")
    assert _run([("M", PATH)], base={PATH: _term()}, head={PATH: head}) == []


def test_changing_an_inherited_field_fails():
    for field, value in (("Units", "m"), ("MaxValue", 200), ("Levels", {"1": "a"})):
        head = json.dumps({**json.loads(_term()), field: value})
        assert any(field in e for e in _run([("M", PATH)], base={PATH: _term()}, head={PATH: head}))


def test_removing_an_inherited_field_fails():
    head = json.dumps({k: v for k, v in json.loads(_term()).items() if k != "MaxValue"})
    assert any("MaxValue" in e for e in _run([("M", PATH)], base={PATH: _term()}, head={PATH: head}))


def test_deleting_or_renaming_a_term_fails():
    assert any("removed" in e for e in _run([("D", PATH)], base={PATH: _term()}))
    head = json.dumps({**json.loads(_term()), "TermID": "prism:stature"})
    assert any("TermID" in e for e in _run([("M", PATH)], base={PATH: _term()}, head={PATH: head}))


def test_inherited_fields_are_the_one_list_of_check_terms():
    # Studio imports this list through the vendored check_terms.py; a second copy here would drift.
    assert mod.INHERITED is mod.check_terms.INHERITED_FIELDS
