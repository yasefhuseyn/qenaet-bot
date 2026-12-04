#!/usr/bin/env python3
"""Qənaət — Wolt-dan Bakı marketlərinin kataloqunu oxuyur, qiymət tarixçəsi saxlayır, endirim/qiymət dəyişikliyini tapır,
marketlər arası müqayisə qurur və Firestore-a yazır. AI istifadə olunmur."""
import os, sys, re, json, time, hashlib, unicodedata, logging
from datetime import datetime, timezone, timedelta
sys.path.insert(0, "tools")
import wolt_scrape as W
import daily_updater as D   # kateqoriya qaydaları, Firestore və bildiriş funksiyaları

log = logging.getLogger("wolt")
logging.basicConfig(level=logging.INFO, format="%(message)s")
BAKU_TZ = timezone(timedelta(hours=4))
SHARD = 1200          # bir Firestore sənədində məhsul sayı (1 MB limitinə uyğun)
APP_MAX = int(os.environ.get("APP_MAX_ITEMS", "6000"))
KEEP_DAYS = 45

def fold(s):
    s = (s or "").lower().translate(str.maketrans({"ə": "e", "ı": "i", "ö": "o", "ü": "u", "ç": "c", "ş": "s", "ğ": "g", "İ": "i"}))
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()

def norm_key(name):
    s = fold(name)
    s = re.sub(r"\b(ceki ile|paketde|ededli|eded|banka|pet|sise|qutu|tetra)\b", " ", s)
    s = re.sub(r"(\d+(?:[.,]\d+)?)\s*(qr|gr|g)\b", lambda m: m.group(1).replace(",", ".") + "g", s)
    s = re.sub(r"(\d+(?:[.,]\d+)?)\s*(kq|kg)\b", lambda m: m.group(1).replace(",", ".") + "kg", s)
    s = re.sub(r"(\d+(?:[.,]\d+)?)\s*(ml)\b", lambda m: m.group(1).replace(",", ".") + "ml", s)
    s = re.sub(r"(\d+(?:[.,]\d+)?)\s*(l|lt|litr)\b", lambda m: m.group(1).replace(",", ".") + "l", s)
    toks = sorted(set(t for t in re.sub(r"[^a-z0-9. ]", " ", s).split() if len(t) > 1))
    return " ".join(toks)

def history_series(h, today, days=30):
    """[(tarix, qiymət), ...] dəyişmə nöqtələrindən son 30 günün gündəlik qiymət siyahısı."""
    pts = sorted(h, key=lambda x: x[0])
    out, cur, i = [], None, 0
    start = datetime.strptime(today, "%Y-%m-%d") - timedelta(days=days - 1)
    for k in range(days):
        d = (start + timedelta(days=k)).strftime("%Y-%m-%d")
        while i < len(pts) and pts[i][0] <= d:
            cur = pts[i][1]; i += 1
        if cur is not None:
            out.append(round(cur, 2))
    return out

def load_state(db, market):
    st = {}
    for k in range(3):
        try:
            snap = db.collection("catalog").document(f"wolt_state_{market.lower()}_{k}").get()
            if snap.exists:
                st.update((snap.to_dict() or {}).get("items") or {})
        except Exception as exc:
            log.warning("state oxunmadı %s_%d: %s", market, k, str(exc)[:80])
    return st

def save_state(db, market, st):
    parts = [{}, {}, {}]
    for pid, v in st.items():
        parts[int(hashlib.md5(pid.encode()).hexdigest(), 16) % 3][pid] = v
    for k, part in enumerate(parts):
        db.collection("catalog").document(f"wolt_state_{market.lower()}_{k}").set({"items": part})

