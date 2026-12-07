import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft7Validator

ROOT = Path(__file__).parent.parent
SCHEMA = json.loads((ROOT / "schemas/stable/survey.schema.json").read_text())
V = Draft7Validator(SCHEMA)

BASE = {
    "Technical": {
        "StimulusType": "Questionnaire",
        "FileFormat": "tsv",
        "SoftwarePlatform": "LimeSurvey",
        "SoftwareVersion": "6.0",
        "Language": "en",
        "Respondent": "self",
        "AdministrationMethod": "online",
    },
    "I18n": {"Languages": ["en"]},
    "Study": {
        "TaskName": "pss",
        "OriginalName": "Perceived Stress Scale",
        "Citation": "Cohen et al. (1983)",
        "LicenseID": "CC-BY-4.0",
        "Category": "Mood, Anxiety & Clinical Screening",
    },
    "Metadata": {"SchemaVersion": "2.0.0", "CreationDate": "2026-10-30", "Creator": "PRISM Studio"},
    "Q01": {"Description": {"en": "I felt stressed"}},
}


def sidecar(block=None, key=None, value=None, drop=None):
    d = copy.deepcopy(BASE)
    if drop:
        del d[block][drop]
    elif block:
        d[block][key] = value
    return d


def valid(d):
    return not list(V.iter_errors(d))


def test_base_sidecar_valid():
    assert valid(BASE)


@pytest.mark.parametrize("block,key", [
    ("Technical", "Respondent"), ("Technical", "Language"), ("Technical", "AdministrationMethod"),
    ("Technical", "SoftwarePlatform"), ("Technical", "StimulusType"), ("Technical", "FileFormat"),
    ("Study", "TaskName"), ("Study", "Citation"), ("Study", "LicenseID"), ("Study", "OriginalName"),
    ("Metadata", "Creator"),
])
def test_empty_string_invalid(block, key):
    assert not valid(sidecar(block, key, ""))


@pytest.mark.parametrize("key,value", [
    ("Description", {"de": "Nur Deutsch"}),
    ("Construct", {"de": "Stress"}),
    ("License", {"de": "Nur Deutsch"}),
])
def test_language_object_needs_english(key, value):
    assert not valid(sidecar("Study", key, value))


@pytest.mark.parametrize("key,value", [
    ("OriginalName", {"en": "PSS", "de": "PSS"}),
    ("Description", {"en": "A stress scale", "de": "Eine Stressskala"}),
    ("ShortName", {"de": "PSS"}),  # unchanged: ShortName stays free
    ("Version", {"de": "3.0"}),  # unchanged: Version stays free
])
def test_language_object_valid(key, value):
    assert valid(sidecar("Study", key, value))


@pytest.mark.parametrize("key", ["OriginalName", "Instructions"])
def test_original_language_fields_take_any_language(key):
    """The name and the participant instructions are in the instrument's own language: no 'en' needed."""
    assert valid(sidecar("Study", key, {"de": "Fragebogen"}))
    assert valid(sidecar("Study", key, {"de": "Fragebogen", "en": "Questionnaire"}))
    assert valid(sidecar("Study", key, "plain string"))
    assert not valid(sidecar("Study", key, {}))
    assert not valid(sidecar("Study", key, {"de": ""}))
    assert not valid(sidecar("Study", key, {"en": "", "de": "Fragebogen"}))


def test_license_by_language_valid():
    entry = {"License": {"en": "Quoted"}, "LicenseID": "CC-BY-SA-4.0", "LicenseURL": "https://creativecommons.org/licenses/by-sa/4.0/",
             "CopyrightHolder": "Doe", "Source": "https://example.org/x", "LicenseChecked": "2026-11-14", "LicenseTerms": ["Share alike."]}
    assert valid(sidecar("Study", "LicenseByLanguage", {"de": entry}))
    assert valid(sidecar("Study", "LicenseByLanguage", {"de": {**entry, "License": "plain"}}))


@pytest.mark.parametrize("value", [
    {"de": {"LicenseID": "WTFPL"}},  # not in the LicenseID enum
    {"de": {"License": {"de": "nur deutsch"}}},  # an object needs 'en'
    {"de": {"LicenseTerms": "not a list"}},
    {"de": {"LicenseChecked": "14.11.2026"}},
    {"de": {"Source": 5}},
    {"DE": {"LicenseID": "MIT"}},  # language keys are lowercase codes
    {"de": "CC-BY-SA-4.0"},  # an entry is an object
    ["de"],
])
def test_license_by_language_invalid(value):
    assert not valid(sidecar("Study", "LicenseByLanguage", value))


