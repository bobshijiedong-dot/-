"""SUUMO chintai detail-page parser. Usage: python3 detail.py urls.json out.json"""
import re,html,json,sys,os
sys.path.insert(0,os.path.dirname(__file__))
from scrape import fetch
def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<br\s*/?>',' ',re.sub(r'<[^>]+>',' ',s)))).strip()
def parse_detail(h):
    d={}
    m=re.search(r'<h1[^>]*class="section_h1-header-title"[^>]*>(.*?)</h1>',h,re.S); d['title']=clean(m.group(1)) if m else ''
    for th,td in re.findall(r'<th[^>]*>(.*?)</th>\s*<td[^>]*>(.*?)</td>',h,re.S):
        k=clean(th)
        if k and len(k)<20 and k not in d: d[k]=clean(td)
    m=re.search(r'class="property_view_note-emphasis">(.*?)</span>',h,re.S); d['賃料']=clean(m.group(1)) if m else ''
    for lab in ['管理費・共益費','敷金','礼金','保証金','敷引・償却']:
        m=re.search(lab+r':\s*(.*?)</span>',h,re.S); d[lab]=clean(m.group(1)) if m else ''
    m=re.search(r'部屋の特徴・設備</h2>(.*?)</div>\s*</div>',h,re.S)
    d['設備']=clean(m.group(1)) if m else ''
    m=re.search(r'<div class="bgc-wht ol-g">(.*?)</div>',h,re.S)
    d['設備']=d['設備'] or (clean(m.group(1)) if m else '')
    pts=re.findall(r'(?:POINT|ポイント|キャンペーン|おすすめ)</[^>]+>(.*?)</(?:div|section)>',h,re.S)
    d['agent_note']=' / '.join(clean(p) for p in pts)[:800]
    m=re.search(r'<div class="itemcassette-header-ttl">(.*?)</div>',h,re.S); d['agent']=clean(m.group(1)) if m else ''
    m=re.search(r'viewform_advance_shop-name">(.*?)</',h,re.S); d['agent']=d['agent'] or (clean(m.group(1)) if m else '')
    m=re.search(r'情報掲載元物件は<a href="([^"]+)"',h); d['bc_url']='https://suumo.jp'+m.group(1) if m else ''
    body=re.sub(r'<script.*?</script>|<style.*?</style>|<!--.*?-->','',h,flags=re.S)
    body=clean(body)
    for kw in ['仲介手数料','外国','楽器','防音','角部屋','角住戸','定期借家','契約期間','普通借家','南向','更新料']:
        d['kw_'+kw]=[body[max(0,m.start()-60):m.start()+90] for m in re.finditer(kw,body)][:4]
    return d
if __name__=='__main__':
    urls=json.load(open(sys.argv[1])); out={}
    for u in urls:
        try: out[u]=parse_detail(fetch(u))
        except SystemExit as e: out[u]={'error':str(e)}
    json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
    print(len(out))
