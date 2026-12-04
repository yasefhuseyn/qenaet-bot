import requests, json
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "az"}
B = "https://consumer-api.wolt.com"
def j(u):
    r = requests.get(u, headers=UA, timeout=40)
    print("GET", u[-90:], r.status_code, len(r.text))
    return r.json() if r.status_code == 200 else {}
slug = "bazarstore-khirdalan"
a = j(f"{B}/consumer-api/consumer-assortment/v1/venues/slug/{slug}/assortment")
print("KEYS", list(a.keys()))
cats = a.get("categories") or []
print("NCATS", len(cats), "ITEMS_top", len(a.get("items") or []))
for c in cats[:3]: print("CAT", json.dumps(c, ensure_ascii=False)[:300])
its = a.get("items") or []
for it in its[:2]: print("ITEM", json.dumps(it, ensure_ascii=False)[:900])
if cats:
    cs = cats[0].get("slug") or cats[0].get("id")
    c1 = j(f"{B}/consumer-api/consumer-assortment/v1/venues/slug/{slug}/assortment/categories/slug/{cs}")
    print("C1KEYS", list(c1.keys()))
    for it in (c1.get("items") or [])[:2]: print("C1ITEM", json.dumps(it, ensure_ascii=False)[:900])
# venue discovery for Baku
d = j(f"{B}/v1/pages/restaurants?lat=40.4093&lon=49.8671")
names = []
def walk(o):
    if isinstance(o, dict):
        if o.get("venue") and isinstance(o["venue"], dict) and o["venue"].get("slug"): names.append((o["venue"].get("name"), o["venue"]["slug"]))
        for v in o.values(): walk(v)
    elif isinstance(o, list):
        for v in o: walk(v)
walk(d)
seen = set()
for n, s in names:
    if s not in seen and any(k in (n or "").lower() for k in ("bravo", "araz", "oba", "bazar", "tam", "neptun", "bolmart", "grand", "rahat", "al market")):
        seen.add(s); print("VENUE", n, s)
print("NVENUES", len(set(s for _, s in names)))
