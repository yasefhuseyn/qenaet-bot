// Qənaət — Wolt kataloq toplayıcısı (Bakı). Hər çağırışda bir marketin növbəti kateqoriyalarını oxuyur,
// eyni məhsulları barkod / dəqiq ad+ölçü açarı ilə birləşdirir, market qiymətlərini (offers) yeniləyir.
// Şübhəli qiymət dəyişiklikləri yayımlanmır, pending_changes-ə göndərilir.
import { createClient, SupabaseClient } from 'jsr:@supabase/supabase-js@2';

const API = 'https://consumer-api.wolt.com/consumer-api/consumer-assortment/v1/venues/slug/';
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36';
const BUDGET_MS = 110000;
const PASS_EVERY_H = 11;
const SOURCE = 'wolt';
// Hər market üçün bir Bakı filialı (Wolt mağazası)
const VENUES: Record<string, { slug: string; branch: string }> = {
  bravo: { slug: 'bravo-supermarket-bulbul-ave', branch: 'Bravo Bülbül prospekti (Wolt)' },
  araz: { slug: 'araz-torgovayaa-3', branch: 'Araz Torqovaya (Wolt)' },
  bazarstore: { slug: '1bazarstore-nesimi-28-residence', branch: 'Bazarstore Nəsimi 28 Residence (Wolt)' },
  neptun: { slug: 'neptun-supermarket-28', branch: 'Neptun 28 May (Wolt)' },
};

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export function fold(s: string): string {
  return (s || '').toLocaleLowerCase('az').replace(/ə/g, 'e').replace(/ı/g, 'i').replace(/i̇/g, 'i').replace(/ö/g, 'o')
    .replace(/ü/g, 'u').replace(/ş/g, 's').replace(/ç/g, 'c').replace(/ğ/g, 'g').normalize('NFKD').replace(/[̀-ͯ]/g, '');
}

type Size = { kind: 'kg' | 'l' | 'pcs'; qty: number; label: string } | null;
const UNIT: Record<string, ['kg' | 'l' | 'pcs', number]> = {
  kq: ['kg', 1], kg: ['kg', 1], qr: ['kg', 0.001], gr: ['kg', 0.001], q: ['kg', 0.001], g: ['kg', 0.001], gram: ['kg', 0.001],
  ml: ['l', 0.001], l: ['l', 1], lt: ['l', 1], litr: ['l', 1], eded: ['pcs', 1], ededli: ['pcs', 1], ed: ['pcs', 1], ad: ['pcs', 1],
};
const SIZE_RE = /(?:(\d+)\s*[x×*]\s*)?(\d+(?:[.,]\d+)?)\s*(kq|kg|qr|gr|gram|q|g|ml|litr|lt|l|ededli|eded|ed|ad)(?![a-z])\.?/;

export function parseSize(name: string): { size: Size; rest: string } {
  const f = fold(name);
  const m = f.match(SIZE_RE);
  if (m) {
    const [k, mul] = UNIT[m[3]];
    const qty = Number(m[2].replace(',', '.')) * mul * (m[1] ? Number(m[1]) : 1);
    if (qty > 0) return { size: { kind: k, qty: +qty.toFixed(4), label: label(k, qty) }, rest: f.replace(m[0], ' ') };
  }
  if (/(^|\s)(kq|kg)(\s|$|\.)/.test(f) || /ceki ile/.test(f)) return { size: { kind: 'kg', qty: 1, label: '1kg' }, rest: f };
  if (/(^|\s)(eded|ed)(\s|$|\.|\))/.test(f)) return { size: { kind: 'pcs', qty: 1, label: '1pcs' }, rest: f };
  return { size: null, rest: f };
}
function label(k: string, q: number): string {
  if (k === 'kg') return q < 1 ? Math.round(q * 1000) + 'g' : +q.toFixed(3) + 'kg';
  if (k === 'l') return q < 1 ? Math.round(q * 1000) + 'ml' : +q.toFixed(3) + 'l';
  return +q.toFixed(0) + 'pcs';
}
const STOP = new Set(['ceki', 'ile', 'paketde', 'paket', 'paketli', 'banka', 'bankada', 'demir', 'pet', 'sise', 'sisede', 'qutu', 'qutuda', 'qab', 'tetra', 'pak',
  'eded', 'ededli', 'ed', 'ad', 'x', 'kq', 'kg', 'qr', 'gr', 'g', 'l', 'ml', 've', 'the', 'r', 'tm']);
