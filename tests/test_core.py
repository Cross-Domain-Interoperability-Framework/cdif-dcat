"""Each CDIF core requirement fires when, and only when, its content is missing.

Starts from tests/valid.ttl and tests/valid.jsonld (the same record), removes or
replaces one thing, and checks which SHACL shape and which schema rule report it.
"""
import json
import sys
from pathlib import Path

import pytest
import rdflib
import rdflib.collection
import rdflib.compare
from jsonschema import Draft202012Validator
from rdflib import DCAT, DCTERMS, FOAF, Literal, URIRef

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import validate  # noqa: E402

DS = URIRef("https://example.org/dataset/1")
REC = URIRef("https://example.org/record/1")
SHAPES = rdflib.Graph().parse(ROOT / "core" / "coreRules.shacl", format="turtle")
FRAME = json.loads((ROOT / "core" / "core-frame.jsonld").read_text(encoding="utf-8"))
SCHEMA = Draft202012Validator(json.loads((ROOT / "core" / "coreSchema.json").read_text(encoding="utf-8")))


def load(name):
    return rdflib.Graph().parse(ROOT / "tests" / name)


def violations(graph):
    return {name for sev, name, _, _ in validate.shacl_results(graph, SHAPES) if sev == "Violation"}


def schema_errors(graph):
    return validate.schema_results(graph, FRAME, SCHEMA)


@pytest.mark.parametrize("name", ["valid.ttl", "valid.jsonld"])
def test_valid_record_has_no_results(name):
    g = load(name)
    assert validate.shacl_results(g, SHAPES) == []
    assert schema_errors(g) == []


def test_both_serializations_are_the_same_graph():
    assert rdflib.compare.isomorphic(load("valid.ttl"), load("valid.jsonld"))


# (what to remove from the dataset, the shape that must report it, whether the schema must too)
REQUIRED = [
    ([DCTERMS.title], "dcatTitleProperty", True),
    ([DCTERMS.identifier], "dcatIdentifierProperty", True),
    ([DCTERMS.modified], "dcatModifiedProperty", True),
    ([DCTERMS.license], "dcatRightsProperty", True),
    ([DCAT.landingPage, DCAT.distribution], "dcatAccessProperty", True),
]


@pytest.mark.parametrize("predicates,shape,in_schema", REQUIRED)
def test_missing_requirement_is_a_violation(predicates, shape, in_schema):
    g = load("valid.jsonld")
    for p in predicates:
        g.remove((DS, p, None))
    assert violations(g) == {shape}
    assert bool(schema_errors(g)) == in_schema


def test_landing_page_alone_gives_access():
    g = load("valid.jsonld")
    g.remove((DS, DCAT.distribution, None))
    assert violations(g) == set()
    assert schema_errors(g) == []


def test_licence_on_a_distribution_does_not_count():
    g = load("valid.jsonld")
    dist = g.value(DS, DCAT.distribution)
    g.remove((DS, DCTERMS.license, None))
    g.add((dist, DCTERMS.license, URIRef("https://creativecommons.org/licenses/by/4.0/")))
    assert violations(g) == {"dcatRightsProperty"}
    assert schema_errors(g)


def test_issued_does_not_stand_in_for_modified():
    g = load("valid.jsonld")
    g.remove((DS, DCTERMS.modified, None))
    g.add((DS, DCTERMS.issued, Literal("2025-03-01")))
    assert violations(g) == {"dcatModifiedProperty"}
    assert schema_errors(g)


def test_badly_formed_date():
    g = load("valid.jsonld")
    g.set((DS, DCTERMS.modified, Literal("March 2025")))
    assert violations(g) == {"dcatDateValueProperty"}
    assert schema_errors(g)


def test_date_time_with_fraction_and_zone_is_accepted():
    g = load("valid.jsonld")
    g.set((DS, DCTERMS.modified, Literal("2024-05-08T04:11:24.309486+02:00")))
    assert violations(g) == set()
    assert schema_errors(g) == []


def test_blank_node_dataset():
    g = rdflib.Graph()
    b = rdflib.BNode()
    for s, p, o in load("valid.jsonld"):
        if s != REC:
            g.add((b if s == DS else s, p, o))
    assert violations(g) == {"DCATDatasetShape"}
    assert schema_errors(g)


def test_distribution_without_a_url():
    g = load("valid.jsonld")
    g.remove((g.value(DS, DCAT.distribution), DCAT.downloadURL, None))
    assert violations(g) == {"DCATDistributionShape"}
    assert schema_errors(g)


def test_distribution_reached_through_a_service():
    g = load("valid.jsonld")
    dist, service = g.value(DS, DCAT.distribution), rdflib.BNode()
    g.remove((dist, DCAT.downloadURL, None))
    g.add((dist, DCAT.accessService, service))
    g.add((service, DCAT.endpointURL, URIRef("https://example.org/api")))
    assert violations(g) == set()
    assert schema_errors(g) == []


def test_creator_given_as_a_string():
    g = load("valid.jsonld")
    g.set((DS, DCTERMS.creator, Literal("Ada Example")))
    assert violations(g) == {"dcatAgentValueProperty"}


def test_creator_without_a_name():
    g = load("valid.jsonld")
    g.remove((g.value(DS, DCTERMS.creator), FOAF.name, None))
    assert violations(g) == {"dcatAgentValueProperty"}


def test_ordered_creator_list():
    g = load("valid.jsonld")
    first = g.value(DS, DCTERMS.creator)
    head = rdflib.BNode()
    rdflib.collection.Collection(g, head, [first, URIRef("https://orcid.org/0000-0000-0000-0001")])
    g.set((DS, DCTERMS.creator, head))
    assert violations(g) == set()
    g.remove((first, FOAF.name, None))
    assert violations(g) == {"dcatCreatorListMemberProperty"}


def test_catalog_record_without_conforms_to():
    g = load("valid.jsonld")
    g.remove((REC, DCTERMS.conformsTo, None))
    assert violations(g) == {"DCATCatalogRecordShape"}


def test_recommended_content_is_a_warning_not_a_violation():
    g = load("valid.jsonld")
    for p in (DCTERMS.description, DCAT.keyword, DCTERMS.creator):
        g.remove((DS, p, None))
    g.remove((REC, None, None))
    results = validate.shacl_results(g, SHAPES)
    assert {(sev, name) for sev, name, _, _ in results} == {
        ("Warning", "dcatDescriptionProperty"), ("Warning", "dcatKeywordProperty"),
        ("Warning", "dcatCreatorProperty"), ("Warning", "dcatCatalogRecordProperty")}


def test_dataset_referenced_as_a_source_is_not_held_to_the_rules():
    g = load("valid.jsonld")
    src = URIRef("https://example.org/dataset/source")
    g.add((src, rdflib.RDF.type, DCAT.Dataset))
    g.add((DS, rdflib.PROV.wasDerivedFrom, src))
    assert violations(g) == set()
