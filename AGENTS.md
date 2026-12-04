# AGENTS.md - AI agent guidance for the CDIF profiles for DCAT

Guidance for AI coding agents working in this repository. People who want to validate DCAT records should read [README.md](README.md) and [docs/UserGuide.md](docs/UserGuide.md).

## Status

The CDIF **core** and **discovery** profiles are done. No other profile is in scope yet.

## Commands

```bash
python -m pytest tests -q                              # all tests
python -m pytest tests -q -k licence                   # one test, by name
python validate.py record.ttl                          # check a file (-v also lists warnings and info)
python validate.py ../converters/DCAT/dcatExamplesOK   # check a directory, recursively (under a minute)
```

`validate.py` reports each input against every profile, as `meets`, `fails`, `fails (core not met)` or `no discovery content`, and lists each unmet requirement tagged with its profile. It exits 1 if any input fails a profile or describes no `dcat:Dataset`.

## Layout

One directory per profile, each with the same three files, which `validate.load_profile(name)` finds by name:

- `<profile>/<profile>Rules.shacl` — the profile. Each shape restates one CDIF rule on DCAT terms, and its message ends with the CDIF property it stands for, e.g. `(CDIF: schema:name)`. New shapes use the CDIF `cdifd:` namespace with a `DCAT` / `dcat` name prefix so they cannot collide with the CDIF shapes of the same name.
- `<profile>/<profile>-frame.jsonld` — frames a graph into one tree per `dcat:Dataset`. Its context fixes the prefixes and makes the properties the schema tests `@set` containers, so they are always arrays. Only the nodes the frame names are embedded; `validate.py` frames with `embed: @never`, because embedding everything is exponential on a catalogue whose nodes refer to each other (it ran to 19 GB on the PSDI catalogue). A property frame must stay empty apart from `@embed`: any property inside it becomes a match condition and silently drops nodes that lack it.
- `<profile>/<profile>Schema.json` — repeats the required (`sh:Violation`) rules for the framed tree. It covers less than the SHACL (no catalog record, no agents); SHACL is the complete statement.

Also:

- `validate.py` — parses any input with rdflib and runs each profile's SHACL. For JSON-LD it then frames **rdflib's re-serialization of the graph**, not the source document, so the source's own context style (remote context, `@vocab`, nested contexts) does not matter to the schema check. To add a profile: add its directory, add its name to `PROFILES`, and decide its status rule in `check()`.
- `docs/UserGuide.md` — the guide for people validating records: how to run the tool, read the report and fix each failure. Its requirement tables mirror the shapes.
- `tests/` — `valid.ttl` and `valid.jsonld` are the same record, meet both profiles, and produce no results at all, not even warnings. Each test removes or changes one thing and asserts exactly which shape reports it. Add a rule by adding its test first.

## Workflows

### Add or change a rule

1. Write the test first, in `tests/test_<profile>.py`: start from the valid record, change one thing, assert which shape reports it.
2. Add or edit the shape in `<profile>/<profile>Rules.shacl`. End its message with the CDIF property it stands for.
3. If the rule is a requirement (`sh:Violation`) on the dataset or a node the frame embeds, repeat it in `<profile>/<profile>Schema.json`, and embed the node in the frame if it is not already.
4. Keep `tests/valid.ttl` and `tests/valid.jsonld` the same graph and free of any result.
5. Update the requirement tables in `docs/UserGuide.md` and, for a core requirement, the summary table in `README.md`.

### Follow a change in the CDIF source

Compare the changed `*Rules.shacl` and `*StructuredSchema.json` in the profile repository with the rules here, find the DCAT properties for any new requirement in the crosswalk tables, and apply the steps above.

### Check against real records