def test_creator_required():
    assert not valid(sidecar("Metadata", drop="Creator"))


def test_help_and_other_option_valid():
    d = copy.deepcopy(BASE)
    d["Q01"]["Help"] = {"en": "Pick one"}
    d["Q01"]["OtherOption"] = {"enabled": True}
    assert valid(d)
    d["Q01"]["Help"] = "Pick one"
    d["Q01"]["OtherOption"] = {"enabled": True, "label": {"en": "Other"}}
    assert valid(d)


@pytest.mark.parametrize("key,value", [
    ("Help", 5), ("OtherOption", "yes"), ("OtherOption", {"enabled": "yes"}),
])
def test_help_and_other_option_types(key, value):
    d = copy.deepcopy(BASE)
    d["Q01"][key] = value
    assert not valid(d)


def test_version_and_archive():
    assert SCHEMA["version"] == "2.1.8"
    assert SCHEMA["$id"].endswith("/v2.1.8")
    archived = json.loads((ROOT / "schemas/archive/survey/1.1.1.schema.json").read_text())
    assert archived["version"] == "1.1.1"


def _nested(path, value):
    d = copy.deepcopy(BASE)
    study = d["Study"]
    if path == "Translation.Notes":
        study["Translation"] = {"Notes": value}
    elif path == "References.Notes":
        study["References"] = [{"Type": "primary", "Notes": value}]
    elif path == "VariantDefinitions.Description":
        study["VariantDefinitions"] = [{"VariantID": "short", "Description": value}]
    else:
        study[path] = value
    return d


MORE_FIELDS = ["Reliability", "Validity", "Norming", "PermissionsNote", "Translation.Notes",
               "References.Notes", "VariantDefinitions.Description"]


@pytest.mark.parametrize("path", MORE_FIELDS)
def test_more_text_fields_need_english(path):
    assert not valid(_nested(path, {"de": "x"}))
    assert not valid(_nested(path, {"en": "", "de": "x"}))
    assert valid(_nested(path, {"en": "x"}))
    assert valid(_nested(path, {"en": "x", "de": "y"}))
    assert valid(_nested(path, "plain string"))


def with_i18n(value=None, drop=False):
    d = copy.deepcopy(BASE)
    if drop:
        del d["I18n"]
    else:
        d["I18n"] = value
    return d


@pytest.mark.parametrize("i18n", [
    {}, {"Languages": []}, {"Languages": ["en", ""]}, {"Languages": ["en", "en"]},
    {"Languages": ["en"], "DefaultLanguage": ""}, {"DefaultLanguage": "en"},
])
def test_i18n_invalid(i18n):
    assert not valid(with_i18n(i18n))


def test_i18n_required():
    assert not valid(with_i18n(drop=True))


@pytest.mark.parametrize("i18n", [
    {"Languages": ["en"]}, {"Languages": ["en", "de"]}, {"Languages": ["en", "de-AT"]},
    {"Languages": ["en", "de"], "DefaultLanguage": "de"},
])
def test_i18n_valid(i18n):
    assert valid(with_i18n(i18n))


def test_project_only_required_is_exact():
    px = SCHEMA["x-prism"]["projectOnlyRequired"]
    assert px == {"Technical": ["Respondent", "AdministrationMethod", "SoftwarePlatform"]}
    assert set(px["Technical"]) <= set(SCHEMA["properties"]["Technical"]["required"])
    assert "projectOnlyRequiredNote" in SCHEMA["x-prism"]
    assert "SoftwareVersion" in SCHEMA["x-prism"]["projectOnlyRequiredNote"]


def _with_period(value):
    doc = copy.deepcopy(BASE)
    doc["Study"]["RecallPeriod"] = value
    return doc


@pytest.mark.parametrize("value", ["past 2 weeks", "P14D", {"en": "past 2 weeks", "de": "letzte 2 Wochen"}])
def test_study_recall_period_accepts_text_and_english_object(value):
    assert not list(V.iter_errors(_with_period(value)))


@pytest.mark.parametrize("value", ["", 14, ["past 2 weeks"], {"de": "letzte 2 Wochen"}, {"en": ""}])
def test_study_recall_period_refuses_empty_wrong_type_or_no_english(value):
    assert list(V.iter_errors(_with_period(value)))


