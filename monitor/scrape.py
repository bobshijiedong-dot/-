"""SUUMO chintai list-page scraper. Usage: python3 scrape.py specs.json out.json
Caches raw HTML in $SUUMO_RAW (default ../.cache). Read-only GET requests, 1.2 s apart."""
import re, sys, json, time, subprocess, html, os, hashlib
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
RAW=os.environ.get("SUUMO_RAW",os.path.join(os.path.dirname(os.path.abspath(__file__)),"..",".cache"))
os.makedirs(RAW,exist_ok=True)
def fetch(url):
    fn=os.path.join(RAW,hashlib.md5(url.encode()).hexdigest()+'.html')
    if not os.path.exists(fn):
        r=subprocess.run(['curl','-s','-A',UA,'--max-time','40','-o',fn,'-w','%{http_code}',url],capture_output=True,text=True)
        if r.stdout!='200': raise SystemExit(f'HTTP {r.stdout} {url}')
        time.sleep(1.2)
    return open(fn,encoding='utf-8',errors='replace').read()
def txt(s): return html.unescape(re.sub(r'<[^>]+>','',s)).strip()
def parse(h):
    out=[]
    for blk in h.split('<div class="cassetteitem">')[1:]:
        g=lambda p: (re.search(p,blk,re.S).group(1) if re.search(p,blk,re.S) else '')
        b={'type':txt(g(r'cassetteitem_content-label">(.*?)</div>')),
           'name':txt(g(r'cassetteitem_content-title">(.*?)</div>')),
           'addr':txt(g(r'cassetteitem_detail-col1">(.*?)</li>')),
           'access':[txt(x) for x in re.findall(r'cassetteitem_detail-text"[^>]*>(.*?)</div>',blk,re.S)],
           'age_floors':[txt(x) for x in re.findall(r'<div>(.*?)</div>',g(r'cassetteitem_detail-col3">(.*?)</li>'),re.S)]}
        for tr in re.findall(r'<tr class="js-cassette_link">(.*?)</tr>',blk,re.S):
            tds=re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S)
            r=dict(b)
            r['new']='newarrival' in tr
            r['floor']=txt(tds[2]) if len(tds)>2 else ''
            gg=lambda p:(txt(re.search(p,tr,re.S).group(1)) if re.search(p,tr,re.S) else '')
            r['rent']=gg(r'price--rent">(.*?)</span></span>') or gg(r'price--rent">(.*?)</span>')
            r['admin']=gg(r'price--administration">(.*?)</span>')
            r['deposit']=gg(r'price--deposit">(.*?)</span>')
            r['key']=gg(r'price--gratuity">(.*?)</span>')
            r['madori']=gg(r'cassetteitem_madori">(.*?)</span>')
            r['area']=gg(r'cassetteitem_menseki">(.*?)</span>')
            r['tags']=[txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>',g(r'cassetteitem-taglist">(.*?)</ul>') if False else (re.search(r'cassetteitem-taglist">(.*?)</ul>',tr,re.S).group(1) if re.search(r'cassetteitem-taglist">(.*?)</ul>',tr,re.S) else ''),re.S)]
            l=re.search(r'href="(/chintai/(?:jnc|bc)_[^"?]+)',tr)
            r['url']='https://suumo.jp'+l.group(1) if l else ''
            v=re.search(r'class="js-clipkey" type="hidden" value="(\d+)"',tr)
            r['bc']=v.group(1) if v else ''
            out.append(r)
    return out
def scrape(url,label,maxpages=40):
    rows=[];h=fetch(url)
    hit=re.search(r'paginate_set-hit">\s*([\d,]+)',h); hit=hit.group(1) if hit else '?'
    pages=[int(x) for x in re.findall(r'[?&]page=(\d+)',html.unescape(h))]; npg=max(pages) if pages else 1
    rows+=parse(h)
    for p in range(2,min(npg,maxpages)+1):
        rows+=parse(fetch(url+f'&page={p}'))
    for r in rows: r['search']=label
    print(f'{label}: hit={hit} pages={npg} rows={len(rows)}',file=sys.stderr)
    return rows
if __name__=='__main__':
    specs=json.load(open(sys.argv[1])); allrows=[]
    for s in specs: allrows+=scrape(s['url'],s['label'])
    json.dump(allrows,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
