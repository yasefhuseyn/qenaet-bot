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
def norm(s):
    s = re.sub(r"[^a-z0-9əıöüçşğ ]", " ", s.lower().replace("ı","i").replace("ə","e").replace("ö","o").replace("ü","u").replace("ç","c").replace("ş","s").replace("ğ","g"))
    return " ".join(s.split())
def oba_search(q):
    r = requests.get("https://oba.az/en/products/", params={"search": q}, headers=w.UA, timeout=30)
    t = strip(r.text)
    return [(m.group(1).strip(" |"), float(m.group(2).replace(",", "."))) for m in re.finditer(r"([A-Za-zƏəÖöÜüÇçŞşĞğİı0-9 ,.%\-/()']{6,90}?)\s*\|(?: \|)* (?:Confectionery|Dried foods|Drinks|Dairy products|Cleaning|Bakery and bread|Fruits and vegetables|Frozen and fresh meat|Tobacco products|[A-Za-z ]{4,30})(?: \|)+.*?(\d+,\d{2}) \|(?: \|)* ₼", t)]
random.seed(7)
sample = random.sample([i for i in items if len(i["name"]) > 12], 25)
ok = diff = miss = 0
for it in sample:
    q = " ".join(it["name"].split()[:2])
    res = oba_search(q)
    want = norm(it["name"])
    best = next(((n, p) for n, p in res if norm(n)[:25] == want[:25] or want[:25] in norm(n) or norm(n)[:25] in want), None)
    if not best: miss += 1; print("CHK MISS", it["name"], it["price"]); continue
    if abs(best[1] - it["price"]) < 0.005: ok += 1; print("CHK OK", it["name"], it["price"], best[1])
    else: diff += 1; print("CHK DIFF", it["name"], "wolt", it["price"], "oba.az", best[1], "(", best[0], ")")
print("CHKSUM ok", ok, "diff", diff, "miss", miss)
