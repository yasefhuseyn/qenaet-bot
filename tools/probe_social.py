import requests, os
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
os.makedirs("out", exist_ok=True)
open("out/picuki.html","w").write(requests.get("https://www.picuki.com/profile/tamstore.az", headers=UA, timeout=30).text)
for p in ["tamstoremarket","obamarket.az"]:
    u=f"https://www.facebook.com/plugins/page.php?href=https%3A%2F%2Fwww.facebook.com%2F{p}&tabs=timeline&width=500&height=3000&small_header=true&adapt_container_width=true&hide_cover=true&show_facepile=false"
    open(f"out/fb_{p}.html","w").write(requests.get(u, headers=UA, timeout=30).text)