export function matchKey(name: string): { key: string; size: Size; tokens: string[] } {
  const { size, rest } = parseSize(name);
  const toks = Array.from(new Set(rest.replace(/[®™©]/g, ' ').split(/[^a-z0-9.%]+/).map((t) => t.replace(/^\.+|\.+$/g, ''))
    .filter((t) => t && !STOP.has(t) && !/^\d+$/.test(t)))).sort();
  return { key: toks.join(' ') + '|' + (size ? size.label : ''), size, tokens: toks };
}

export function validGtin(code: string | null | undefined): string | null {
  const c = String(code || '').trim();
  if (!/^\d{8}$|^\d{12,14}$/.test(c)) return null;
  if (/^0*$/.test(c)) return null;
  const c13 = c.padStart(14, '0');
  if (c13[1] === '2') return null;         // 2xx — mağaza daxili (çəki) kodları
  const d = c13.split('').map(Number);
  let sum = 0;
  for (let i = 0; i < 13; i++) sum += d[i] * (i % 2 === 0 ? 3 : 1);
  return (10 - (sum % 10)) % 10 === d[13] ? c : null;
}

const CAT_RULES: [string, RegExp][] = [
  ['heyvan', /heyvan|pisik|it yem|it ucun|zoo|kedi/],
  ['usaq', /usaq|korpe|bebek|pampers|huggies/],
  ['dondurulmus', /dondurul|dondurma|donmus/],
  ['baliq', /baliq|deniz mehs|krevet|kurum/],
  ['sud', /\bsud\b|sud mehs|pendir|yogurt|yoqurt|qatiq|kere yag|kesmik|smetan|xama|ayran|dairy|kefir|motal/],
  ['et', /\bet\b|et mehs|toyuq|kolbas|sosis|yumurta|qiyme|kalbas|sucuk|vetcina|ferik|dana|quzu/],
  ['meyve', /meyve|terevez|goyerti|meyv/],
  ['cay', /\bcay|qehve|kofe|coffee|nescafe|kakao/],
  ['iceki', /icki|\bsu\b|sular|sire|kola|cola|limonad|enerji|mineral|qazli|pive|serab|vodka|konyak|viski|kompot|nektar/],
  ['shirniyyat', /sirniyyat|sokolad|konfet|peceniye|tort|cips|qelyanalti|\bkek|vafli|saqqiz|dragee|cerez|quru meyve|kraker/],
  ['corek', /corek|makaron|lavas|baget|bulka|xemir|spaget/],
  ['gigiyena', /gigiyen|kosmet|sampun|dis pas|sabun|deodorant|qulluq|ulgic|krem|parfum|salfet/],
  ['temizlik', /temizl|yuyucu|xlor|qab yuyan|paltar/],
  ['meiset', /meiset|kagiz|metbex|folqa|zibil|batareya|lampa|elektr/],
  ['bakaliya', /bakaliya|duyu|\byag|seker|konserv|edviyya|sous|\bun\b|qarabasaq|paxla|noxud|merci|bulqur|yulaf|mayonez|ketcup|tomat|\bduz|sirke|\bbal\b|murebbe|\bcem/],
];
function guessCat(sourceCat: string, name: string): string {
  const a = fold(sourceCat), b = fold(name);
  for (const [c, re] of CAT_RULES) if (re.test(a)) return c;
  for (const [c, re] of CAT_RULES) if (re.test(b)) return c;
  return 'diger';
}
const GENERIC_FIRST = new Set(['ceki', 'paketde', 'kq', 'alma', 'banan', 'xiyar', 'pomidor', 'kartof', 'yerli', 'idxal', 'teze']);
function guessBrand(name: string): string | null {
  const w = name.trim().split(/\s+/);
  if (w.length < 3) return null;
  const f = fold(w[0]).replace(/[^a-z0-9-]/g, '');
  if (!f || GENERIC_FIRST.has(f) || /^\d/.test(f)) return null;
  return w[0].replace(/[®™]/g, '');
}

