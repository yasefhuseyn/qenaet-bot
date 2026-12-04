import requests, json
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "az"}
B = "https://consumer-api.wolt.com"
def j(u, **k):
    r = requests.get(u, headers=UA, timeout=40, **k)
    print("GET", u[-100:], r.status_code, len(r.text))
    return r.json() if r.status_code == 200 else {}
slug = "bazarstore-khirdalan"
a = j(f"{B}/consumer-api/consumer-assortment/v1/venues/slug/{slug}/assortment")
c0 = a["categories"][0]
print("C0", json.dumps({k: v for k, v in c0.items() if k != "images"}, ensure_ascii=False)[:600])
sub = c0["subcategories"][0]
print("SUB", sub.get("slug"), len(sub.get("item_ids") or []))
c1 = j(f"{B}/consumer-api/consumer-assortment/v1/venues/slug/{slug}/assortment/categories/slug/{sub['slug']}")
print("C1", json.dumps(c1.get("category"), ensure_ascii=False)[:300], "n_items", len(c1.get("items") or []))
for it in (c1.get("items") or [])[:3]: print("ITEM", json.dumps(it, ensure_ascii=False)[:1100])
# venue discovery via search
for q in ["bravo", "araz", "oba", "bazarstore", "tamstore", "neptun", "bolmart", "grandmart"]:
    r = requests.get("https://restaurant-api.wolt.com/v1/pages/search", params={"q": q, "lat": 40.4093, "lon": 49.8671}, headers=UA, timeout=40)
    out = []
    try:
        def walk(o):
            if isinstance(o, dict):
                if isinstance(o.get("venue"), dict) and o["venue"].get("slug"): out.append((o["venue"].get("name"), o["venue"]["slug"], o["venue"].get("product_line")))
                for v in o.values(): walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        walk(r.json())
    except Exception as e: print("ERR", e)
    print("SEARCH", q, r.status_code, sorted(set(out))[:12])
