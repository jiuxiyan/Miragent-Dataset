"""Build a self-contained reviewer view from safe, public descriptive fields."""
from pathlib import Path
from ..common import canonical, check, read


def render(rows, observations):
    payload = []
    for row in rows:
        i = row['编号']
        goals = [dict(id=g['目标'], scope=g['复核范围'], behavior=g['观察量'], contrast=g['可识别差异'],
                      configs=g['配置数'], limit=g['主检查边界'], extra=g['专项说明']) for g in observations if g['编号'] == i]
        criteria = next(g for g in observations if g['编号'] == i)
        payload.append(dict(i=i, crate=row['包名'], version=row['原版'], ref=row['实测参考'],
                            batch=row['批次'], old=row['fr7子项数'], total=row['必过子项'],
                            correction=row['纠正合计'], configs=row['配置'], prior=row['既有来源'],
                            goals=goals, initial=row['初筛与边界'], normal=criteria['适用条件'],
                            variation=criteria['允许变化或限制'], unit=row['严格单元']))
    check(len(payload) == 119 and sum(len(x['goals']) for x in payload) == 172, 'offline tables')
    body = canonical(payload).replace(b'<', b'\\u003c').replace(b'>', b'\\u003e').replace(b'&', b'\\u0026')
    template = read(Path(__file__).with_name('report.html'))
    check(template.count(b'__RECORDS__') == 1, 'review template')
    return template.replace(b'__RECORDS__', body)