async function wget(url: string, tries = 4): Promise<any | null> {
  for (let t = 0; t < tries; t++) {
    try {
      const r = await fetch(url, { headers: { 'user-agent': UA, 'accept-language': 'az' }, signal: AbortSignal.timeout(25000) });
      if (r.ok) return await r.json();
      if ([429, 500, 502, 503].includes(r.status)) { await sleep(2000 + 3000 * t); continue; }
      return null;
    } catch (_) { await sleep(1500); }
  }
  return null;
}

type Item = { ext: string; name: string; price: number; old: number | null; barcode: string | null; img: string | null; inStock: boolean | null;
  ends: string | null; cat: string; key: string; size: Size; tokens: string[] };

function parseItem(it: any, cat: string): Item | null {
  const price = Number(it.price || 0) / 100;
  const name = String(it.name || '').replace(/\s+/g, ' ').trim();
  if (!name || !(price > 0)) return null;
  const orig = Number(it.original_price || 0) / 100;
  const mk = matchKey(name);
  let ends: string | null = null;
  const vp = it.item_price_discount_validity_period;
  const endRaw = vp && (vp.end || vp.end_time || vp.ends_at || vp.end_date);
  if (endRaw) { const d = new Date(typeof endRaw === 'number' ? endRaw : String(endRaw)); if (!isNaN(+d)) ends = d.toISOString().slice(0, 10); }
  return {
    ext: String(it.id), name, price, old: orig > price ? orig : null, barcode: validGtin(it.barcode_gtin),
    img: (it.images && it.images[0] && it.images[0].url) || null,
    inStock: it.disabled_info ? false : (it.disabled_info === null ? true : null),
    ends, cat, key: mk.key, size: mk.size, tokens: mk.tokens,
  };
}

