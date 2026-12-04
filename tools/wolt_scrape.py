"""Wolt-dan Bakı marketlərinin məhsul kataloqunu oxuyur (ad, qiymət, köhnə qiymət, barkod, şəkil)."""
import requests, json, time, re, sys, unicodedata
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "az"}
B = "https://consumer-api.wolt.com"
BAKU = (40.4093, 49.8671)
BRANDS = {"Bravo": ("bravo",), "Araz": ("araz supermarket", "araz market"), "OBA": ("oba market", "oba "), "Bazarstore": ("bazarstore", "bazar store"),
          "Tamstore": ("tamstore",), "Neptun": ("neptun",), "Bolmart": ("bolmart",), "Grandmart": ("grandmart", "grand mart")}

def jget(url, params=None, tries=4):
    for t in range(tries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=40)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 + 3 * t); continue
            return None
        except Exception:
            time.sleep(2)
    return None

def find_venues():
    d = jget(f"{B}/v1/pages/restaurants", {"lat": BAKU[0], "lon": BAKU[1]}) or {}
    found = {}
    def walk(o):
        if isinstance(o, dict):
            v = o.get("venue")
            if isinstance(v, dict) and v.get("slug"):
                nm = (v.get("name") or "").lower()
                for brand, keys in BRANDS.items():
                    if any(nm.startswith(k) for k in keys):
                        found.setdefault(brand, {})[v["slug"]] = v.get("name")
            for x in o.values(): walk(x)
        elif isinstance(o, list):
            for x in o: walk(x)
    walk(d)
    return found

def scrape_venue(slug, limit_cats=None):
    base = f"{B}/consumer-api/consumer-assortment/v1/venues/slug/{slug}/assortment"
    a = jget(base) or {}
    out, seen = [], set()
    cats = a.get("categories") or []
    for c in cats[: limit_cats or len(cats)]:
        subs = c.get("subcategories") or []
        targets = [(c.get("name"), s) for s in subs] or [(c.get("name"), c)]
        for cname, s in targets:
            d = jget(f"{base}/categories/slug/{s['slug']}")
            time.sleep(0.25)
            for it in (d or {}).get("items") or []:
                if it["id"] in seen: continue
                seen.add(it["id"])
                price = (it.get("price") or 0) / 100.0
                old = (it.get("original_price") or 0) / 100.0
                img = ((it.get("images") or [{}])[0] or {}).get("url") or ""
                out.append({"id": it["id"], "name": (it.get("name") or "").strip(), "price": price, "oldPrice": old or None,
                            "barcode": it.get("barcode_gtin") or "", "image": img, "category": cname, "sub": s.get("name"),
                            "unit": (it.get("unit_info") or ""), "soldOut": not it.get("enabled", True) or bool(it.get("disabled_info"))})
    return out

if __name__ == "__main__":
    v = find_venues()
    for b, d in v.items(): print("VENUES", b, len(d), list(d.items())[:3])
    res = {}
    for b in v:
        slug = next(iter(v[b]))
        items = scrape_venue(slug, limit_cats=3)
        res[b] = items
        print("BRAND", b, slug, "items(3 kateqoriya):", len(items), "endirimli:", sum(1 for i in items if i["oldPrice"]), "barkodlu:", sum(1 for i in items if i["barcode"]))
        for i in items[:4]: print("  S", b, i["name"], i["price"], i["oldPrice"], i["barcode"], i["unit"])
    json.dump(res, open("wolt_sample.json", "w"), ensure_ascii=False)
