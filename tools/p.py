import requests, re
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
for u in ["https://www.instagram.com/tamstore.az/embed/", "https://www.instagram.com/tamstore.az/embed/captioned/", "https://www.instagram.com/tamstore.az/", "https://www.instagram.com/tamstore.az/?__a=1&__d=dis"]:
    r = requests.get(u, headers=UA, timeout=25)
    t = r.text
    print("IGP", u, r.status_code, len(t), "shortcodes:", len(set(re.findall(r'/p/([A-Za-z0-9_-]{8,14})', t))), "cdn:", len(re.findall(r'cdninstagram|scontent', t)), "login:", "login" in t[:3000].lower())
