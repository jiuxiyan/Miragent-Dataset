import re
from ..common import check


def transcript(rc, out, err, count, negative=0, positive=None):
    """Require measured values, ordered checkpoints and an attributable, isolated contrast."""
    check(type(rc) is int and type(count) is int and 0 < count <= 8 and type(negative) is int
          and 0 <= negative <= count, 'invalid comparison arguments')
    if not negative:
        lines = out.splitlines(keepends=True)
        check(rc == 0 and not err and len(lines) == count and
              all(re.fullmatch(rb'ok\t%d\t[^\r\n\t]+\n' % n, line) for n, line in enumerate(lines, 1)),
              'incomplete normal observations')
        return lines
    check(positive and len(positive) == count and rc == 71 and out == b''.join(positive[:negative-1])
          and re.fullmatch(rb'mismatch\t%d\t[^\r\n\t]+\n' % negative, err)
          and err.split(b'\t', 2)[2] != positive[negative-1].split(b'\t', 2)[2],
          'unattributed or equal substitution')
    return err
