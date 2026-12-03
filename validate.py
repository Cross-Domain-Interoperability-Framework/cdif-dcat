#!/usr/bin/env python3
"""Report which CDIF profiles a DCAT record carries the information to meet.

Each input is checked against the CDIF core profile and the CDIF discovery
profile. Every input is checked with the SHACL shapes of each profile; a
JSON-LD input is also framed and each dcat:Dataset in it checked against the
profile's JSON Schema.

    python validate.py record.ttl
    python validate.py catalog.jsonld -v
    python validate.py some/directory

A profile is reported as one of:
    meets                 every requirement is satisfied
    fails                 a requirement is not satisfied (each is listed)
    fails (core not met)  discovery builds on core
    no discovery content  core is met, but the record has no spatial, temporal
                          or quality content for the discovery profile to check

Exit status is 1 if any input fails a profile or describes no dcat:Dataset.
"""
import argparse
import json
import sys
from pathlib import Path

import rdflib
from jsonschema import Draft202012Validator
from pyld import jsonld
from pyshacl import validate as shacl_validate
from rdflib.namespace import SH

HERE = Path(__file__).resolve().parent
PROFILES = ("core", "discovery")
NO_CONTENT = "dcatDiscoveryContentProperty"     # the shape that reports a dataset with no discovery content
RDF_FORMATS = {".ttl": "turtle", ".rdf": "xml", ".xml": "xml", ".jsonld": "json-ld", ".json": "json-ld"}
SEVERITIES = {SH.Violation: "Violation", SH.Warning: "Warning", SH.Info: "Info"}


def load_profile(name):
    """(SHACL shapes graph, JSON-LD frame, JSON Schema validator) of one profile."""
    d = HERE / name
    return (rdflib.Graph().parse(d / f"{name}Rules.shacl", format="turtle"),
            json.loads((d / f"{name}-frame.jsonld").read_text(encoding="utf-8")),
            Draft202012Validator(json.loads((d / f"{name}Schema.json").read_text(encoding="utf-8"))))


def shacl_results(graph, shapes):
    """[(severity, shape name, focus node, message)] for one data graph."""
    _, report, _ = shacl_validate(graph, shacl_graph=shapes, advanced=True)
    out = []
    for r in report.subjects(rdflib.RDF.type, SH.ValidationResult):
        if (None, SH.detail, r) in report:              # explains another result; not one of its own
            continue
        shape = report.value(r, SH.sourceShape)
        if not isinstance(shape, rdflib.URIRef):        # an inline property shape: name its node shape
            shape = shapes.value(predicate=SH.property, object=shape)
        name = shape.split("#")[-1] if shape else "(inline)"
        out.append((SEVERITIES.get(report.value(r, SH.resultSeverity), "Violation"), name,
                    str(report.value(r, SH.focusNode)), str(report.value(r, SH.resultMessage))))
    return sorted(set(out))


def frame_datasets(graph, frame):
    """The graph's dcat:Dataset nodes, each as a JSON tree."""
    expanded = json.loads(graph.serialize(format="json-ld"))
    # Only what the frame names is embedded; every other node stays a reference.
    # Embedding everything is exponential on a catalogue whose datasets, catalogs
    # and agents refer to each other.
    framed = jsonld.frame(expanded, frame, {"embed": "@never", "omitDefault": True})
    if "@graph" in framed:
        return framed["@graph"]
    framed.pop("@context", None)
    return [framed] if framed else []


def schema_results(graph, frame, validator):
    """[(dataset id, JSON path, message)] for one data graph."""
    out = []
    try:
        trees = frame_datasets(graph, frame)
    except jsonld.JsonLdError as e:     # e.g. a CURIE whose prefix the document never declares
        return [("(document)", "(framing)", f"cannot be framed: {e.__cause__ or e}".splitlines()[0])]
    for tree in trees:
        for e in validator.iter_errors(tree):
            path = "/".join(str(p) for p in e.absolute_path) or "(dataset)"
            # an anyOf failure's own message is the whole instance; its description says what is missing
            message = e.schema.get("description", e.message) if e.validator == "anyOf" else e.message
            out.append((tree.get("@id", "(blank node)"), path, message))
    return out


def check(graph, profiles, with_schema):
    """{profile: (status, SHACL results, schema results)} for one data graph.

    profiles is {name: load_profile(name)}, in the order of PROFILES.
    """
    out = {}
    for name, (shapes, frame, validator) in profiles.items():
        shacl = shacl_results(graph, shapes)
        schema = schema_results(graph, frame, validator) if with_schema else []
        if any(sev == "Violation" for sev, *_ in shacl) or schema:
            status = "fails"
        elif name != "core" and out["core"][0] != "meets":
            status = "fails (core not met)"
        elif any(shape == NO_CONTENT for _, shape, *_ in shacl):
            status = "no discovery content"
        else:
            status = "meets"
        out[name] = (status, shacl, schema)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("inputs", nargs="+", help="DCAT files (.ttl, .rdf, .xml, .jsonld, .json) or directories")
    ap.add_argument("-v", "--verbose", action="store_true", help="also list warnings and info results")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")    # record text is not limited to the console's code page

    profiles = {name: load_profile(name) for name in PROFILES}
    files = []
    for p in map(Path, args.inputs):
        files += sorted(f for f in p.rglob("*") if f.suffix in RDF_FORMATS) if p.is_dir() else [p]

    met = dict.fromkeys(PROFILES, 0)
    failed = 0
    for f in files:
        print(f)
        try:
            graph = rdflib.Graph().parse(f, format=RDF_FORMATS[f.suffix])
        except Exception as e:
            print(f"    cannot parse: {e}")
            failed += 1
            continue
        if (None, rdflib.RDF.type, rdflib.DCAT.Dataset) not in graph:
            print("    no dcat:Dataset: nothing to check")
            failed += 1
            continue
        results = check(graph, profiles, RDF_FORMATS[f.suffix] == "json-ld")
        failed += any(status.startswith("fails") for status, _, _ in results.values())
        for name, (status, _, _) in results.items():
            met[name] += status == "meets"
            print(f"    {name}: {status}")
        for name, (_, shacl, schema) in results.items():
            for sev, shape, focus, msg in shacl:
                if sev == "Violation" or (args.verbose and shape != NO_CONTENT):
                    print(f"        [{name}] {sev}: {focus}\n            {shape}: {msg}")
            for ident, path, msg in schema:
                print(f"        [{name}] Schema: {ident}\n            {path}: {msg}")
    print(f"{len(files)} files: " + ", ".join(f"{name} met by {n}" for name, n in met.items()))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
