# Test summary: DCAT records against CDIF core and discovery

How two sets of DCAT records fare when checked against the CDIF core and discovery profiles:

1. [The converters example corpus](#1-the-converters-example-corpus) (`converters/DCAT/dcatExamplesOK`): 8 of 238 meet core (3%). Most files are specification fragments.
2. [Records harvested from public catalogues](#2-records-harvested-from-public-catalogues) (`examples/`): 67 of 217 meet core (31%). These are full records as catalogues publish them.

Both were run on 2026-12-05 with cdif-dcat `495d9ad`.

## 1. The converters example corpus

- **Run:** `python validate.py ../converters/DCAT/dcatExamplesOK`
- **Version of the corpus:** converters `7d5691a`

### Result

Of 240 files, 238 were checked: **8 meet CDIF core (3%)** and **7 of those also meet discovery**. The eighth has no discovery content, which is not a failure.

Two files were not checked:

- `INDEX.json` is the corpus index, not a DCAT record.
- `11-dcat-us-1.1-pod/real-world/missing-catalog.data.json` cannot be parsed: its context reference resolves to a local path that does not exist.

### By flavour

| Flavour | Files | Meet core | Meet discovery |
|---|---|---|---|
| DCAT-AP (`01-dcat-ap`) | 60 | 3 | 2 |
| GeoDCAT-AP | 2 | 0 | 0 |
| mobilityDCAT-AP 1.1.0 | 5 | 0 | 0 |
| HealthDCAT-AP | 4 | 1 | 1 |
| MLDCAT-AP 3.1.0 | 8 | 0 | 0 |
| National profiles | 49 | 3 | 3 |
| DCAT-US 3.0 | 101 | 1 | 1 |
| DCAT-US 1.1 / Project Open Data | 8 checked (of 9) | 0 | 0 |
| PSDI catalogue | 1 | 0 | 0 |

All eight passing files are Turtle (6) or RDF/XML (2). None of the 94 JSON-LD files checked meets core; none failed to frame.

### Why records fail core

Almost every failure is one of the four things CDIF requires and DCAT does not:

| Requirement | Rule | Files failing |
|---|---|---|
| Licence or rights statement on the dataset | `dcatRightsProperty` | 213 |
| Date of last update (`dcterms:modified`) | `dcatModifiedProperty` | 197 |
| Identifier | `dcatIdentifierProperty` | 171 |
| Landing page or distribution | `dcatAccessProperty` | 143 |

117 files miss all four, which is the mark of a fragment illustrating one property.

The other rules fail far less often:

| Rule | What is wrong | Files |
|---|---|---|
| `DCATDistributionShape` | a distribution has no URL | 23 |
| `dcatTitleProperty` | no title | 13 |
| `DCATCatalogRecordShape` | catalog record incomplete | 12 |
| `DCATDatasetShape` | the dataset is a blank node (mostly Project Open Data) | 9 |
| `dcatAgentValueProperty` | an agent is not identifiable | 8 |
| `dcatDateValueProperty` | a date is malformed | 2 |
| `DCATAccessServiceShape` | a service has no endpoint | 1 |
| `DCATChecksumShape` | a checksum is untyped | 1 |

Discovery's own rules fail in four files, all of which also fail core: two on quality measurements, two on temporal bounds.

### Near misses

18 files fail exactly one core rule. Twelve of them lack only a rights statement on the dataset, typically because the licence sits on the distribution. Five Project Open Data files fail only because the dataset has no URI.

### Files that meet core

- `01-dcat-ap/real-world/dataset.rdf`
- `01-dcat-ap/real-world/dataset_gob_es.ttl` (no discovery content)
- `01-dcat-ap/real-world/dataset_gov_de.rdf`
- `04-healthdcat-ap/healthDCATAP_RDF_template.ttl`
- `07-national-profiles/es-dcat-ap-es/ttl/1.0.0/E_DCAT-AP-ES_Catalog_HVD_full.ttl`
- `07-national-profiles/es-dcat-ap-es/ttl/1.0.0/E_DCAT-AP-ES_Catalog_NSIP.ttl`
- `07-national-profiles/es-dcat-ap-es/ttl/1.0.0/E_DCAT-AP-ES_full.ttl`
- `10-dcat-us-3.0/rdf/example1-dcat-us-3.0.ttl`

### Reading the pass rate

The 3% says more about the corpus than about DCAT: most files are specification examples for a single property, never complete records. The files that pass are the full-record templates and real catalogue entries.

## 2. Records harvested from public catalogues

- **Run:** `python validate.py examples`
- **Records:** 219, sampled at random on 2026-12-05 from 15 catalogue APIs, in `examples/`, one folder per catalogue. `examples/SOURCES.json` gives the URL each file was fetched from. Feeds that return a whole catalogue were split into one file per dataset.

### Result

Of 219 records, 217 were checked: **67 meet CDIF core (31%)** and **41 of those also meet discovery**. Of the other 26, 25 have no discovery content and one breaks a discovery rule.

Two records were not checked:

- `zenodo.org/24868610.rdf` is malformed RDF/XML and cannot be parsed.
- `data.europa.eu/bev-at__3ebf4590-e670-448c-ac38-5a04c7d96307.ttl` describes no `dcat:Dataset`.

`SOURCES.json` is also reported as having no `dcat:Dataset`; it is the index, not a record.

### By catalogue

| Catalogue | DCAT flavour | How a record is fetched | Records | Meet core | Meet discovery |
|---|---|---|---|---|---|
| data.europa.eu (40 member catalogues) | DCAT-AP, Turtle | `/api/hub/repo/datasets/{id}.ttl` | 78 checked (of 79) | 21 | 18 |
| govdata.de | DCAT-AP.de, Turtle | CKAN `/dataset/{name}.ttl` | 10 | 8 | 8 |
| opendata.dc.gov (ArcGIS Hub) | DCAT-AP 2.1.1, JSON-LD | `/api/feed/dcat-ap/2.1.1.json` | 10 | 9 | 9 |
| data.gouv.fr | DCAT-AP, Turtle | `/api/1/datasets/{id}/rdf.ttl` | 10 | 8 | 4 |
| dados.gov.pt | DCAT-AP, Turtle | same software as data.gouv.fr | 10 | 8 | 1 |
| zenodo.org | DCAT-AP, RDF/XML | `/records/{id}/export/dcat-ap` | 9 checked (of 10) | 6 | 0 |
| dataportal.se | DCAT-AP-SE, Turtle | EntryStore `?recursive=dcat` | 10 | 5 | 0 |
| data.gov.ie | DCAT-AP, Turtle | CKAN `/dataset/{name}.ttl` | 10 | 1 | 1 |
| datos.gob.es | DCAT-AP-ES, Turtle | `/apidata/catalog/dataset.ttl` | 10 | 1 | 0 |
| data.public.lu | DCAT-AP, Turtle | same software as data.gouv.fr | 10 | 0 | 0 |
| open.canada.ca | DCAT, Turtle | CKAN `/dataset/{id}.ttl` | 10 | 0 | 0 |
| data.gov.au | DCAT, Turtle | CKAN `/dataset/{name}.ttl` | 10 | 0 | 0 |
| energy.gov | DCAT-US 1.1, JSON | `/data.json` | 10 | 0 | 0 |
| healthdata.gov (Socrata) | DCAT-US 1.1, JSON | `/data.json` | 10 | 0 | 0 |
| data.transportation.gov (Socrata) | DCAT-US 1.1, JSON | `/data.json` | 10 | 0 | 0 |

Within data.europa.eu, the 21 records that meet core come from 11 of the 40 member catalogues. No catalogue gave a mixed result: its sampled records either all meet core or all fail.

### Why records fail core

| Requirement | Rule | Records failing |
|---|---|---|
| Licence or rights statement on the dataset | `dcatRightsProperty` | 101 |
| Date of last update (`dcterms:modified`) | `dcatModifiedProperty` | 34 |
| Identifier | `dcatIdentifierProperty` | 32 |
| The dataset has a URI | `DCATDatasetShape` | 30 |
| Landing page or distribution | `dcatAccessProperty` | 18 |
| A checksum is typed | `DCATChecksumShape` | 3 |
| Dates are well formed | `dcatDateValueProperty` | 3 |
| Title | `dcatTitleProperty` | 3 |
| A distribution has a URL | `DCATDistributionShape` | 2 |
| Catalog record is complete | `DCATCatalogRecordShape` | 2 |
| Agents are identifiable | `dcatAgentValueProperty` | 1 |

- **Rights** is the dominant failure. In 45 of the 101 records the licence or rights statement is on a distribution only, the usual DCAT-AP placement; in the other 56 none was found on the dataset or its distributions.
- **Dataset has no URI** covers every DCAT-US 1.1 record: `data.json` datasets are blank nodes. For 21 of the 30 this is the only failure.
- **Discovery's own rules** fail in four records, all on temporal bounds; three of them also fail core.

### Near misses

96 of the 150 failing records miss exactly one core rule: rights (63), dataset URI (21), modified date (5), identifier (4), landing page or distribution (2), distribution URL (1).

### Catalogues tried that gave no records

- **opendata.swiss** refuses automated requests (403).
- **catalog.data.gov**: the CKAN search API returned 404.
- **dati.gov.it, data.overheid.nl, data.gov.uk, b2find.eudat.eu**: CKAN answers, but there is no per-dataset DCAT at `/dataset/{name}.ttl`.
- **EEA's GeoNetwork catalogue** returned 503.
- No live catalogue serving **DCAT-US 3.0** was found.

### Reading the pass rate

The sample is small (about ten records per catalogue, two per data.europa.eu member catalogue), so the per-catalogue figures show a pattern, not a rate. The pattern is consistent within a catalogue because its records come from one template: a catalogue that puts the licence on the distribution fails the rights rule for every record.
