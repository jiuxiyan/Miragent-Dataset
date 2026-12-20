"""P5.144: boundaries, early observations, and the one extra corrected ownership control."""
from .controls import PILOT, BULK, EMPTY, generate, transcript
from .baseline import private
from .design import design
from ..common import check, ids, index, load, mark, read, sha, jsonlines, packed, verify_files, csvbytes

CORRECTION = 'f6ef1d528120ac013ac02a1cc928301f1939edd97cf8f80101177586a306881d'
REVIEW = '3e6e8a6d3ca42c4eb75efba77297f71e001e91594a5a3919f566e0372a5e1e93'
# These six observations are not a second denominator. Keep both sides even when neither agrees.
DISPOSITIONS = {
    'A-001': ('first-comparison', 'old_difference',
              '只用正常前端取出核实克隆、顺序和交换。另一种取出顺序在初筛时两端有差异。'),
    'A-005': ('first-comparison', 'both_different',
              '可重试错误后取回输入并重建读取器。原读取器直接继续读取的行为仍有争议。'),
    'A-037': ('first-comparison', 'old_aborted',
              '检查公开指令对象的类型和长度。原生开发档的完整解码在原版未正常结束。'),
    'A-089': ('first-comparison', 'separate_correction',
              '保留进度检查，另将拥有值的转移单列为纠正项，原版结果不作期望。'),
    'L-005': ('native-first', 'old_aborted',
              '检查合法文档的尾字段。另一种紧凑表示在原版开发档未正常结束。'),
    'L-054': ('combined-edits', 'both_different',
              '验证单独的追加、替换和不变输入。复合编辑未满足预期，保留未决。'),
}
# Explicitly bound any inference that would require unsafe, undocumented or unstable behavior.
BOUNDARIES = {
    ('A-005', 1): '恢复后重建读取器，不能推及同一个读取器的恢复。',
    ('A-037', 1): '核实指令对象的类型、长度和复制，未直接约束完整解码器。',
    ('A-089', 1): '按类型进度和拥有值转移核实。未读出未初始化槽或直接比较底层字节。',
    ('A-090', 1): '仅校验公开数组的克隆、值与缺失位，不推及外部接口指针所有权。',
    ('A-116', 1): '核查空分配器记账，未直接调用要求额外内存承诺的扩容接口。',
    ('A-116', 3): '用安全分配过程核查空间守恒，不推及底层扩容路径。',
    ('L-030', 1): '核查空队列尾弹出、非空队列尾值和剩余次序，未直接检验非空尾弹出。',
    ('L-060', 1): '核查合法列表的复制和成员内容，不推及跨类型重解释。',
    ('L-061', 1): '检查版本选择、变长数据与字段往返，不推及所有外部布局。'
}


def correction(root, primary):
    p = private(root) / 'correction/A-089'
    check(sha(read(p / 'main.rs')) == CORRECTION and read(p / 'main.rs') ==
          read(private(root) / 'plans/check.rs') + read(p / 'source.rs'), 'ownership source')
    rows = []
    for side in ('old', 'reference'):
        arm = p / side
        d = load(arm / 'record.json')
        check(sha(read(arm / 'build.stderr')) == d['build_stderr'], 'ownership diagnostics')
        base = primary[side]
        check(d['client'] == CORRECTION and d['side'] == side and d['source'] == base['tree']
              and all(d[k] == base[k] for k in ('lock', 'manifest', 'profile')), 'ownership endpoint')
        for j, item in enumerate(d['runs']):
            out, err = (read(arm / (str(j) + '.' + stream)) for stream in ('stdout', 'stderr'))
            check(item['stdout'] == sha(out) and item['stderr'] == sha(err), 'ownership stream')
            if side == 'reference' and j < 3:
                valid = transcript(item['code'], out, err, 1)
            elif side == 'reference':
                transcript(item['code'], out, err, 1, 1, valid)
            else:
                check(out == b'' and err.startswith(b'mismatch\t1\t'), 'unmatched original')
        rows.append(d)
    return dict(a_id='A-089', rule='correct', client=CORRECTION, old=rows[0], reference=rows[1],
                check=mark(['normal-ownership-v1', primary['client_plan']['checks'][0], CORRECTION]))


