"""Reproducible checks on collected public directory observations; no live telemetry."""
import csv
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def normalize(value):
    return re.sub(r'[^a-z0-9가-힣]', '', value.lower())

def postcode_kind(address):
    if re.search(r'\b\d{5}$', address): return 'five_digit'
    if re.search(r'\b\d{3}-\d{3}$', address): return 'legacy_format'
    return 'review_format'

def audit(data):
    db = sqlite3.connect(':memory:')
    db.executescript("""
    CREATE TABLE directory(locale TEXT, pos INTEGER, name TEXT, address_count INTEGER,
      PRIMARY KEY(locale,pos));
    CREATE TABLE addresses(locale TEXT, pos INTEGER, address TEXT, normalized TEXT, postcode_kind TEXT);
    CREATE TABLE details(site_id TEXT,locale TEXT,stalls INTEGER,max_kw INTEGER,
       PRIMARY KEY(site_id,locale));
    """)
    lookup = {}
    exceptions = []
    def flag(rule, key, observed, action, sources):
        exceptions.append(dict(rule=rule,record=key,observed=observed,review_action=action,source_urls=list(dict.fromkeys(sources))))
    for r in data['directory']:
        key=(r['locale'],r['list_position']);lookup[key]=r
        db.execute('INSERT INTO directory VALUES(?,?,?,?)',(*key,r['name'],len(r['addresses'])))
        for a in r['addresses']:
            db.execute('INSERT INTO addresses VALUES(?,?,?,?,?)',(*key,a,normalize(a),postcode_kind(a)))
        if len(r['addresses'])>1:
            flag('MULTI_ADDRESS',f'{key[0]}:{key[1]}',f"{r['name']} | {len(r['addresses'])} address blocks",
                 'Verify each directional site ID; never count directory headings as sites.',[r['source_url']])
        for a in r['addresses']:
            if postcode_kind(a)!='five_digit':
                flag('POSTCODE_FORMAT',f'{key[0]}:{key[1]}',a,'Validate against current address master; preserve original value.',[r['source_url']])
        if r['access']['restricted_hours']:
            flag('ACCESS_WINDOW',f'{key[0]}:{key[1]}',f"{r['name']}: {', '.join(r['access']['restricted_hours'])}",
                 'Check effective period and property access before publishing 24/7 status.',[r['source_url']])
    shared=db.execute("""SELECT normalized, group_concat(pos), count(DISTINCT pos) FROM addresses
        WHERE locale='en' GROUP BY normalized HAVING count(DISTINCT pos)>1 ORDER BY normalized""").fetchall()
    for _, positions, count in shared:
        rows=[lookup[('en',int(p))] for p in positions.split(',')]
        flag('SHARED_ADDRESS',positions,' / '.join(r['name'] for r in rows),'Retain separate identities until site IDs and locations reconcile.',[r['source_url'] for r in rows])
    by_id={}
    for r in data['details']:
        db.execute('INSERT INTO details VALUES(?,?,?,?)',(r['site_id'],r['locale'],r['stalls'],r['max_kw']))
        by_id.setdefault(r['site_id'],{})[r['locale']]=r
    pairs=db.execute("""SELECT a.site_id, a.stalls=b.stalls AND a.max_kw=b.max_kw
        FROM details a JOIN details b ON a.site_id=b.site_id WHERE a.locale='en' AND b.locale='ko' ORDER BY a.site_id""").fetchall()
    for site_id, numeric_match in pairs:
        en,ko=by_id[site_id]['en'],by_id[site_id]['ko']
        urls=[en['source_url'],ko['source_url']]
        if not numeric_match:
            flag('CAPACITY_MISMATCH',site_id,f"EN {en['stalls']} / {en['max_kw']}kW; KO {ko['stalls']} / {ko['max_kw']}kW",'Reconcile source and effective version.',urls)
        differing=[field for field in ('floor','zone','gate','parking','ramp_note') if en['access'][field]!=ko['access'][field]]
        if differing:
            flag('ACCESS_DETAIL_GAP',site_id,ko['name']+' | '+', '.join(f"{f}: EN {en['access'][f] or 'not displayed'} / KO {ko['access'][f] or 'not displayed'}" for f in differing),
                 'Verify driver-facing entry instructions in all relevant channels; do not infer closed status.',urls)
        if en['hours_24_7']!=ko['hours_24_7'] or en['other_ev_support']!=ko['other_ev_support']:
            flag('SERVICE_FIELD_REVIEW',site_id,'Hours or explicit EV eligibility differ','Confirm authoritative status and locale publishing.',urls)
    for site_id in sorted(by_id):
        plugs=[x for x in data['connector_observations'] if x['site_id']==site_id]
        if plugs:
            site=next(iter(by_id[site_id].values()))
            if sum(x['count'] for x in plugs)>site['stalls']:
                flag('CONNECTOR_OVERCOUNT',site_id,f"Physical stalls {site['stalls']}; connector entries {sum(x['count'] for x in plugs)}",
                    'Maintain separate stall and connector grain; never sum alternative connector counts.',[site['source_url']]+[x['source_url'] for x in plugs])
    result=dict(directory_rows=dict(db.execute('SELECT locale,count(*) FROM directory GROUP BY locale')),
        detail_rows=len(data['details']), site_ids=len(by_id), paired_sites=len(pairs),
        capacity_matches=sum(x[1] for x in pairs), shared_address_groups=len(shared),
        exception_counts=dict(sorted(Counter(r['rule'] for r in exceptions).items())),
        exceptions=exceptions)
    db.close()
    return result

def main():
    data=json.loads((ROOT/'data/observations.json').read_text())
    result=audit(data)
    out=ROOT/'output';out.mkdir(exist_ok=True)
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    with (out/'exceptions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,lineterminator='\n',fieldnames=['rule','record','observed','review_action','source_urls'])
        writer.writeheader()
        writer.writerows({**r,'source_urls':' | '.join(r['source_urls'])} for r in result['exceptions'])
    print(json.dumps({k:v for k,v in result.items() if k!='exceptions'},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
