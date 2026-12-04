# User guide

This guide is for someone who has DCAT records and wants to know whether they carry what the CDIF profiles require, and what to add if they do not.

- [Install](#install)
- [Run the validator](#run-the-validator)
- [Read the report](#read-the-report)
- [Core requirements](#core-requirements)
- [Discovery requirements](#discovery-requirements)
- [A record that meets both profiles](#a-record-that-meets-both-profiles)
- [Common failures and how to fix them](#common-failures-and-how-to-fix-them)
- [Use the SHACL shapes without validate.py](#use-the-shacl-shapes-without-validatepy)

## Install

You need Python 3 (developed and tested with 3.12) and four libraries:

```bash
pip install rdflib pyshacl jsonschema PyLD
```

Then clone this repository. There is nothing to build.

## Run the validator

```bash
python validate.py record.ttl                 # one file
python validate.py a.ttl b.jsonld             # several files
python validate.py path/to/records            # every record in a directory, recursively
python validate.py record.ttl -v              # also list warnings and info
```

Files are read by extension:

| Extension | Read as |
|---|---|
| `.ttl` | Turtle |
| `.rdf`, `.xml` | RDF/XML |
| `.jsonld`, `.json` | JSON-LD |

The exit status is 0 when no input fails a profile, and 1 when any input fails a profile, cannot be parsed, or describes no `dcat:Dataset`.

## Read the report

Each file gets one verdict per profile, then the requirements it does not meet:

```
incomplete.ttl
    core: fails
    discovery: fails
        [core] Violation: https://example.org/dataset/2
            dcatModifiedProperty: A dataset must give the date its content was last updated in dcterms:modified. (CDIF: schema:dateModified)
        [core] Violation: https://example.org/dataset/2
            dcatRightsProperty: A dataset must state a licence or other access or usage conditions: dcterms:license, dcterms:accessRights or dcterms:rights on the dataset itself; a licence given only on a distribution does not count. (CDIF: schema:license or schema:conditionsOfAccess)
        [discovery] Violation: https://example.org/dataset/2
            dcatTemporalValueProperty: A dcterms:temporal period must give at least one bound: dcat:startDate or dcat:endDate (or schema:startDate / schema:endDate, or time:hasBeginning / time:hasEnd, or a named era in time:intervalStartedBy / time:intervalFinishedBy). (CDIF: schema:temporalCoverage)
1 files: core met by 0, discovery met by 0
```

### Verdicts

| Verdict | Meaning |
|---|---|
| `meets` | Every requirement of the profile is satisfied. |
| `fails` | At least one requirement is not satisfied. Each is listed. |
| `fails (core not met)` | Discovery builds on core, so a record that fails core cannot meet discovery. Its discovery content, if any, is well formed. |
| `no discovery content` | Core is met, but the record has no spatial, temporal or quality content. Nothing is wrong; there is nothing for discovery to check. |

A file with several datasets gets one verdict: it meets a profile only if every dataset in it does.

### Result lines

Each result has a tag for the profile, a severity, the node it concerns, the name of the rule and a message. The message ends with the CDIF property the rule stands for.

| Severity | Meaning | Shown |
|---|---|---|
| `Violation` | A requirement. The record fails the profile. | always |
| `Warning` | A recommendation. | with `-v` |
| `Info` | A weaker recommendation. | with `-v` |
| `Schema` | For JSON-LD input only: the same requirement, reported by the JSON Schema check. | always |

A JSON-LD record that misses a requirement is usually reported twice, once as `Violation` and once as `Schema`. That is one problem, found by both checks.

## Core requirements

### Required

| What | In DCAT | Rule |
|---|---|---|
| The dataset has a URI | the `dcat:Dataset` node is an IRI, not a blank node | `DCATDatasetShape` |
| Title | `dcterms:title`, a non-empty string | `dcatTitleProperty`, `dcatTitleValueProperty` |
| Identifier | `dcterms:identifier` or `adms:identifier`. The dataset's URI does not count. | `dcatIdentifierProperty` |
| Date of last update | `dcterms:modified`. `dcterms:issued` does not stand in for it. | `dcatModifiedProperty` |
| Well-formed dates | `dcterms:modified` and `dcterms:issued` are ISO 8601: `YYYY`, `YYYY-MM`, `YYYY-MM-DD` or a date-time | `dcatDateValueProperty` |
| A way to reach the data | `dcat:landingPage` or `dcat:distribution` | `dcatAccessProperty` |
| Rights | `dcterms:license`, `dcterms:accessRights` or `dcterms:rights` on the dataset. A licence only on a distribution does not count. | `dcatRightsProperty` |
| Identifiable agents | each `dcterms:creator`, `dcterms:publisher` and `dcterms:contributor` is a URI, or a node with a name (`foaf:name`, `rdfs:label`, `skos:prefLabel` or `vcard:fn`) or a `dcterms:identifier`. A plain string is not an agent. | `dcatAgentValueProperty`, `dcatCreatorListMemberProperty` |
| Each distribution has a URL | `dcat:downloadURL` or `dcat:accessURL`, or a `dcat:accessService` with a `dcat:endpointURL` | `DCATDistributionShape`, `DCATAccessServiceShape` |
| Checksums are complete | an `spdx:checksum` value is typed `spdx:Checksum` and has `spdx:algorithm` and `spdx:checksumValue` | `DCATChecksumShape` |
| A catalog record, if there is one, is complete | a `dcat:CatalogRecord` is an IRI, names its dataset in `foaf:primaryTopic`, and has at least one `dcterms:conformsTo` IRI | `DCATCatalogRecordShape` |

### Recommended

| What | In DCAT | Severity |
|---|---|---|
| Description | `dcterms:description` | Warning |
| Keywords | `dcat:keyword`, `dcat:theme` or `dcterms:subject` | Warning |
| Creator | `dcterms:creator` | Warning |
| A catalog record for the dataset | a `dcat:CatalogRecord` whose `foaf:primaryTopic` is the dataset | Warning |
| The standard a distribution follows | `dcterms:conformsTo` on the distribution | Warning |
| A well-formed qualified relation | on a `dcat:Relationship`, one `dcterms:relation` and a `dcat:hadRole` | Warning |
| A way to contact someone | `vcard:hasEmail` or `vcard:hasURL` on the `dcat:contactPoint` | Info |
| A description of a data service | `dcat:endpointDescription` | Info |

## Discovery requirements

CDIF discovery requires nothing beyond core. It adds optional content, and rules for how that content is written. A record meets discovery when it meets core, has at least one of the three kinds of content below, and that content is well formed.

| Content | In DCAT | Rules |
|---|---|---|
| Spatial coverage | `dcterms:spatial`, or the DCAT-US `dcat-us:geographicBoundingBox` | `dcat:bbox` and `dcat:centroid` must be literals, for example a WKT string. A DCAT-US bounding box must give all four bounds, latitudes within -90 to 90 and longitudes within -180 to 180. |
| Temporal coverage | `dcterms:temporal` | A period must give at least one of `dcat:startDate` and `dcat:endDate`, as ISO 8601 dates. A bound that is not a calendar date may be given in OWL-Time: `time:hasBeginning` / `time:hasEnd`, or a named era in `time:intervalStartedBy` / `time:intervalFinishedBy`. A period may also be a string such as `2020-01-01/2024-12-31`. |
| Quality measurements | `dqv:hasQualityMeasurement` | Each measurement must name its metric in `dqv:isMeasurementOf` and give a literal `dqv:value`. |

Recommended, as warnings: a place should be identified by a URI, a name, an identifier or a geometry; a temporal string should be an ISO 8601 date or an interval of dates.

CDIF discovery also covers measured variables and measurement technique. DCAT has no equivalent, so they are not checked here.

## A record that meets both profiles

This is [`tests/valid.ttl`](../tests/valid.ttl). The same record in JSON-LD is [`tests/valid.jsonld`](../tests/valid.jsonld). It produces no results at all, not even warnings.

```turtle
@prefix dcat: <http://www.w3.org/ns/dcat#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix gsp: <http://www.opengis.net/ont/geosparql#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

<https://example.org/dataset/1> a dcat:Dataset ;
    dcterms:title "Example dataset"@en ;
    dcterms:description "A dataset that meets every CDIF core requirement." ;
    dcterms:identifier "https://doi.org/10.1234/example" ;
    dcterms:modified "2025-03-01"^^xsd:date ;
    dcterms:license <https://creativecommons.org/licenses/by/4.0/> ;
    dcterms:creator [ a foaf:Person ; foaf:name "Ada Example" ] ;
    dcat:keyword "example" ;
    dcat:landingPage <https://example.org/dataset/1/about> ;
    dcterms:spatial [ a dcterms:Location ;
            rdfs:label "North Sea" ;
            dcat:bbox "POLYGON((-4 51,9 51,9 61,-4 61,-4 51))"^^gsp:wktLiteral ] ;
    dcterms:temporal [ a dcterms:PeriodOfTime ;
            dcat:startDate "2020-01-01"^^xsd:date ;
            dcat:endDate "2024-12-31"^^xsd:date ] ;
    dcat:distribution [ a dcat:Distribution ;
            dcat:downloadURL <https://example.org/dataset/1/data.csv> ;
            dcterms:conformsTo <https://www.rfc-editor.org/rfc/rfc4180> ] .

<https://example.org/record/1> a dcat:CatalogRecord ;
    foaf:primaryTopic <https://example.org/dataset/1> ;
    dcterms:conformsTo <https://example.org/a-metadata-profile> .
```

## Common failures and how to fix them

**"A dataset must give the date its content was last updated in dcterms:modified."**
Add `dcterms:modified`. Having `dcterms:issued` is not enough: the publication date and the date of last update are different facts, even when they happen to be the same day.

**"A dataset must state a licence or other access or usage conditions ... on the dataset itself."**
DCAT-AP usually puts `dcterms:license` on each distribution. CDIF asks for the rights statement on the dataset. Add `dcterms:license`, `dcterms:accessRights` or `dcterms:rights` to the dataset; you can keep the one on the distribution too.

**"A dataset must give an identifier in dcterms:identifier or adms:identifier; its URI alone does not count."**
Add `dcterms:identifier`. Its value can be the same string as the dataset's URI, or a DOI or other persistent identifier.

**"A dcat:Dataset must be identified by a URI (IRI), not a blank node."**
The dataset has no `@id` (JSON-LD) or is written as `[ ... ]` (Turtle). Give it a URI. Project Open Data `data.json` files have this problem throughout: they give each dataset an `identifier` but no `@id`.

**"Each dcterms:creator, dcterms:publisher and dcterms:contributor must be an agent ... a plain string is not an agent."**
Replace `dcterms:publisher "My Agency"` with a node: `dcterms:publisher [ a foaf:Organization ; foaf:name "My Agency" ]`, or with the organization's URI.

**"A distribution must give a URL that gets the data."**
Add `dcat:downloadURL` or `dcat:accessURL` to the distribution.

**"A dcterms:temporal period must give at least one bound."**
The record has a `dcterms:PeriodOfTime` with no bound. Add `dcat:startDate`, `dcat:endDate` or both; for a bound that is not a calendar date, use the OWL-Time properties listed under [Discovery](#discovery-requirements).

**"cannot be framed: ... IRI confused with prefix"** (JSON-LD only)
The document uses a prefix it never declares, most often `xsd:` in `"@type": "xsd:date"`. Add the prefix to the document's `@context`, for example `"xsd": "http://www.w3.org/2001/XMLSchema#"`. If the context is a remote URL, make `@context` a list: the URL, then an object with the declaration.

**"no dcat:Dataset: nothing to check"**
Nothing in the file is typed `dcat:Dataset`. Either the file describes something else (a catalogue only, a data service, a vocabulary), or the type is written with a different IRI. Check that the `dcat` prefix is `http://www.w3.org/ns/dcat#`.

**A required property is present but still reported missing**
The property is probably written with a different IRI from the standard one, so it is not recognized. Check the prefixes: `dcterms` must be `http://purl.org/dc/terms/` and `dcat` must be `http://www.w3.org/ns/dcat#`. The validator does not correct variant or mistyped IRIs.

**Every example from a specification fails**
The examples that accompany DCAT-AP, DCAT-US and similar specifications mostly illustrate one property each and were never meant to be complete records. Their failing says nothing about your own records.

## Use the SHACL shapes without validate.py

The shapes work with any SHACL processor that supports SHACL Advanced Features, which they need for `sh:SPARQLTarget`. With pyshacl:

```bash
python -m pyshacl -s core/coreRules.shacl -a -f human record.ttl
python -m pyshacl -s discovery/discoveryRules.shacl -a -f human record.ttl
```

Three things to know when running the shapes this way:

- **The `-a` flag is essential.** Without it the rules on the dataset itself are silently skipped, and a record missing its title, identifier, date or licence is not reported.
- **"Conforms: False" does not mean the profile is failed.** pyshacl reports it for any result, including warnings and info. Look at the severity of each result: only `sh:Violation` is a requirement.
- **The discovery shapes do not include the core rules.** Run both files to check both profiles. A dataset with no discovery content gets an `sh:Info` result from `dcatDiscoveryContentProperty`; that is the "no discovery content" case, not a failure.