Run `python validate.py ../converters/DCAT/dcatExamplesOK` and convert the CDIF examples as described under [Test data](#test-data). Read the caveat about fragments under [Decisions made](#decisions-made) before drawing conclusions from the pass rate.

## How the profiles relate

- **Core** has hard requirements. A record fails core if any is missing.
- **Discovery** is core plus optional content: spatial coverage, temporal coverage, quality measurements. CDIF requires none of it; the profile only says how it is written when present. So a record meets discovery when it meets core, has at least one kind of discovery content, and that content is well formed. A core-conformant record with none is reported `no discovery content`, which is not a failure. This follows `detect_conformance.py`, which claims discovery only when a record uses a discovery property.
- The "no content" case is itself a shape, `dcatDiscoveryContentProperty`, at `sh:Info`; `validate.py` knows it by name (`NO_CONTENT`).

## Decisions made

- **CDIF requirements DCAT lacks are hard requirements here.** `dcterms:identifier` or `adms:identifier`, `dcat:landingPage` or `dcat:distribution`, a licence or rights statement, and `dcterms:modified` are each `sh:Violation`. None of the converter's fallbacks counts: not the dataset URI as identifier, not `dcterms:issued` for the modified date, not a nil URI.
- **Rights must be on the dataset**, as in CDIF. A licence only on a distribution (the usual DCAT-AP placement) does not satisfy the rule.
- **A JSON-LD document that uses a CURIE whose prefix it never declares cannot be framed** (most often `xsd:date` as a datatype) and fails the schema check with "cannot be framed". The fix is in the document. A profile's frame only trips on it if it embeds the node carrying the bad IRI, so one document can frame for core and not for discovery.
- **Variant IRIs are not normalized.** A record using the terms in `dcat-aliases.sssom.tsv` (for example Project Open Data's `dcat:identifier`) fails the rule for the standard term.
- **Not carried over from CDIF core:** the exception that lets a bundle distribution with listed parts omit its URL, the `skos:Concept` label rules, and the WebAPI rules for service type, terms of service and actions (DCAT has no counterpart the crosswalk maps).
- **Not expressible from CDIF discovery:** `schema:variableMeasured` and `schema:measurementTechnique` have no DCAT counterpart in the crosswalk, so they are neither checked nor counted as discovery content.
- **The example corpus is mostly fragments.** Most files in `dcatExamplesOK` illustrate one property and were never complete records, so its pass rate says little about the profile. No dataset there with fewer than ten properties meets core.

## Known gaps upstream

- `cdif_to_dcat.py` does not write a WebAPI's action target as `dcat:endpointURL`, so a valid CDIF record whose only distribution is a web service converts to DCAT that fails here.
- `cdif_to_dcat.py` cannot express a `time:ProperInterval` given by numeric time positions; it writes the interval's JSON into `rdfs:label` of a `dcterms:PeriodOfTime` with no bounds, which fails discovery here.
- `dcat_to_cdif.py` keeps a `dcat:accessService` given on the dataset itself (not on a distribution) as a bare reference and drops the service's description, so converted back to DCAT the service has no `dcat:endpointURL` and fails `DCATAccessServiceShape`.
- `cdif_to_dcat.py` writes a passed-through `dcat-us:` property without declaring `dcat-us` in the `@context`, so the record cannot be framed by a profile whose frame reaches it.
- Several `profile-core/examples` give `spdx:checksum` without `@type: spdx:Checksum`, which CDIF core itself requires; converted to DCAT they fail `DCATChecksumShape`.

## Goal

A **DCAT profile for CDIF**: rules that check a native DCAT record against the requirements of the CDIF profiles, without first converting it to CDIF's schema.org form.

The CDIF profiles are defined on schema.org JSON-LD, as a JSON Schema plus SHACL rules per profile. This repo restates those requirements on the corresponding DCAT classes and properties (`dcat:Dataset`, `dcat:Distribution`, `dcat:CatalogRecord`, `dcterms:title`, …). Inputs are plain W3C DCAT 3 or any of the DCAT flavours handled in `../converters/DCAT` (DCAT-AP and its HVD, Geo, mobility, Health, ML and national extensions, DCAT-US 3.0, DCAT-US 1.1 / Project Open Data).

Two validation paths, by serialization:

| Input | Checks |
|---|---|
| Turtle (or any other RDF serialization) | SHACL only |
| JSON-LD | JSON-LD framing, then JSON Schema on the framed tree, and SHACL on the graph |

Because Turtle input gets SHACL alone, **the SHACL shapes must express every requirement on their own**. The frame and JSON Schema are a second check for JSON-LD, never the only place a rule lives.

## Source material (sibling repositories)

The paths below assume the other CDIF repositories are cloned beside this one, from https://github.com/Cross-Domain-Interoperability-Framework. Nothing from them is copied into this repo; read it in place. The rules here are translated from them by hand, and there is no generator.

- **CDIF requirements to translate** — each `../profile-<name>/` repo has the profile's `*StructuredSchema.json`, `*Rules.shacl` and `*-frame.jsonld`, plus an implementation guide in Markdown. `../profile-core` and `../profile-discovery` are the base levels; the others are access, provenance, datadescription, datastructure, manifest, codelist, conceptscheme, niaid. These files are copies generated from `../metadataBuildingBlocks`, which is the real source; never edit them there to suit this repo.
- **The crosswalk** — `../converters/mappings/`:
  - `cdif-to-dcat.sssom.tsv` — one DCAT property per CDIF property, with `subject_class` (the CDIF node type the property sits on) and `transform` (the shaper that builds the DCAT value). This is the direct lookup for rewriting a CDIF property path as a DCAT one.
  - `dcat-to-cdif.sssom.tsv` — many DCAT properties to one CDIF property. Row order is precedence: for a scalar target the first row that fills it wins. Use it to find every DCAT property that can satisfy a CDIF requirement (for example `schema:identifier` from `dcterms:identifier`, else `adms:identifier`); such a requirement becomes an alternative (`sh:or` or an alternative path), not a single `sh:path`.
  - `dcat-aliases.sssom.tsv` — variant and mistyped source IRIs the converter rewrites before mapping (Project Open Data's `@vocab`-expanded terms, the transposed DCAT-US host). Records using them are common in the wild.
- **The DCAT graph shape to target** — `../converters/DCAT/cdif_to_dcat.py` writes a `dcat:Dataset`, a `dcat:CatalogRecord` whose `foaf:primaryTopic` is the dataset, and `dcat:Catalog` nodes, with distributions, agents (`foaf:`), contacts (`vcard:Kind`), places (`dcterms:Location`), periods, licences and themes as nested nodes. CDIF puts profile claims (`dcterms:conformsTo`, e.g. `https://w3id.org/cdif/core/2.0`) on the catalog record, not the dataset.
- **Where DCAT and CDIF disagree** — `../converters/DCAT/README.md`, section "What the converter does when the source is silent", lists what CDIF requires that DCAT does not (identifier, a landing page or distribution URL, licence, modified date) and the value the converter invents for each. A native DCAT record has none of those inventions, so these are the requirements most DCAT records fail. `../converters/DCAT/docs/` has requirement-coverage and DCAT-AP vs DCAT-US analyses.
- **Validation tooling to reuse** — `../validation/tools/FrameAndValidate.py` (frame then JSON Schema), `../validation/ShaclValidation/` (SHACL runner and Markdown report generator), `../validation/ConformanceValidate.py` (validates against every profile a record claims).

## Test data

- `../converters/DCAT/dcatExamplesOK/` — 238 upstream DCAT files that describe a `dcat:Dataset`, one directory per flavour, plus the 50-dataset PSDI catalogue. Real-world input in both Turtle and JSON-LD. Many examples ship in several serializations that are **not the same graph**.
- `../converters/DCAT/cdifOK/` — the same records converted to CDIF, each validating against the profile it declares (`INDEX.json` records provenance). The declared profiles are an expected verdict for the DCAT original, bearing in mind the converter filled the gaps listed above.
- Any valid CDIF record run through `python DCAT/cdif_to_dcat.py record.jsonld -o out/` (from `../converters`) yields a DCAT record that should pass, apart from the upstream gaps listed above; `../profile-*/examples/` are valid CDIF records.

## Conventions carried over from CDIF

- schema.org namespace is `http://schema.org/`, never `https://`.
- CDIF SHACL uses the prefix `cdifd: <https://cdif.org/validation/0.1/shacl#>`, and severity carries obligation: `sh:Violation` for required, `sh:Warning` / `sh:Info` for recommended. Only violations block conformance.
- Many CDIF shapes use `sh:SPARQLTarget`, which pyshacl applies only with advanced features on (`advanced=True`, or `-a` on the command line).
- Open world: properties the profile does not mention are valid. Shapes must not be closed.
- JSON-LD records declare explicit prefixes in `@context` (no `@vocab`), and a CURIE whose prefix is undeclared will not frame.
- JSON-LD framing compacts a one-element `@type` array to a string, so a JSON Schema for framed output must accept both forms.

## Environment

Developed and tested with Python 3.12. Dependencies: `pip install rdflib pyshacl jsonschema PyLD pytest`.
