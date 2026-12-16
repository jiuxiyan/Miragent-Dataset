"""Render the frozen v1.0 selection view without external resources or live repository access."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dataset as d, json
from reader import check
import argparse

def render():
    records,stamp,base=d.open_release()
    data={r['a_id']:r for r in records}
    table=d.parse_table((base/'status.zh.csv').read_bytes())
    groups={g['isolation_group']:g['original_members'].split()for g in d.parse_table((base/'groups.csv').read_bytes())}
    rows=[]
    for z in table:
        i=z['原编号']
        active=i in data
        q=dict(id=i,c=z,ok=active,four=False,prior=False,peers=groups[z['隔离组']],sha={})
        check(all(not x.startswith(('=','+','-','@','\t','\r'))for x in z.values()),'unsafe exported cell')
        if active:
            r=data[i]
            n=r['normal']
            ends=n['endpoints']
            q['prior']='prior_method_link'in r['risks']
            q['four']=all(r['materials'][k]for k in d.BASIS[:4])
            q['sha']={'冻结记录':r['frozen_sha256'],'正常客户端':n['client'],'旧版锁':ends['old']['lock'],
                '参考版锁':ends['reference']['lock'],'旧版验收':ends['old']['acceptance'],
                '参考版验收':ends['reference']['acceptance']}
        rows.append(q)
    check(len(rows)==120 and len(records)==114 and len({r['isolation_group']for r in records})==105 and
          len({r['crate']for r in records})==108 and len(d.select(records,technical=True))==4,'v1.0 population')
    js=json.dumps(dict(rows=rows,columns=list(table[0])),ensure_ascii=False,separators=(',',':'))
    js=js.replace('&',r'\u0026').replace('<',r'\u003c').replace('>',r'\u003e')
    raw=(d.ROOT/'explorer.html').read_text()
    check(raw.count('%%DATA%%')==raw.count('%%STAMP%%')==1,'template markers')
    return raw.replace('%%STAMP%%',stamp[:16]).replace('%%DATA%%',js).encode()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    opt=p.parse_args()
    out=d.ROOT/'P5.72/index.html'
    result=render()
    if opt.create:
        with out.open('xb')as f:
            f.write(result)
    check(out.read_bytes()==result,'stale application')
    print('Verified offline index',len(result))
