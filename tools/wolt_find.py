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
for brand in ["araz-supermarkets","araz","araz-supermarket-1","bazar-store","bazarstore-1","tam-store","tamstore-1","tamstore-market","neptun","neptun-supermarket-1","bolmart-supermarket","bolmart-1","grandmart-supermarket","grand-mart","al-market","rahat-market","rahatmarket"]:
    r = t("brandpage " + brand, f"https://wolt.com/az/aze/baku/brand/{brand}")
    if r is not None and r.status_code == 200:
        sl = sorted(set(re.findall(r"/venue/([a-z0-9\-]+)", r.text)))
        print("FOUND", brand, len(sl), sl[:6])
    time.sleep(1)
