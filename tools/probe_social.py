import requests, re
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
r = requests.get("https://www.picuki.com/profile/tamstore.az", headers=UA, timeout=30)
t = r.text
print("PICUKI", r.status_code, len(t))
for m in re.finditer(r'class="photo"|box-photo|photo-description|post-image|<img[^>]+src="[^"]+"', t):
    pass
print("imgs:", re.findall(r'<img[^>]+src="(https?://[^"]+)"', t)[:12])
print("descs:", [re.sub(r"\s+"," ",d)[:140] for d in re.findall(r'photo-description">(.*?)</div>', t, re.S)[:6]])
i = t.find("box-photo")
print("SNIP:", re.sub(r"\s+"," ", t[i-200:i+1500]) if i>0 else "no box-photo")
for p in ["tamstoremarket", "obamarket.az"]:
    for url in (f"https://www.facebook.com/plugins/page.php?href=https%3A%2F%2Fwww.facebook.com%2F{p}&tabs=timeline&width=500&height=2000&small_header=true&adapt_container_width=true&hide_cover=true&show_facepile=false",):
        r = requests.get(url, headers=UA, timeout=30)
        print("FBPLUGIN", p, r.status_code, len(r.text))
        print(re.sub(r"\s+"," ", r.text)[:600])
        print("scontent imgs:", len(re.findall(r"scontent[^\"' )]+", r.text)), "text:", re.findall(r'<p>(.*?)</p>', r.text)[:3])