async function saveBatch(sb: SupabaseClient, market: string, v: { slug: string; branch: string }, items: Item[]) {
  const now = new Date().toISOString();
  const venueUrl = 'https://wolt.com/az/aze/baku/venue/' + v.slug;
  const uniq = Array.from(new Map(items.map((i) => [i.ext, i])).values());
  // 1) xam sətirlər
  const mi = await sb.from('market_items').upsert(uniq.map((i) => ({
    market_id: market, source: SOURCE, external_id: i.ext, name: i.name, barcode: i.barcode, price: i.price, old_price: i.old,
    image_url: i.img, source_category: i.cat, branch_name: v.branch, last_seen_at: now,
  })), { onConflict: 'market_id,source,external_id' }).select('external_id,product_id');
  if (mi.error) throw mi.error;
  const pidByExt = new Map<string, string>(mi.data!.filter((r) => r.product_id).map((r) => [r.external_id, r.product_id]));
  const todo = uniq.filter((i) => !pidByExt.has(i.ext));
  const method = new Map<string, string>();
  if (todo.length) {
    // 2a) barkod üzrə
    const bcs = Array.from(new Set(todo.map((i) => i.barcode).filter(Boolean))) as string[];
    const byBc = new Map<string, string>();
    const bcInfo = new Map<string, any>();
    if (bcs.length) {
      const r = await sb.from('products').select('id,barcode,name,unit_kind,unit_qty').in('barcode', bcs);
      if (r.error) throw r.error;
      for (const p of r.data!) { byBc.set(p.barcode, p.id); bcInfo.set(p.barcode, p); }
    }
    // 2b) dəqiq ad + ölçü açarı üzrə (barkodu ziddiyyətli olmamalıdır)
    const keys = Array.from(new Set(todo.filter((i) => i.tokens.length >= 1 && i.size).map((i) => i.key)));
    const byKey = new Map<string, { id: string; barcode: string | null }>();
    for (let k = 0; k < keys.length; k += 150) {
      const r = await sb.from('products').select('id,match_key,barcode').in('match_key', keys.slice(k, k + 150));
      if (r.error) throw r.error;
      for (const p of r.data!) if (!byKey.has(p.match_key)) byKey.set(p.match_key, { id: p.id, barcode: p.barcode });
    }
    const create: Item[] = [];
    const sizeFlags: Record<string, unknown>[] = [];
    for (const i of todo) {
      if (i.barcode && byBc.has(i.barcode)) {
        pidByExt.set(i.ext, byBc.get(i.barcode)!); method.set(i.ext, 'barcode');
        const p = bcInfo.get(i.barcode);
        if (i.size && p && p.unit_qty && (p.unit_kind !== i.size.kind || Math.abs(Number(p.unit_qty) - i.size.qty) / Number(p.unit_qty) > 0.02))
          sizeFlags.push({ entity: 'product', entity_key: p.id + '|size|' + market, proposed: { product_id: p.id, market_id: market, item_name: i.name, item_size: i.size.label, product_name: p.name },
            reason: 'Eyni barkod, fərqli ölçü: "' + p.name + '" ↔ ' + market + ' "' + i.name + '"' });
        continue;
      }
      const k = i.size ? byKey.get(i.key) : undefined;
      if (k && (!k.barcode || !i.barcode || k.barcode === i.barcode)) { pidByExt.set(i.ext, k.id); method.set(i.ext, 'exact_key'); continue; }
      create.push(i);
    }
    // 2c) yeni məhsullar (eyni partiyada eyni barkod/açar bir dəfə)
    // eyni partiyada eyni açarlı sətirlər bir məhsul olur
    const firstByKey = new Map<string, Item>();
    const dupOf = new Map<string, string>();
    const uniqCreate: Item[] = [];
    for (const i of create) {
      const f = i.size ? firstByKey.get(i.key) : undefined;
      if (f && (!f.barcode || !i.barcode || f.barcode === i.barcode)) { dupOf.set(i.ext, f.ext); continue; }
      if (i.size) firstByKey.set(i.key, i);
      uniqCreate.push(i);
    }
    if (uniqCreate.length) {
      const seenBc = new Set<string>();
      const rows = uniqCreate.map((i) => {
        const bc = i.barcode && !seenBc.has(i.barcode) ? (seenBc.add(i.barcode), i.barcode) : null;
        return {
          source_key: 'wolt:' + market + ':' + i.ext, name: i.name, size: i.size ? i.size.label : null, match_key: i.size ? i.key : null,
          unit_kind: i.size?.kind || null, unit_qty: i.size?.qty || null, barcode: bc, image_url: i.img, source_category: i.cat,
          category_id: guessCat(i.cat, i.name), brand: guessBrand(i.name), last_checked_at: now,
        };
      });
      const r = await sb.from('products').upsert(rows, { onConflict: 'source_key' }).select('id,source_key');
      if (r.error) throw r.error;
      const bySk = new Map(r.data!.map((p) => [p.source_key, p.id]));
      for (const i of uniqCreate) { const id = bySk.get('wolt:' + market + ':' + i.ext); if (id) { pidByExt.set(i.ext, id); method.set(i.ext, 'new'); } }
      for (const [ext, first] of dupOf) { const id = pidByExt.get(first); if (id) { pidByExt.set(ext, id); method.set(ext, 'exact_key'); } }
    }
    if (sizeFlags.length) {
      const dup = await sb.from('pending_changes').select('entity_key').in('entity_key', sizeFlags.map((p) => p.entity_key as string));
      const have = new Set((dup.data || []).map((d) => d.entity_key));
      const fresh = sizeFlags.filter((p) => !have.has(p.entity_key as string));
      if (fresh.length) await sb.from('pending_changes').insert(fresh);
    }
    // market_items -> product bağlantısı
    const links = todo.filter((i) => pidByExt.has(i.ext)).map((i) => ({
      market_id: market, source: SOURCE, external_id: i.ext, name: i.name, product_id: pidByExt.get(i.ext), match_method: method.get(i.ext) || null,
    }));
    if (links.length) { const r = await sb.from('market_items').upsert(links, { onConflict: 'market_id,source,external_id' }); if (r.error) throw r.error; }
  }
  // 3) market qiyməti: bir məhsula bu marketdən ən ucuz sətir
  const best = new Map<string, Item>();
  for (const i of uniq) { const pid = pidByExt.get(i.ext); if (!pid) continue; const b = best.get(pid); if (!b || i.price < b.price) best.set(pid, i); }
  const pids = Array.from(best.keys());
  const prev = new Map<string, number>();
  for (let k = 0; k < pids.length; k += 200) {
    const r = await sb.from('offers').select('product_id,price').eq('market_id', market).in('product_id', pids.slice(k, k + 200));
    if (r.error) throw r.error;
    for (const o of r.data!) prev.set(o.product_id, Number(o.price));
  }
  const offers: Record<string, unknown>[] = [];
  const pend: Record<string, unknown>[] = [];
  let flagged = 0;
  for (const [pid, i] of best) {
    const p0 = prev.get(pid);
    const sus = i.price <= 0.05 || i.price > 2000 || (p0 !== undefined && Math.abs(i.price - p0) / p0 > 0.6) || (i.old !== null && i.old / i.price > 6);
    if (sus) {
      flagged++;
      pend.push({ entity: 'offer', entity_key: pid + '|' + market, proposed: { product_id: pid, market_id: market, price: i.price, old_price: i.old, source: SOURCE, source_url: venueUrl },
        reason: 'Şübhəli qiymət (' + (p0 !== undefined ? 'əvvəl ' + p0 + ' ₼, ' : '') + 'indi ' + i.price + ' ₼' + (i.old ? ', köhnə ' + i.old : '') + '): ' + i.name, source_url: venueUrl });
      continue;
    }
    offers.push({ product_id: pid, market_id: market, price: i.price, old_price: i.old, discount_ends_on: i.old ? i.ends : null, source: SOURCE, source_url: venueUrl,
      last_checked_at: now, verified: true, branch_name: v.branch, product_url: venueUrl, in_stock: i.inStock, external_id: i.ext });
  }
  if (offers.length) { const r = await sb.from('offers').upsert(offers, { onConflict: 'product_id,market_id' }); if (r.error) throw r.error; }
  if (pend.length) {
    const dup = await sb.from('pending_changes').select('entity_key').eq('status', 'pending').in('entity_key', pend.map((p) => p.entity_key as string));
    const have = new Set((dup.data || []).map((d) => d.entity_key));
    const fresh = pend.filter((p) => !have.has(p.entity_key as string));
    if (fresh.length) await sb.from('pending_changes').insert(fresh);
  }
  // şəkli olmayan məhsula şəkil
  const noImg = uniq.filter((i) => i.img && pidByExt.has(i.ext));
  if (noImg.length) {
    const ids = noImg.map((i) => pidByExt.get(i.ext)!);
    const r = await sb.from('products').select('id').in('id', ids).is('image_url', null);
    for (const p of r.data || []) { const i = noImg.find((x) => pidByExt.get(x.ext) === p.id)!; await sb.from('products').update({ image_url: i.img }).eq('id', p.id); }
  }
  return { seen: uniq.length, created: Array.from(method.values()).filter((m) => m === 'new').length,
    merged: Array.from(method.values()).filter((m) => m !== 'new').length, offers: offers.length, flagged };
}

