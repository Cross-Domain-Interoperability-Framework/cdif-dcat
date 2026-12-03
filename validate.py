#!/usr/bin/env python3
"""Validate DCAT records against the CDIF core requirements.

Every input is checked with the SHACL shapes. A JSON-LD input is also framed
and each dcat:Dataset in it checked against the JSON Schema.

    python validate.py record.ttl
    python validate.py catalog.jsonld -v
    python validate.py some/directory

Exit status is 1 if any input has a SHACL violation or a schema error, or
describes no dcat:Dataset.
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

HERE = Path(__file__).resolve().parent / "core"
RDF_FORMATS = {".ttl": "turtle", ".rdf": "xml", ".xml": "xml", ".jsonld": "json-ld", ".json": "json-ld"}
SEVERITIES = {SH.Violation: "Violation", SH.Warning: "Warning", SH.Info: "Info"}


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
    # Only what the frame names is embedded (distributions); every other
    # node stays a reference. Embedding everything is exponential on a catalogue whose
    # datasets, catalogs and agents refer to each other.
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("inputs", nargs="+", help="DCAT files (.ttl, .rdf, .xml, .jsonld, .json) or directories")
    ap.add_argument("-v", "--verbose", action="store_true", help="also list warnings and info results")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")    # record text is not limited to the console's code page

    shapes = rdflib.Graph().parse(HERE / "coreRules.shacl", format="turtle")
    frame = json.loads((HERE / "core-frame.jsonld").read_text(encoding="utf-8"))
    validator = Draft202012Validator(json.loads((HERE / "coreSchema.json").read_text(encoding="utf-8")))

    files = []
    for p in map(Path, args.inputs):
        files += sorted(f for f in p.rglob("*") if f.suffix in RDF_FORMATS) if p.is_dir() else [p]

    failed = 0
    for f in files:
        try:
            graph = rdflib.Graph().parse(f, format=RDF_FORMATS[f.suffix])
        except Exception as e:
            print(f"ERROR {f}: cannot parse: {e}")
            failed += 1
            continue
        if (None, rdflib.RDF.type, rdflib.DCAT.Dataset) not in graph:
            print(f"NONE {f}  (no dcat:Dataset: nothing to check)")
            failed += 1
            continue
        shacl = shacl_results(graph, shapes)
        schema = schema_results(graph, frame, validator) if RDF_FORMATS[f.suffix] == "json-ld" else []
        violations = [r for r in shacl if r[0] == "Violation"]
        bad = bool(violations or schema)
        failed += bad
        others = len(shacl) - len(violations)
        print(f"{'FAIL' if bad else 'OK  '} {f}  ({len(violations)} violations, {others} warnings/info"
              + (f", {len(schema)} schema errors)" if RDF_FORMATS[f.suffix] == "json-ld" else ")"))
        for sev, name, focus, msg in shacl:
            if sev == "Violation" or args.verbose:
                print(f"    {sev}: {focus}\n        {name}: {msg}")
        for ident, path, msg in schema:
            print(f"    Schema: {ident}\n        {path}: {msg}")
    print(f"{len(files)} files, {len(files) - failed} pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
