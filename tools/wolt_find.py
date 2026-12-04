import requests, re, json, time
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "az"}
lat, lon = 40.4093, 49.8671
B = "https://consumer-api.wolt.com"
def t(label, url, **kw):
    try:
        r = requests.get(url, headers=UA, timeout=40, **kw)
        print("PROBE", label, r.status_code, len(r.text)); return r
    except Exception as e:
        print("PROBE", label, "ERR", e)
for brand in ["bravo-supermarket", "araz-supermarket", "oba-market", "bazarstore", "tamstore", "neptun-supermarket", "bolmart", "grandmart"]:
    r = t("brandpage " + brand, f"https://wolt.com/az/aze/baku/brand/{brand}")
    if r is not None and r.status_code == 200:
        sl = sorted(set(re.findall(r"/venue/([a-z0-9\-]+)", r.text)))
        print("FOUND", brand, len(sl), sl[:6])
    time.sleep(1)
for p in ["/v1/pages/shopping", "/v1/pages/delivery", "/v1/pages/venue-list/grocery", "/v1/pages/search"]:
    r = t(p, B + p, params={"lat": lat, "lon": lon, "q": "bravo"})
    if r is not None and r.status_code == 200:
        names = set(re.findall(r'"slug":"([a-z0-9\-]+)"', r.text))
        print("SLUGS", p, len(names), [n for n in names if any(k in n for k in ("bravo","araz","oba","bazar","tamstore","neptun"))][:10])
