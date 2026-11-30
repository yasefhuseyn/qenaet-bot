import requests, re, json, sys
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"}
def show(label, r):
    t = r.text if hasattr(r, "text") else str(r)
    print(f"--- {label}: HTTP {r.status_code} len={len(t)}")
    print(t[:400].replace("\n", " "))
IG = ["obamarketler", "tamstore.az", "almarketler"]
FB = ["obamarket.az", "tamstoremarket", "bolmart.supermarket"]
for h in IG:
    try:
        show(f"IG api {h}", requests.get(f"https://i.instagram.com/api/v1/users/web_profile_info/?username={h}", headers={**UA, "x-ig-app-id": "936619743392459"}, timeout=25))
    except Exception as e: print("IG api err", h, e)
    for base in ("https://r.jina.ai/https://www.instagram.com/", "https://www.picuki.com/profile/", "https://imginn.com/", "https://www.pixwox.com/profile/"):
        try:
            show(f"IG {base} {h}", requests.get(base + (h if "jina" not in base else h), headers=UA, timeout=25))
        except Exception as e: print("IG err", base, e)
for p in FB:
    for base in ("https://mbasic.facebook.com/", "https://m.facebook.com/", "https://www.facebook.com/", "https://r.jina.ai/https://www.facebook.com/", "https://r.jina.ai/https://m.facebook.com/"):
        try:
            show(f"FB {base} {p}", requests.get(base + p, headers=UA, timeout=25))
        except Exception as e: print("FB err", base, e)
