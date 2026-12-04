import sys, re, html, requests, random
sys.path.insert(0, "tools")
import wolt_scrape as w
items = w.scrape_venue("oba-market-28-may")
print("OBAITEMS", len(items))
def strip(h):
    h = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " | ", h)))
r = requests.get("https://oba.az/en/products/?search=lays", headers=w.UA, timeout=30)
t = strip(r.text)
i = t.find("₼")
print("OBASNIP", t[max(0, i - 300): i + 300])
