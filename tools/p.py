import requests, re, json, html
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
t = requests.get("https://www.instagram.com/tamstore.az/embed/", headers=UA, timeout=25).text
for k in ["shortcode", "display_url", "edge_owner_to_timeline_media", "edge_media_to_caption", "taken_at", "contextJSON", "timeline_media", "\\u0022shortcode"]:
    print("IGK", k, t.count(k))
i = t.find("contextJSON"); print("IGCTX", t[i:i+300].replace("\n"," "))
m = re.search(r'"contextJSON":"(.*?)"\}?\]', t, re.S)
imgs = re.findall(r'https:\\?/\\?/[^"\\ ]*cdninstagram[^"\\ ]*', t)
print("IGIMG", len(imgs), imgs[:3])
caps = re.findall(r'class="Caption"[^>]*>(.*?)</div>', t, re.S)
print("IGCAPS", len(caps), [re.sub("<[^>]+>"," ",c)[:100] for c in caps[:3]])
print("IGSNIP", re.sub(r"\s+"," ", t[t.find("<body"):][:1500]))