def main():
    started = time.time()
    dry = os.environ.get("DRY_RUN", "") == "1"
    db = None if dry else D.init_firestore()
    today = datetime.now(BAKU_TZ).strftime("%Y-%m-%d")
    now_label = datetime.now(BAKU_TZ).strftime("%d.%m.%Y %H:%M")
    now_iso = datetime.now(BAKU_TZ).strftime("%Y-%m-%dT%H:%M:%S")
    venues = W.find_venues()
    only = os.environ.get("ONLY_MARKETS", "").strip()
    all_items, drops, new_state = [], [], {}
    for market, vs in venues.items():
        if only and market not in only.split(","):
            continue
        slug = next(iter(vs), None)
        if not slug:
            log.warning("[%s] filial tapılmadı", market); continue
        items = W.scrape_venue(slug)
        items = [i for i in items if i["price"] > 0 and i["name"]]
        log.info("[%s] %s: %d məhsul, endirimli %d", market, slug, len(items), sum(1 for i in items if i["oldPrice"]))
        if len(items) < 100:
            log.warning("[%s] çox az məhsul gəldi — bu market bu dəfə ötürülür (köhnə məlumat qorunur)", market); continue
        st = load_state(db, market) if db else {}
        first_run = not st
        seen = set()
        for it in items:
            pid = f"w_{market.lower()}_{it['id']}"
            seen.add(pid)
            rec = st.get(pid) or {"h": [], "f": today}
            prev = rec["h"][-1][1] if rec["h"] else None
            if prev is None or abs(prev - it["price"]) > 0.001:
                rec["h"].append([today, it["price"]])
                if prev is not None and it["price"] < prev and not first_run:
                    drops.append({"id": pid, "name": it["name"], "market": market, "price": it["price"], "oldPrice": prev})
            rec["h"] = rec["h"][-40:]
            rec["p"] = it["price"]
            rec["l"] = today
            st[pid] = rec
            it["pid"], it["rec"], it["market"] = pid, rec, market
        # 45 gündür görünməyən məhsulları state-dən sil
        cutoff = (datetime.now(BAKU_TZ) - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
        st = {k: v for k, v in st.items() if k in seen or v.get("l", today) >= cutoff}
        if db:
            save_state(db, market, st)
        all_items.extend(items)
    if not all_items:
        raise SystemExit("Heç bir marketdən məhsul gəlmədi")

    # müqayisə: eyni barkod və ya eyni normallaşmış ad
    groups = {}
    for it in all_items:
        key = ("b:" + it["barcode"]) if it.get("barcode") and len(it["barcode"]) >= 8 else ("n:" + norm_key(it["name"]))
        it["gkey"] = key
        groups.setdefault(key, []).append(it)
    out = []
    for it in all_items:
        g = groups[it["gkey"]]
        markets_in = {}
        for m in g:
            if m["market"] not in markets_in or m["price"] < markets_in[m["market"]]["price"]:
                markets_in[m["market"]] = m
        comps = [{"market": m["market"], "price": m["price"], "name": m["name"], "isPromo": bool(m["oldPrice"])} for m in markets_in.values()] if len(markets_in) > 1 else []
        hist = history_series(it["rec"]["h"], today)
        recent_change = any(d >= (datetime.now(BAKU_TZ) - timedelta(days=14)).strftime("%Y-%m-%d") for d, _ in it["rec"]["h"][1:])
        pct = round((1 - it["price"] / it["oldPrice"]) * 100) if it["oldPrice"] and it["oldPrice"] > it["price"] else 0
        score = (1000 + pct if pct else 0) + (100 if recent_change else 0) + (50 if comps else 0)
        if not (pct or comps or recent_change):
            continue
        if not it["image"]:
            continue
        out.append({
            "id": it["pid"], "name": it["name"], "price": it["price"], "oldPrice": it["oldPrice"] if pct else None,
            "unit": it.get("unit") or D.guess_unit(it["name"]), "category": D.guess_category(it["name"]), "market": it["market"],
            "source": "Wolt qiyməti", "endDate": "", "imageUrl": it["image"], "history30": hist, "comparisons": comps,
            "barcode": it.get("barcode") or "", "seenDate": it["rec"].get("f", today), "addedAt": it["rec"].get("f", today) + "T00:00:00",
            "aiMatch": "Wolt qiyməti", "_s": score,
        })
    out.sort(key=lambda x: -x["_s"])
    shown = 0
    for k, g in groups.items():
        ms = {m["market"] for m in g}
        if len(ms) > 1 and shown < 25:
            shown += 1
            log.info("  MÜQAYİSƏ %s → %s", k[:40], " | ".join(f"{m['market']}: {m['name'][:45]} {m['price']}" for m in g[:4]))
    out = out[:APP_MAX]
    for x in out: x.pop("_s", None)
    log.info("Tətbiqə: %d məhsul (endirimli %d, müqayisəli %d), qiymət düşən %d", len(out), sum(1 for x in out if x["oldPrice"]), sum(1 for x in out if x["comparisons"]), len(drops))

    shards = [out[i:i + SHARD] for i in range(0, len(out), SHARD)] or [[]]
    base = {"updatedLabel": f"Yeniləndi: {now_label} (Wolt qiymətləri, Bakı)", "date": today, "count": len(out), "shards": len(shards)}
    if db:
        for n, sh in enumerate(shards):
            name = "daily_discounts" if n == 0 else f"daily_discounts_{n + 1}"
            D.write_doc(db, name, {**base, "items": sh}, False)
        for n in range(len(shards) + 1, 8):   # artıq lazım olmayan köhnə hissələri təmizlə
            try: db.collection("catalog").document(f"daily_discounts_{n}").delete()
            except Exception: pass
        D.write_doc(db, "daily_changes", {"updatedLabel": base["updatedLabel"], "date": today, "priceDrops": drops[:80], "cashbackChanges": []}, False)
        D.send_price_drop_notifications(db, drops, False)
    else:
        os.makedirs("out", exist_ok=True)
        json.dump({**base, "items": out}, open("out/daily_discounts.json", "w"), ensure_ascii=False)
    log.info("Bitdi: %d dəq", int((time.time() - started) / 60))

if __name__ == "__main__":
    main()