def check_correction(c, primary):
    check(c['rule'] == 'correct' and c['a_id'] == 'A-089' and c['client'] == CORRECTION
          and c['check'] == mark(['normal-ownership-v1', primary['client_plan']['checks'][0], CORRECTION]),
          'ownership check')
    for side in ('old', 'reference'):
        d, base = c[side], primary[side]
        obs = d['runs']
        check(d['side'] == side and d['source'] == base['tree'] and d['client'] == CORRECTION
              and d['build_code'] == 0 and d['rule'] == 'correct' and d['a_id'] == 'A-089'
              and all(d[k] == base[k] for k in ('profile', 'manifest', 'lock'))
              and len(obs) == 4 and obs[:3] == [obs[0]]*3
              and all(not o['arguments'] for o in obs[:3]) and obs[3]['arguments'] == ['1']
              and (obs[0]['code'] == 71 and obs[0]['stdout'] == EMPTY and obs[0]['stderr'] != EMPTY
                   if side == 'old' else
                   obs[0]['code'] == 0 and obs[0]['stderr'] == EMPTY and obs[0]['stdout'] != EMPTY)
              and obs[3]['code'] == 71 and obs[3]['stdout'] == EMPTY and obs[3]['stderr'] != EMPTY
              and obs[0] != obs[3], 'unconfirmed ownership comparison')
    check(c['old']['runs'][3] == c['reference']['runs'][3], 'different substitutes')


def notes(root):
    entries = []
    for i, (folder, state, reason) in DISPOSITIONS.items():
        endpoints = []
        for side in ('old', 'reference'):
            d = private(root) / 'internal/calibration' / i / folder / side
            run = d / 'logs'
            out = read(run / 'positive-1.stdout')
            err = read(run / 'positive-1.stderr')
            category = 'matched' if out.startswith(b'ok\t') and not err else (
                'different' if err.startswith(b'mismatch\t') else 'incomplete')
            endpoints.append(dict(side=side, client=sha(read(d / 'client.rs')), stdout=sha(out),
                                  stderr=sha(err), observation=category))
        check(endpoints[0]['client'] == endpoints[1]['client'], 'different initial clients')
        entries.append(dict(a_id=i, state=state, reason=reason, endpoints=endpoints))
    return entries


def review(root=None, create=False):
    pairs = index(generate(PILOT, root) + generate(BULK, root))
    case = pairs['A-089']
    c = correction(root, case) if root else load(BULK / 'ownership.json')
    check_correction(c, case)
    failures = notes(root) if root else list(ids(BULK / 'initial.jsonl').values())
    check([x['a_id'] for x in failures] == list(DISPOSITIONS), 'early comparison roster')
    for x in failures:
        k = x['a_id']
        _, state, reason = DISPOSITIONS[k]
        check(x['state'] == state and x['reason'] == reason and
              [p['observation'] for p in x['endpoints']] == [
                  'incomplete' if state == 'old_aborted' else 'different',
                  'different' if state == 'both_different' else 'matched'], 'early comparison ' + k)
    data = {'initial.jsonl': jsonlines(failures), 'ownership.json': packed(c)}
    observations = []
    for row in design(root):
        i, n = row['a_id'], row['ordinal']
        d = pairs[i]
        limits = BOUNDARIES.get((i, n))
        observations.append(dict(编号=i, 题内序号=n, 目标=row['goal'], 配置数=len(row['bindings']),
            观察量=row['behavior'], 对照差异=row['contrast'], 观察范围='部分或相邻' if limits else '正常行为',
            范围说明=limits or '仅限已登记的正常输入和行为约束。', 判定='保持和另列纠正' if i == 'A-089' else '保持',
            试验前记录=DISPOSITIONS.get(i, (None, 'none'))[1], 检查标识=row['check'],
            原端回执=sha(packed(d['old'])), 参考回执=sha(packed(d['reference']))))
    data['coverage.zh.csv'] = csvbytes(observations)
    check(sum(x['观察范围'] == '部分或相邻' for x in observations) == len(BOUNDARIES), 'unmatched limit')
    pin = mark({k: sha(v) for k, v in data.items()})
    check(pin == REVIEW, 'scope review pin')
    verify_files(BULK, data, create)
    return pin


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--controlled')
    ap.add_argument('--create', action='store_true')
    a = ap.parse_args()
    print(review(a.controlled, a.create))
