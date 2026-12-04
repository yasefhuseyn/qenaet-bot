import requests, re, json, html
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "az,en;q=0.8"}
def get(u, **k):
    try:
        return requests.get(u, headers=UA, timeout=30, **k)
    except Exception as e:
        print("ERR", u, e); return None
# 1) Wolt API assortment (slug-based)
for slug in ["bravo-supermarket-globus-centre", "bazarstore-khirdalan"]:
    r = get(f"https://consumer-api.wolt.com/consumer-api/consumer-assortment/v1/venues/slug/{slug}/assortment")
    print("API", slug, r.status_code if r else None, (r.text[:300].replace("\n"," ") if r else ""))
    r = get(f"https://consumer-api.wolt.com/v4/venues/slug/{slug}")
    print("V4", slug, r.status_code if r else None, (r.text[:200].replace("\n"," ") if r else ""))
# 2) venue HTML page
r = get("https://wolt.com/en/aze/khirdalan/venue/bazarstore-khirdalan")
t = r.text
print("HTML", r.status_code, len(t))
print("NEXT", "__NEXT_DATA__" in t, "ldjson", t.count("application/ld+json"), "itemid", len(re.findall(r"itemid=", t)))
links = re.findall(r'href="(/en/aze/khirdalan/venue/bazarstore-khirdalan/[^"]+)"', t)
print("LINKS", len(links), links[:5])
m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
if m:
    d = json.loads(m.group(1)); print("NEXTKEYS", list(d.get("props", {}).get("pageProps", {}).keys())[:15])
    s = json.dumps(d)
    print("NEXT_len", len(s), "has_baseprice", "baseprice" in s.lower(), "original_price", "original_price" in s)
print(re.sub(r"\s+", " ", t[t.find("All items"):][:1200]))
# 3) OBA site search for validation
for q in ["lays", "süd"]:
    r = get(f"https://oba.az/en/products/?search={q}")
    print("OBA", q, r.status_code if r else None, len(r.text) if r else 0)
