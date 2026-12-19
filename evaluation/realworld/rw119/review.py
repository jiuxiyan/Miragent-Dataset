"""Render the offline catalog using public fields only."""
from pathlib import Path
from .common import canonical, read


def render(tasks):
    rows = []
    for t in tasks:
        item = {k: t[k] for k in ('a_id', 'package', 'version', 'admitted_at', 'group', 'source_group',
                                   'crate_group', 'optional_fold', 'evidence', 'goals', 'configurations',
                                   'subchecks', 'ordinary', 'repair', 'reference', 'semantic_decision', 'flags')}
        item['peers'] = [x['a_id'] for x in tasks if x['a_id'] != t['a_id'] and
                         x['archive_sha256'] == t['archive_sha256']]
        rows.append(item)
    page = read(Path(__file__).with_name('review.html'))
    data = canonical(rows).replace(b'<', b'\\u003c').replace(b'>', b'\\u003e').replace(b'&', b'\\u0026')
    return page.replace(b'__RECORDS__', data)
