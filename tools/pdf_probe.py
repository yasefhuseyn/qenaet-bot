import requests, fitz, re
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}
for u in ["https://www.tamstore.az/uploads/1795671298-6b07c5024a802.pdf","https://rahatmarket.az/assets/files/rahat_market_19_noyabr_2_dekabr.pdf"]:
    r=requests.get(u,headers=UA,timeout=60); print("PDF",u,r.status_code,len(r.content))
    if r.status_code!=200: continue
    d=fitz.open(stream=r.content,filetype="pdf"); t="".join(p.get_text() for p in d)
    print("PAGES",len(d),"TEXTLEN",len(t),"PRICES",len(re.findall(r"\d+[.,]\d{2}",t)),"IMGS",sum(len(p.get_images()) for p in d))
    print("SAMPLE",repr(t[:1500]))
for u in ["https://www.tamstore.az/","https://rahatmarket.az/","https://www.tamstore.az/kataloq","https://rahatmarket.az/kataloq"]:
    try:
        r=requests.get(u,headers=UA,timeout=30); print("PAGE",u,r.status_code,len(r.text),sorted(set(re.findall(r'href="([^"]*(?:pdf|katalog|jurnal|endirim|aksiya|kampaniya)[^"]*)"',r.text,re.I)))[:15])
    except Exception as e: print("PAGE",u,"ERR",e)
