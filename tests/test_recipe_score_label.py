import json
from pathlib import Path

from jsonschema import Draft7Validator

SCHEMA = json.loads((Path(__file__).parent.parent / "schemas/stable/recipe.survey.schema.json").read_text())
V = Draft7Validator(SCHEMA)


def recipe(label):
    score = {"Name": "tipi_extraversion", "Method": "mean", "Items": ["TIPI1", "TIPI6"], "Range": {"min": 1, "max": 7}}
    if label is not None:
        score["Label"] = label
    return {
        "RecipeVersion": "1.0",
        "Kind": "survey",
        "Survey": {"Name": "TIPI", "TaskName": "tipi"},
        "Scores": [score],
    }


def test_score_without_label_is_valid():
    assert not list(V.iter_errors(recipe(None)))


def test_score_label_per_language_is_valid():
    assert not list(V.iter_errors(recipe({"en": "Extraversion", "de": "Extraversion (D)"})))


def test_score_label_needs_english():
    assert list(V.iter_errors(recipe({"de": "Extraversion"})))


def test_score_label_values_are_text():
    assert list(V.iter_errors(recipe({"en": "Extraversion", "de": 3})))
