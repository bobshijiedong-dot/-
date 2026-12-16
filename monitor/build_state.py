"""Build the unit-level seen list from scraped list rows and detail pages.

Usage:
  python3 build_state.py ROUND_DATE rows1.json[,rows2.json...] details1.json[,details2.json...] state/seen_units.json

Stable unit key (user rule): building name + floor + area + total monthly rent
(rent + management fee). Agent URL parameters are ignored. Room numbers are
kept as an attribute; a room number that differs between sources is a conflict.
Each agent listing stays a separate "source", so fees from different agents are
never mixed into one total.
"""
import json, re, sys, os

UNNAMED = re.compile(r'駅\s.*階建')  # agent did not give a building name


def money(s):
    s = (s or '').replace(',', '')
    m = re.match(r'([\d.]+)万円', s)
    if m:
        return round(float(m.group(1)) * 10000)
    m = re.match(r'([\d.]+)円', s)
    return int(float(m.group(1))) if m else 0


def floors(af):
    for x in af:
        m = re.search(r'地上(\d+)階建|(\d+)階建', x)
        if m:
            return int(m.group(1) or m.group(2))
    return None


def walk(acc):
    w = [int(m.group(1)) for a in acc for m in [re.search(r'歩(\d+)分', a)] if m]
    return min(w) if w else None


def main(rnd, row_files, det_files, out):
    rows = []
    for f in row_files.split(','):
        rows += json.load(open(f))
    det = {}
    for f in det_files.split(','):
        det.update(json.load(open(f)))
    # name resolution for unnamed agent listings: same address + floors + age
    named = {}
    for r in rows:
        if not UNNAMED.search(r['name']):
            named.setdefault((r['addr'], tuple(r['age_floors'])), r['name'])
    old = json.load(open(out)) if os.path.exists(out) else {'units': {}}
    units = old['units']
    for u in units.values():
        u['seen_this_round'] = False
    for r in rows:
        if not r.get('url'):
            continue
        b = r['name']
        if UNNAMED.search(b):
            b = named.get((r['addr'], tuple(r['age_floors'])), b)
        b = re.sub(r'\s+|　', '', b)
        total = money(r['rent']) + money(r['admin'])
        m2 = (re.match(r'[\d.]+', r['area']) or [''])[0]
        key = f"{b}|{r['floor']}|{m2}|{total}"
        d = det.get(r['url'], {})
        room = (re.search(r'(\S+号室)', d.get('title', '')) or [None, None])[1]
        src = {
            'url': r['url'], 'suumo_code': r.get('bc', ''), 'agent': d.get('agent') or '未取得',
            'rent': r['rent'], 'admin': r['admin'], 'deposit': r['deposit'], 'key_money': r['key'],
            'brokerage': d.get('仲介手数料', '未标注' if d else '未取得'),
            'other_initial': d.get('ほか初期費用', '未标注' if d else '未取得'),
            'guarantor': d.get('保証会社', '未标注' if d else '未取得'),
            'insurance': d.get('損保', '未标注' if d else '未取得'),
            'contract': d.get('契約期間', '未标注' if d else '未取得'),
            'orientation': d.get('向き', '未取得') if d else '未取得',
            'structure': d.get('構造', '未取得') if d else '未取得',
            'built': d.get('築年月', '未取得') if d else '未取得',
            'conditions': d.get('条件', '未取得') if d else '未取得',
            'features': d.get('設備', '') if d else '',
            'room': room, 'suumo_new_flag': r.get('new', False),
            'info_updated': d.get('情報更新日', ''), 'last_seen': rnd,
        }
        u = units.get(key)
        if not u:
            u = units[key] = {
                'building': b, 'address': r['addr'], 'access': r['access'],
                'building_floors': floors(r['age_floors']), 'age_floors': r['age_floors'],
                'floor': r['floor'], 'layout': r['madori'], 'area_m2': m2, 'total': total,
                'walk_min': walk(r['access']), 'first_seen': rnd, 'searches': [], 'sources': {},
            }
        u['last_seen'] = rnd
        u['seen_this_round'] = True
        for s in r['search'].split(','):
            if s not in u['searches']:
                u['searches'].append(s)
        prev = u['sources'].get(r['url'])
        if prev and prev.get('agent') != '未取得' and src['agent'] == '未取得':
            continue  # keep the richer copy
        u['sources'][r['url']] = src
    for u in units.values():
        u['tower'] = (u['building_floors'] or 0) >= 20
        t, a = u['total'], float(u['area_m2'] or 0)
        u['tier'] = ('core' if 150000 <= t <= 180000 and 35 <= a <= 50 else
                     'stretch' if 180000 < t <= 220000 and 40 <= a <= 50 else 'out_of_range')
        if not u['seen_this_round']:
            u['status'] = 'not_seen_this_round'
        else:
            u['status'] = 'listed'
    json.dump({'round': rnd, 'key_rule': '楼名|楼层|面积|合计月租', 'units': units},
              open(out, 'w'), ensure_ascii=False, indent=1)
    print(len(units), 'units')


if __name__ == '__main__':
    main(*sys.argv[1:5])
