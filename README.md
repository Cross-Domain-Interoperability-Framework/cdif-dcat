# CDIF profiles for DCAT

Validation rules and a tool that report whether a [DCAT](https://www.w3.org/TR/vocab-dcat-3/) record carries the information needed to meet the [CDIF](https://cross-domain-interoperability-framework.github.io/cdifbook/) (Cross-Domain Interoperability Framework) profiles.

CDIF defines its profiles on schema.org JSON-LD. Many catalogues publish DCAT instead. This repository restates the CDIF requirements on DCAT classes and properties, so a DCAT record can be checked as it is, without converting it first.

Two profiles are covered:

- **CDIF core** — the base level every CDIF record must meet.
- **CDIF discovery** — core plus spatial coverage, temporal coverage and quality measurements.

Input can be Turtle, RDF/XML or JSON-LD, in plain W3C DCAT 3 or any profile built on it (DCAT-AP and its extensions, DCAT-US 3.0).

## Quick start

```bash
pip install rdflib pyshacl jsonschema PyLD
python validate.py tests/valid.ttl
```

```
tests\valid.ttl
    core: meets
    discovery: meets
1 files: core met by 1, discovery met by 1
```

Pass a file, several files or a directory. A record that falls short gets one line per unmet requirement, naming the dataset, the rule and the CDIF property the rule stands for:

```
incomplete.ttl
    core: fails
    discovery: fails
        [core] Violation: https://example.org/dataset/2
            dcatModifiedProperty: A dataset must give the date its content was last updated in dcterms:modified. (CDIF: schema:dateModified)
```

See the [user guide](docs/UserGuide.md) for how to read the report and how to fix each kind of failure.

## What CDIF core requires of a DCAT dataset

| Requirement | DCAT |
|---|---|
| A URI for the dataset | the dataset node is an IRI, not a blank node |
| A title | `dcterms:title` |
| An identifier | `dcterms:identifier` or `adms:identifier` |
| The date of last update | `dcterms:modified` |
| A way to reach the data | `dcat:landingPage` or `dcat:distribution` |
| A licence or other rights statement | `dcterms:license`, `dcterms:accessRights` or `dcterms:rights`, on the dataset |

Each distribution must also give a URL, and each creator, publisher and contributor must be an identifiable agent. A description, keywords, a creator and a catalog record are recommended. The [user guide](docs/UserGuide.md#core-requirements) has the full list.

DCAT itself requires none of these, so a record can be valid DCAT and still not meet CDIF core.

## How it works

Each profile is three files:

| File | Role |
|---|---|
| `<profile>/<profile>Rules.shacl` | SHACL shapes. The complete statement of the profile. |
| `<profile>/<profile>-frame.jsonld` | JSON-LD frame that turns a graph into one tree per dataset. |
| `<profile>/<profile>Schema.json` | JSON Schema for the framed tree. Repeats the required rules. |

- **Turtle and RDF/XML** are checked with the SHACL shapes.
- **JSON-LD** is checked with the SHACL shapes, then framed and checked with the JSON Schema as well.

The SHACL shapes can be used on their own with any SHACL processor that supports SHACL Advanced Features (the shapes use `sh:SPARQLTarget`):

```bash
python -m pyshacl -s core/coreRules.shacl -a -f human record.ttl
```

## Repository contents

```
core/           CDIF core: SHACL shapes, frame, JSON Schema
discovery/      CDIF discovery: SHACL shapes, frame, JSON Schema
validate.py     checks files against every profile and reports per profile
tests/          a valid record in Turtle and JSON-LD, and one test per rule
examples/       DCAT records harvested from public catalogues, and the script that fetched them
docs/           user guide, and a test summary for the example records
AGENTS.md       guidance for AI coding agents working in this repository
```

Run the tests with `python -m pytest tests -q`.

## Example records

`examples/` holds 219 DCAT records sampled in December 2026 from 15 public catalogue APIs, one folder per catalogue: data.europa.eu, national portals in Europe, Canada and Australia, Zenodo, and three United States `data.json` feeds. `examples/SOURCES.json` gives the URL each file was fetched from, and `examples/harvest.py` is the script that fetched them. The records belong to their publishers; `examples/ATTRIBUTION.md` lists each catalogue's reuse terms and the attribution it requires.

```bash
python validate.py examples
```

About a third of these records meet CDIF core. The [test summary](docs/CorpusTestSummary.md) gives the results by catalogue and by rule.

## Limits

- **Variant IRIs are not normalized.** A record that uses a non-standard term for a required property (for example Project Open Data's `dcat:identifier` in place of `dcterms:identifier`) fails the rule for the standard term.
- **Some CDIF content has no DCAT form.** Measured variables and measurement technique, part of CDIF discovery, are not checked.
- **Only core and discovery.** The other CDIF profiles (data description, provenance and others) are not covered.

## Related repositories

- [profile-core](https://github.com/Cross-Domain-Interoperability-Framework/profile-core) and [profile-discovery](https://github.com/Cross-Domain-Interoperability-Framework/profile-discovery) — the CDIF profiles these rules are translated from.
- [converters](https://github.com/Cross-Domain-Interoperability-Framework/converters) — converts DCAT to CDIF and back; its mapping tables are the crosswalk used here, and its `DCAT/dcatExamplesOK` folder is a corpus of real DCAT examples.
- [validation](https://github.com/Cross-Domain-Interoperability-Framework/validation) — validation tools for CDIF's own schema.org JSON-LD.
- [metadataBuildingBlocks](https://github.com/Cross-Domain-Interoperability-Framework/metadataBuildingBlocks) — the source of the CDIF schemas and SHACL rules.

## License

See [LICENSE](LICENSE).