def test_an_item_may_set_its_own_recall_period_and_the_schema_refuses_an_empty_one():
    doc = copy.deepcopy(BASE)
    doc["Q01"] = {"Description": {"en": "Today I felt tired"}, "RecallPeriod": "today"}
    assert not list(V.iter_errors(doc))
    doc["Q01"]["RecallPeriod"] = ""
    assert list(V.iter_errors(doc))


def test_a_template_without_recall_period_still_validates():
    assert not list(V.iter_errors(copy.deepcopy(BASE)))


def test_the_previous_survey_schema_is_archived_unchanged_and_the_version_is_bumped():
    stable = json.loads((ROOT / "schemas/stable/survey.schema.json").read_text())
    assert stable["version"] == "2.1.8" and stable["$id"].endswith("/v2.1.8")
    old = json.loads((ROOT / "schemas/archive/survey/2.0.0.schema.json").read_text())
    assert old["version"] == "2.0.0"


# Scoring facts live in the recipe: the template no longer defines Subscales, ItemCount or Reversed.
STUDY_PROPS = SCHEMA["properties"]["Study"]["properties"]
ITEM_PROPS = SCHEMA["additionalProperties"]["oneOf"][0]["properties"]


def test_scoring_facts_are_not_template_fields():
    assert "Subscales" not in STUDY_PROPS
    assert "ItemCount" not in STUDY_PROPS
    assert "Reversed" not in ITEM_PROPS


def test_variant_item_count_is_kept_but_deprecated():
    variant = STUDY_PROPS["VariantDefinitions"]["items"]["properties"]["ItemCount"]
    assert variant["description"].startswith("Deprecated and ignored")


def test_an_old_template_with_subscales_item_count_and_reversed_still_validates():
    doc = copy.deepcopy(BASE)
    doc["Study"]["Subscales"] = ["Helplessness", "Self-efficacy"]
    doc["Study"]["ItemCount"] = 10
    doc["Q01"]["Reversed"] = True
    assert valid(doc)


def test_a_template_with_a_variant_item_count_still_validates():
    doc = copy.deepcopy(BASE)
    doc["Study"]["VariantDefinitions"] = [{"VariantID": "short", "ItemCount": 4}]
    assert valid(doc)


HASH = "sha256:" + "a" * 64


def stub():
    """A stub: the instrument's facts and item fingerprints, no item texts (docs: specs/instrument-ids.md)."""
    doc = copy.deepcopy(BASE)
    doc["Study"]["ItemTextsIncluded"] = False
    doc["Q01"] = {"Description": None, "Levels": {"0": None, "1": None}, "Fingerprint": {"en": HASH}}
    return doc


def test_a_stub_with_null_texts_and_fingerprints_is_valid():
    assert valid(stub())


def test_null_texts_need_item_texts_included_false():
    doc = stub()
    del doc["Study"]["ItemTextsIncluded"]
    assert not valid(doc)
    doc["Study"]["ItemTextsIncluded"] = True
    assert not valid(doc)


def test_a_stub_may_not_carry_item_text():
    doc = stub()
    doc["Q01"]["Description"] = {"en": "I felt stressed"}
    assert not valid(doc)
    doc = stub()
    doc["Q01"]["Levels"]["0"] = {"en": "Never"}
    assert not valid(doc)


def test_item_texts_included_must_be_a_boolean():
    doc = stub()
    doc["Study"]["ItemTextsIncluded"] = "no"
    assert not valid(doc)


@pytest.mark.parametrize("bad", ["abc", "sha256:" + "a" * 63, "sha256:" + "A" * 64, "md5:" + "a" * 32, None])
def test_fingerprint_must_be_sha256_hex_per_language(bad):
    doc = stub()
    doc["Q01"]["Fingerprint"] = {"en": bad}
    assert not valid(doc)
    doc["Q01"]["Fingerprint"] = {"English": HASH}
    assert not valid(doc)


def test_a_normal_template_may_carry_a_fingerprint():
    doc = copy.deepcopy(BASE)
    doc["Q01"]["Fingerprint"] = {"en": HASH}
    assert valid(doc)


def test_an_item_may_carry_the_question_it_belongs_to():
    doc = copy.deepcopy(BASE)
    item = next(k for k, v in doc.items() if isinstance(v, dict) and "Description" in v and k not in ("Study", "Technical", "Metadata"))
    for value in ("Before age 18?", {"en": "Before age 18?", "de": "Vor dem 18. Lebensjahr?"}):
        doc[item]["QuestionText"] = value
        assert not list(V.iter_errors(doc)), value
    doc[item]["QuestionText"] = 5
    assert list(V.iter_errors(doc))
