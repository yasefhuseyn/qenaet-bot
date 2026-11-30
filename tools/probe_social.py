import requests, re, html
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
t = requests.get("https://www.picuki.com/profile/tamstore.az", headers=UA, timeout=30).text
print("PICUKI len", len(t))
body = t[t.find("<body"):]
print("PBODY", re.sub(r"\s+", " ", body)[:200])
for m in list(re.finditer(r"(?i)(post|photo|media|item)", body))[:0]: pass
cls = re.findall(r'class="([^"]{3,40})"', body)
from collections import Counter
print("PCLASSES", Counter(cls).most_common(25))
print("PLINKS", re.findall(r'href="([^"]*(?:media|post|p/)[^"]*)"', body)[:8])
print("PIMG", re.findall(r'(?:src|data-src)="(https?://[^"]+\.(?:jpg|jpeg|webp)[^"]*)"', body)[:6])
i = body.find("<ul"); print("PSNIP", re.sub(r"\s+"," ", body[3000:4500]))
for p in ["tamstoremarket"]:
    u=f"https://www.facebook.com/plugins/page.php?href=https%3A%2F%2Fwww.facebook.com%2F{p}&tabs=timeline&width=500&height=3000&small_header=true&adapt_container_width=true&hide_cover=true&show_facepile=false"
    h = requests.get(u, headers=UA, timeout=30).text
    print("FB len", len(h))
    for m in re.finditer(r'https:[^"\' <>]*scontent[^"\' <>]*', h):
        print("FBIMG", html.unescape(m.group(0).replace("\\/","/"))[:200])
    txt = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    txt = re.sub(r"<[^>]+>", "\n", txt)
    lines = [html.unescape(x.strip()) for x in txt.split("\n") if len(x.strip()) > 25]
    print("FBTEXT", lines[:25])
