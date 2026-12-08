"""Harvest a random sample of DCAT records from public catalogue APIs.

    python examples/harvest.py <output directory>

Writes about ten records per catalogue to <output directory>/<catalogue>/ and
the URL each came from to <output directory>/SOURCES.json. Every email address
in a record is replaced with masked-NN@example.org. The catalogues change, so a
new run fetches different records; examples/ holds the run of 2026-12-05, in
which only the addresses that name a person were replaced, chosen by hand.
Needs the requests package.
"""
import json, pathlib, random, re, sys, time, warnings
warnings.filterwarnings("ignore")
import requests
OUT = pathlib.Path(sys.argv[1]); N = 10; random.seed(7)
S = requests.Session(); S.headers["User-Agent"] = "dcat-harvest-test/0.1"
LOG = []
def get(u, **k):
    time.sleep(0.3)
    try:
        r = S.get(u, timeout=60, **k)
        return r if r.status_code == 200 else None
    except Exception as e:
        return None
EMAIL = re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
MASKED = {}
def mask(content):
    """Replace every email address; a script cannot tell a person's address from an office's."""
    return EMAIL.sub(lambda m: MASKED.setdefault(m.group(0).lower(), b"masked-%02d@example.org" % (len(MASKED) + 1)), content)
def save(src, name, ext, content, url):
    if content is None or len(content) > 1_500_000: return False
    d = OUT / src; d.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name))[:80]
    (d / f"{name}.{ext}").write_bytes(mask(content if isinstance(content, bytes) else content.encode("utf-8")))
    LOG.append({"source": src, "file": f"{src}/{name}.{ext}", "url": url}); return True
def ckan(src, base):
    r = get(base + "/api/3/action/package_list"); names = r.json()["result"] if r else []
    for n in random.sample(names, min(N + 4, len(names)))[:N + 4]:
        if sum(1 for l in LOG if l["source"] == src) >= N: break
        u = f"{base}/dataset/{n}.ttl"; r = get(u)
        if r is not None and "turtle" in r.headers.get("content-type", ""): save(src, n, "ttl", r.content, u)
def udata(src, base):
    r = get(base + "/api/1/datasets/?page_size=1"); total = r.json()["total"] if r else 0
    for page in random.sample(range(1, min(total, 5000)), N + 4):
        if sum(1 for l in LOG if l["source"] == src) >= N: break
        r = get(f"{base}/api/1/datasets/?page_size=1&page={page}")
        if r is None or not r.json()["data"]: continue
        i = r.json()["data"][0]["id"]; u = f"{base}/api/1/datasets/{i}/rdf.ttl"; r = get(u)
        if r is not None: save(src, i, "ttl", r.content, u)
def europa():
    cats = get("https://data.europa.eu/api/hub/search/catalogues").json()
    for c in cats[::3]:
        f = requests.utils.quote(json.dumps({"catalog": [c]}))
        r = get(f"https://data.europa.eu/api/hub/search/search?filter=dataset&limit=2&page={random.randint(0, 20)}&includes=id&facets={f}")
        if r is None: continue
        for hit in r.json()["result"]["results"]:
            u = f"https://data.europa.eu/api/hub/repo/datasets/{hit['id']}.ttl"; r2 = get(u)
            if r2 is not None: save("data.europa.eu", f"{c}__{hit['id']}", "ttl", r2.content, u)
def zenodo():
    r = get(f"https://zenodo.org/api/records?type=dataset&size={N}&page={random.randint(1, 50)}")
    for h in (r.json()["hits"]["hits"] if r else []):
        u = f"https://zenodo.org/records/{h['id']}/export/dcat-ap"; r2 = get(u)
        if r2 is not None: save("zenodo.org", h["id"], "rdf", r2.content, u)
def sweden():
    q = "https://admin.dataportal.se/store/search?type=solr&query=rdfType:http%5C%3A%2F%2Fwww.w3.org%2Fns%2Fdcat%23Dataset&format=application/json"
    for off in random.sample(range(0, 5000), N):
        r = get(f"{q}&limit=1&offset={off}")
        try: c = r.json()["resource"]["children"][0]
        except Exception: continue
        u = f"https://admin.dataportal.se/store/{c['contextId']}/metadata/{c['entryId']}?recursive=dcat&format=text/turtle"; r2 = get(u)
        if r2 is not None: save("dataportal.se", f"{c['contextId']}_{c['entryId']}", "ttl", r2.content, u)
def spain():
    for page in random.sample(range(0, 3000), N):
        u = f"https://datos.gob.es/apidata/catalog/dataset.ttl?_pageSize=1&_page={page}"; r = get(u)
        if r is not None: save("datos.gob.es", f"page{page}", "ttl", r.content, u)
def feed(src, url, ext="json"):
    """A catalogue feed in one document: write one document per dataset, keeping the catalogue wrapper."""
    r = get(url)
    if r is None: return
    doc = r.json(); key = "dataset" if "dataset" in doc else "dcat:dataset"
    ds = doc.get(key) or []
    for i, d in enumerate(random.sample(ds, min(N, len(ds)))):
        one = {k: v for k, v in doc.items() if k != key}; one[key] = [d]
        save(src, f"{i:02d}_{d.get('identifier') or d.get('dct:identifier') or d.get('@id') or i}", ext, json.dumps(one, indent=1, ensure_ascii=False), url)
jobs = [("data.europa.eu", europa), ("zenodo.org", zenodo), ("dataportal.se", sweden), ("datos.gob.es", spain),
        ("data.gov.ie", lambda: ckan("data.gov.ie", "https://data.gov.ie")),
        ("govdata.de", lambda: ckan("govdata.de", "https://ckan.govdata.de")),
        ("open.canada.ca", lambda: ckan("open.canada.ca", "https://open.canada.ca/data")),
        ("data.gov.au", lambda: ckan("data.gov.au", "https://data.gov.au/data")),
        ("data.gouv.fr", lambda: udata("data.gouv.fr", "https://www.data.gouv.fr")),
        ("data.public.lu", lambda: udata("data.public.lu", "https://data.public.lu")),
        ("dados.gov.pt", lambda: udata("dados.gov.pt", "https://dados.gov.pt")),
        ("energy.gov", lambda: feed("energy.gov", "https://www.energy.gov/data.json")),
        ("healthdata.gov", lambda: feed("healthdata.gov", "https://healthdata.gov/data.json")),
        ("data.transportation.gov", lambda: feed("data.transportation.gov", "https://data.transportation.gov/data.json")),
        ("opendata.dc.gov", lambda: feed("opendata.dc.gov", "https://opendata.dc.gov/api/feed/dcat-ap/2.1.1.json", "jsonld"))]
for name, job in jobs:
    try: job()
    except Exception as e: print("FAILED", name, type(e).__name__, e, flush=True)
    print(name, sum(1 for l in LOG if l["source"] == name), flush=True)
(OUT / "SOURCES.json").write_text(json.dumps(LOG, indent=1), encoding="utf-8")
