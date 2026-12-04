"""The discovery profile: optional content, checked for form when present.

Starts from tests/valid.jsonld, which has spatial and temporal coverage, changes
one thing, and checks the discovery verdict and which shape reports the change.
"""
import sys
from pathlib import Path

import pytest
import rdflib
from rdflib import DCAT, DCTERMS, RDFS, Literal, Namespace, URIRef

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import validate  # noqa: E402

DS = URIRef("https://example.org/dataset/1")
DQV = Namespace("http://www.w3.org/ns/dqv#")
DCATUS = Namespace("http://resources.data.gov/ontology/dcat-us#")
TIME = Namespace("http://www.w3.org/2006/time#")
PROFILES = {name: validate.load_profile(name) for name in validate.PROFILES}


def load():
    return rdflib.Graph().parse(ROOT / "tests" / "valid.jsonld")


def verdict(graph):
    """(core status, discovery status, discovery shapes with a violation, discovery schema errors)"""
    r = validate.check(graph, PROFILES, with_schema=True)
    _, shacl, schema = r["discovery"]
    return r["core"][0], r["discovery"][0], {n for sev, n, _, _ in shacl if sev == "Violation"}, schema


def strip_discovery(g):
    for p in (DCTERMS.spatial, DCTERMS.temporal):
        g.remove((DS, p, None))


@pytest.mark.parametrize("name", ["valid.ttl", "valid.jsonld"])
def test_valid_record_meets_both_profiles_with_no_results(name):
    g = rdflib.Graph().parse(ROOT / "tests" / name)
    r = validate.check(g, PROFILES, with_schema=True)
    assert {k: v[0] for k, v in r.items()} == {"core": "meets", "discovery": "meets"}
    assert all(shacl == [] and schema == [] for _, shacl, schema in r.values())


def test_record_without_discovery_content():
    g = load()
    strip_discovery(g)
    assert verdict(g) == ("meets", "no discovery content", set(), [])


@pytest.mark.parametrize("keep", [DCTERMS.spatial, DCTERMS.temporal])
def test_one_kind_of_discovery_content_is_enough(keep):
    g = load()
    g.remove((DS, DCTERMS.temporal if keep == DCTERMS.spatial else DCTERMS.spatial, None))
    assert verdict(g) == ("meets", "meets", set(), [])


def test_discovery_needs_core():
    g = load()
    g.remove((DS, DCTERMS.license, None))
    core, discovery, shapes, schema = verdict(g)
    assert (core, discovery, shapes, schema) == ("fails", "fails (core not met)", set(), [])


def test_period_without_a_bound():
    g = load()
    period = g.value(DS, DCTERMS.temporal)
    g.remove((period, DCAT.startDate, None))
    g.remove((period, DCAT.endDate, None))
    core, discovery, shapes, schema = verdict(g)
    assert (core, discovery, shapes) == ("meets", "fails", {"dcatTemporalValueProperty"})
    assert schema


def test_open_ended_period():
    g = load()
    g.remove((g.value(DS, DCTERMS.temporal), DCAT.endDate, None))
    assert verdict(g) == ("meets", "meets", set(), [])


def test_period_bounded_by_a_named_era():
    g = load()
    period = g.value(DS, DCTERMS.temporal)
    g.remove((period, DCAT.startDate, None))
    g.remove((period, DCAT.endDate, None))
    g.add((period, TIME.intervalStartedBy, URIRef("http://resource.geosciml.org/classifier/ics/ischart/LowerDevonian")))
    assert verdict(g) == ("meets", "meets", set(), [])


def test_badly_formed_period_date():
    g = load()
    g.set((g.value(DS, DCTERMS.temporal), DCAT.startDate, Literal("January 2020")))
    core, discovery, shapes, schema = verdict(g)
    assert (core, discovery, shapes) == ("meets", "fails", {"DCATPeriodBoundShape"})
    assert schema


def test_period_given_as_an_interval_string():
    g = load()
    g.set((DS, DCTERMS.temporal, Literal("2020-01-01/2024-12-31")))
    assert verdict(g) == ("meets", "meets", set(), [])
    assert validate.check(g, PROFILES, True)["discovery"][1] == []      # not even a warning


def test_bounding_box_that_is_not_a_literal():
    g = load()
    g.set((g.value(DS, DCTERMS.spatial), DCAT.bbox, URIRef("https://example.org/geometry/1")))
    core, discovery, shapes, schema = verdict(g)
    assert (core, discovery, shapes) == ("meets", "fails", {"DCATLocationGeometryShape"})
    assert schema


def test_place_with_nothing_to_identify_it_is_a_warning():
    g = load()
    place = g.value(DS, DCTERMS.spatial)
    g.remove((place, RDFS.label, None))
    g.remove((place, DCAT.bbox, None))
    r = validate.check(g, PROFILES, with_schema=True)["discovery"]
    assert r[0] == "meets"
    assert [(sev, n) for sev, n, _, _ in r[1]] == [("Warning", "dcatSpatialValueProperty")]


def test_place_given_by_uri():
    g = load()
    g.set((DS, DCTERMS.spatial, URIRef("https://sws.geonames.org/2960847/")))
    assert verdict(g) == ("meets", "meets", set(), [])


def bounding_box(g, north):
    box = rdflib.BNode()
    g.add((DS, DCATUS.geographicBoundingBox, box))
    for name, value in (("northBoundingLatitude", north), ("southBoundingLatitude", 20.2),
                        ("westBoundingLongitude", 10.3), ("eastBoundingLongitude", 22.3)):
        if value is not None:
            g.add((box, DCATUS[name], Literal(value)))


def test_dcat_us_bounding_box_is_discovery_content():
    g = load()
    strip_discovery(g)
    bounding_box(g, 50.2)
    assert verdict(g) == ("meets", "meets", set(), [])


@pytest.mark.parametrize("north", [None, 120.0])
def test_dcat_us_bounding_box_missing_or_out_of_range_bound(north):
    g = load()
    bounding_box(g, north)
    core, discovery, shapes, _ = verdict(g)
    assert (core, discovery, shapes) == ("meets", "fails", {"DCATBoundingBoxShape"})


def test_quality_measurement():
    g = load()
    strip_discovery(g)
    m = rdflib.BNode()
    g.add((DS, DQV.hasQualityMeasurement, m))
    g.add((m, DQV.isMeasurementOf, URIRef("https://example.org/metric/completeness")))
    g.add((m, DQV.value, Literal(0.97)))
    assert verdict(g) == ("meets", "meets", set(), [])
    g.remove((m, DQV.value, None))
    core, discovery, shapes, schema = verdict(g)
    assert (core, discovery, shapes) == ("meets", "fails", {"DCATQualityMeasurementShape"})
    assert schema