async function backfillKeys(sb: SupabaseClient) {
  const r = await sb.from('products').select('id,name,size').is('match_key', null).not('source_key', 'like', 'wolt:%').limit(1000);
  if (r.error) throw r.error;
  let n = 0;
  for (const p of r.data!) {
    const mk = matchKey(p.name + ' ' + (p.size || ''));
    const u = await sb.from('products').update({ match_key: mk.size ? mk.key : '-', unit_kind: mk.size?.kind || null, unit_qty: mk.size?.qty || null }).eq('id', p.id);
    if (!u.error) n++;
  }
  return n;
}

Deno.serve(async (req) => {
  const t0 = Date.now();
  const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const json = (o: unknown, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json' } });
  let body: any = {};
  try { body = await req.json(); } catch (_) { /* boş */ }
  if (body.mode === 'backfill') return json({ backfilled: await backfillKeys(sb) });

  // hansı market: yarımçıq keçid, yoxsa vaxtı çatmış market
  const st = (await sb.from('wolt_state').select('*')).data || [];
  const byM = new Map(st.map((s: any) => [s.market_id, s]));
  let market = body.market && VENUES[body.market] ? body.market : null;
  if (!market) {
    const inProg = Object.keys(VENUES).find((m) => byM.get(m) && !byM.get(m).pass_done && byM.get(m).cats);
    const due = Object.keys(VENUES).find((m) => { const s = byM.get(m); return !s || !s.pass_started_at || Date.now() - new Date(s.pass_started_at).getTime() > PASS_EVERY_H * 3600e3; });
    market = inProg || due || null;
  }
  if (!market) return json({ idle: true });
  const v = VENUES[market];
  const run = await sb.from('collect_runs').insert({ market_id: market }).select('id').single();
  const runId = run.data!.id;
  const tot = { seen: 0, created: 0, merged: 0, offers: 0, flagged: 0 };
  const pages: unknown[] = [];
  try {
    let s: any = byM.get(market);
    if (!s || s.pass_done || !s.cats || body.restart) {
      if (market === Object.keys(VENUES)[0]) await backfillKeys(sb);
      const a = await wget(API + v.slug + '/assortment');
      const cats: { slug: string; name: string }[] = [];
      for (const c of (a && a.categories) || []) {
        const subs = c.subcategories || [];
        if (subs.length) for (const x of subs) cats.push({ slug: x.slug, name: c.name + ' / ' + x.name });
        else cats.push({ slug: c.slug, name: c.name });
      }
      if (cats.length < 5) throw new Error('Wolt kateqoriyaları alınmadı (' + cats.length + ')');
      s = { market_id: market, venue_slug: v.slug, branch_name: v.branch, cats, pos: 0, pass_started_at: new Date().toISOString(), pass_done: false, seen: 0, last_error: null };
      const r = await sb.from('wolt_state').upsert(s, { onConflict: 'market_id' });
      if (r.error) throw r.error;
    }
    let pos = s.pos;
    const cats = s.cats as { slug: string; name: string }[];
    while (pos < cats.length && Date.now() - t0 < BUDGET_MS) {
      const d = await wget(API + v.slug + '/assortment/categories/slug/' + cats[pos].slug);
      const items = ((d && d.items) || []).map((it: any) => parseItem(it, cats[pos].name)).filter(Boolean) as Item[];
      if (items.length) {
        const r = await saveBatch(sb, market, v, items);
        for (const k of Object.keys(tot) as (keyof typeof tot)[]) tot[k] += r[k];
      }
      pages.push({ cat: cats[pos].name, n: items.length, ok: !!d });
      pos++;
      await sleep(300);
    }
    const done = pos >= cats.length;
    await sb.from('wolt_state').update({ pos, pass_done: done, seen: (s.seen || 0) + tot.seen, last_error: null, updated_at: new Date().toISOString() }).eq('market_id', market);
    if (done) await sb.from('markets').update({ last_success_at: new Date().toISOString(), source_status: 'işləyir', source_note: 'Wolt: ' + v.branch }).eq('id', market);
    await sb.from('collect_runs').update({ finished_at: new Date().toISOString(), pages: pages.slice(-80), seen: tot.seen, inserted: tot.created, updated: tot.offers, flagged: tot.flagged }).eq('id', runId);
    return json({ market, pos, of: cats.length, done, ...tot });
  } catch (e) {
    const msg = e && typeof e === 'object' && 'message' in e ? String((e as any).message) : String(e);
    await sb.from('wolt_state').update({ last_error: msg.slice(0, 400) }).eq('market_id', market);
    await sb.from('markets').update({ source_status: 'xəta', source_note: msg.slice(0, 200) }).eq('id', market);
    await sb.from('collect_runs').update({ finished_at: new Date().toISOString(), pages: pages.slice(-80), seen: tot.seen, error: msg.slice(0, 500) }).eq('id', runId);
    return json({ market, error: msg }, 500);
  }
});
