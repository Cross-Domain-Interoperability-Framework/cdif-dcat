# Sources and attribution for the example records

The records in this folder are metadata published by the public catalogues below. They were fetched on 2026-12-05 by `harvest.py`, and `SOURCES.json` gives the URL of every file. Each catalogue's folder carries its host name.

The records are unchanged, with two exceptions. Email addresses that name a person were replaced with `person-NN@example.org` (see [Personal data](#personal-data)). And the four catalogues that publish a single feed for the whole catalogue (energy.gov, healthdata.gov, data.transportation.gov, opendata.dc.gov) were split into one file per dataset, each keeping the feed's catalogue wrapper and reformatted as indented JSON. No other value was edited.

The publishers of these records do not endorse this repository or the validation results reported for their records. The records remain the work of their publishers, and the terms below, not this repository's licence, govern their reuse.

The terms were read from each catalogue's web pages in December 2026. None of the catalogues states a licence in its DCAT output. This is a reading of published terms, not legal advice; check the catalogue's current terms before reusing its records.

## Catalogues that require attribution

| Folder | Catalogue | Terms | Attribution |
|---|---|---|---|
| `data.gov.ie` | Ireland's Open Data Portal, https://data.gov.ie | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Contains Irish Public Sector Data licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) licence. |
| `dados.gov.pt` | Portal de dados abertos da Administração Pública, https://dados.gov.pt | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Source: dados.gov.pt, and the organisation named as publisher in each record. |
| `data.gouv.fr` | Plateforme ouverte des données publiques françaises, https://www.data.gouv.fr | [Licence Ouverte / Open Licence 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | Source: data.gouv.fr, and the organisation named as publisher in each record; data as of 2026-12-05. |
| `data.gov.au` | data.gov.au, Australian Government, https://data.gov.au | [CC BY 3.0 Australia](https://creativecommons.org/licenses/by/3.0/au/) | Each record names its organisation, jurisdiction and dataset title; sourced on 2026-12-05 from the URL given in `SOURCES.json`. |
| `open.canada.ca` | Open Government Portal, Government of Canada, https://open.canada.ca | [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada) | Contains information licensed under the Open Government Licence – Canada. |
| `datos.gob.es` | datos.gob.es, Gobierno de España, https://datos.gob.es | [Reuse conditions of datos.gob.es](https://datos.gob.es/en/aviso-legal) | Source: datos.gob.es, and the body named as publisher in each record. Each record keeps its date of last update and its reuse conditions as published. |

## Catalogues that waive rights or are in the public domain

| Folder | Catalogue | Terms |
|---|---|---|
| `data.europa.eu` | data.europa.eu, Publications Office of the European Union, https://data.europa.eu | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) for the portal's metadata |
| `zenodo.org` | Zenodo, CERN, https://zenodo.org | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) for metadata, except email addresses |
| `dataportal.se` | Sveriges dataportal, https://www.dataportal.se | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), which the Swedish DCAT-AP profile requires of every harvested catalogue |
| `govdata.de` | GovData, https://www.govdata.de | [Datenlizenz Deutschland – Zero – Version 2.0](https://www.govdata.de/dl-de/zero-2-0), stated on the portal's metadata catalogue |
| `data.public.lu` | Portail Open Data du Luxembourg, https://data.public.lu | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) for the site's content |
| `opendata.dc.gov` | Open Data DC, District of Columbia, https://opendata.dc.gov | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Credit requested: data retrieved from the Open Data DC catalog. |
| `energy.gov` | U.S. Department of Energy, https://www.energy.gov | Public domain as United States government information. Acknowledgement requested: source, U.S. Department of Energy. |

## Catalogues that state no terms

| Folder | Catalogue | Note |
|---|---|---|
| `healthdata.gov` | U.S. Department of Health and Human Services, https://healthdata.gov | No licence or public-domain statement found. Works of the United States government are generally in the public domain in the United States. |
| `data.transportation.gov` | U.S. Department of Transportation, https://data.transportation.gov | As above. |

## Personal data

Many records carry the contact email address their publisher put in the metadata. The Irish and Canadian licences do not cover personal data, and Zenodo's waiver does not cover email addresses.

The 19 addresses that name a person, in 18 files, were replaced with addresses of the form `person-NN@example.org`, the same replacement wherever one address recurs. Addresses of an office, a service or a shared mailbox (`info@`, `opendata@` and the like) are kept as published. The names of people, where a record gives them as a contact, creator or publisher, are also kept. The replacement does not change any record's validation result.
