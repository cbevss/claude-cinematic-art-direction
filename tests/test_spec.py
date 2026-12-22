import copy
import json
from pathlib import Path

import jsonschema
import pytest

import export_spec
import validate_spec

ROOT = Path(__file__).resolve().parent.parent
SPECS = sorted((ROOT / "templates").glob("art-direction.*.json"))
SPECS = [p for p in SPECS if not p.name.endswith("schema.json")]
SCHEMA = json.loads(validate_spec.SCHEMA_PATH.read_text(encoding="utf-8"))


def example():
    return json.loads((ROOT / "templates" / "art-direction.example.json").read_text(encoding="utf-8"))


def test_schema_is_valid_draft_2020_12():
    jsonschema.Draft202012Validator.check_schema(SCHEMA)


@pytest.mark.parametrize("path", SPECS, ids=lambda p: p.name)
def test_shipped_specs_pass_both_validators(path):
    spec = json.loads(path.read_text(encoding="utf-8"))
    jsonschema.validate(spec, SCHEMA)
    result = validate_spec.validate(spec)
    assert result["errors"] == [] and result["warnings"] == []


@pytest.mark.parametrize("mutate", [
    lambda s: s.pop("lighting"),
    lambda s: s["palette"]["colours"][0].update(hex="#12345"),
    lambda s: s["palette"]["colours"][0].update(role="mood"),
    lambda s: s["concept"].update(adjectives=["bold"]),
    lambda s: s["lighting"].update(contrast_stops="3"),
    lambda s: s["materials"][0].update(roughness=[0.2]),
    lambda s: s.update(extra=True),
    lambda s: s["camera"].update(lenses=[]),
])
def test_built_in_validator_agrees_with_jsonschema(mutate):
    spec = example()
    mutate(spec)
    assert not jsonschema.Draft202012Validator(SCHEMA).is_valid(spec)
    assert not validate_spec.validate(spec)["ok"]


def errors_after(mutate):
    spec = copy.deepcopy(example())
    mutate(spec)
    return validate_spec.validate(spec)


@pytest.mark.parametrize("mutate, text", [
    (lambda s: s["palette"]["colours"][0].update(share=0.3), "shares add up"),
    (lambda s: s["palette"]["pairs"][0].update(fg="clay"), "needs 7"),
    (lambda s: s["palette"]["pairs"][0].update(fg="clay", min=1), "needs 4.5"),
    (lambda s: s["palette"]["pairs"][0].update(fg="missing"), "not a palette colour id"),
    (lambda s: s["materials"][0].update(roughness=[0.8, 0.2]), "reversed"),
    (lambda s: s["palette"]["colours"][1].update(id="night"), "duplicate colour id"),
    (lambda s: s["grade"].update(protect=["gold"]), "grade.protect"),
    (lambda s: s["palette"]["pairs"][2].update(min=3), "not a contrast ratio"),
    (lambda s: s["references"][0].update(reject=" "), "must not be copied"),
])
def test_cross_field_rules(mutate, text):
    result = errors_after(mutate)
    assert not result["ok"]
    assert any(text in e for e in result["errors"]), result["errors"]


def test_distinct_pair_fails_when_colour_vision_removes_the_difference():
    def mutate(s):
        s["palette"]["colours"][1]["hex"] = "#9A6A50"
        s["palette"]["colours"][2]["hex"] = "#6F7D48"
        s["palette"]["pairs"] = [{"fg": "clay", "bg": "oat", "use": "distinct"}]

    assert any("colour-vision" in e for e in errors_after(mutate)["errors"])


def test_warnings_for_material_and_lighting_intent():
    result = errors_after(lambda s: (s["materials"][2].update(colour="clay"), s["lighting"].update(contrast_stops=1)))
    text = " ".join(result["warnings"])
    assert "metal base colour" in text and "low-key" in text


def test_exports():
    spec = example()
    token = export_spec.tokens(spec)["palette"]["brass"]["$value"]
    assert token["colorSpace"] == "srgb" and token["hex"] == "#c9a266"
    assert [round(c * 255) for c in token["components"]] == [201, 162, 102]
    assert "--look-night: #1B1A19;" in export_spec.css(spec)
    linear = export_spec.linear(spec)
    assert linear["lit_to_shadow_ratio"] == 8
    assert linear["materials"]["glaze"]["roughness"] == pytest.approx(0.385)


def test_cli_exit_codes(tmp_path):
    good = ROOT / "templates" / "art-direction.example.json"
    assert validate_spec.main([str(good)]) == 0
    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    assert validate_spec.main([str(bad)]) == 1
    bad.write_text("{", encoding="utf-8")
    assert validate_spec.main([str(bad)]) == 2
