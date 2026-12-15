"""Check historical method revisions and additional local run logs by hashes and case identifiers only."""
from core import *
import argparse, os, subprocess

HIST={
    'research': ('halurust','experiments','ub_example_library','heldout_eval_private_cve',
                 'heldout_eval_private_miri','build_rag_library.py','rag_build_progress.json'),
    'artifact': ('miragent','scripts','ub_example_library','heldout_eval_private_cve','docs','results'),
}
ALSO=('heldout_eval_private_miri','Miragent-main/heldout_eval_private_miri',
      'Miragent-artifact-anonymous/results','semantic_eval_results','cve_fix_results',
      'cve_v2_rerun_results','miri_fail_results','miri_fail_results_ablation',
      'miri_fail_results_deepseek','miri_fail_results_gpt','v2_batch_results')
SUFFIX={'.json','.jsonl','.md','.csv','.log','.rs','.py','.txt','.toml','.yaml','.yml','.out'}
OMIT={'target','out','.git','__pycache__','registry','vendor','node_modules','site-packages'}
MAX=32*1024*1024

def paths(root):
    for f in sorted(root.iterdir()):
        if f.suffix in {'.log','.json','.jsonl','.csv','.txt'} and not f.name.startswith('.') and f.is_file() and not f.is_symlink():
            yield f
    for sub in ALSO:
        base=root/sub
        if not base.is_dir() or base.is_symlink():continue
        for folder,dirs,names in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in OMIT and not d.startswith(('target_','.')))
            for name in sorted(names):
                f=Path(folder)/name
                if f.suffix.lower() in SUFFIX and f.is_file() and not f.is_symlink():
                    yield f

def history(root,scope):
    def git(*opts):
        return subprocess.check_output(['git','-C',str(root),*opts])
    revs=git('rev-list','--all').decode().split()
    hashes=set()
    for rev in revs:
        tree=git('ls-tree','-r','-z',rev,'--',*HIST[scope])
        for record in tree.split(b'\0'):
            if not record:continue
            head,name=record.split(b'\t',1)
            mode,kind,h=head.split()
            path=Path(os.fsdecode(name))
            if (kind==b'blob' and mode in (b'100644',b'100755') and path.suffix.lower() in SUFFIX
                    and not OMIT.intersection(path.parts) and not any(p.startswith('target_') for p in path.parts)):
                hashes.add(h)
    info=subprocess.check_output(
        ['git','-C',str(root),'cat-file','--batch-check'],input=b''.join(h+b'\n' for h in sorted(hashes)))
    sizes={line.split()[0]:int(line.split()[-1]) for line in info.splitlines()}
    require(set(sizes)==hashes,'incomplete Git file inventory')
    return revs,sizes

def dataset_index():
    hashes=defaultdict(set)
    formal={}
    batches=defaultdict(set)
    for i,r in ROSTER.items():
        ix=original(i)
        formal[ix['case_id'].encode()]=i
        batches[r['source_batch'].encode()].add(i)
        for m in ix['members']:
            if m['sha256']!=EMPTY and set(m['roles'])&{'harness_entry','functional_test','reference_fix_source',
                   'reference_fix_patch','miri_ub_report','source_archive','reference_fixed_source_archive'}:
                hashes[m['sha256']].add(i)
    require(len(formal)==120 and len(batches)==48,'identity count mismatch')
    return hashes,formal,batches

def supplement(root):
    hashes,formal,batches=dataset_index()
    found=defaultdict(set)
    ids=re.compile(b'|'.join(sorted(map(re.escape,formal), key=len, reverse=True)))
    batches_rx=re.compile(rb'(?<![0-9A-Za-z])B[0-9]{8}-[0-9]{3}(?![0-9A-Za-z])')
    references=re.compile(rb'(?<![0-9a-fA-F])[a-f0-9A-F]{64}(?![0-9a-fA-F])')
    facts={}
    def scan(b,kind):
        h=sha(b)
        for i in hashes.get(h,()):found[i].add(kind+'-whole')
        for key in set(ids.findall(b)):found[formal[key]].add(kind+'-id')
        if b'B20' in b:
            for key in set(batches_rx.findall(b)):
                for i in batches.get(key,()):found[i].add(kind+'-batch')
        for k in set(references.findall(b)):
            for i in hashes.get(k.decode().lower(),()):found[i].add(kind+'-ref')
        return h
    local={}
    skipped=0
    for p in paths(root):
        if p.stat().st_size>MAX:
            skipped+=1
            continue
        name=p.relative_to(root).as_posix()
        require(p.resolve()==p and root in p.parents,'indirect method input')
        local[name]=scan(p.read_bytes(),'file')
    facts['working']=dict(files=len(local),over_limit=skipped,inventory=fingerprint(local))
    for label,repo in [('research',root),('artifact',root/'Miragent-artifact-anonymous')]:
        revisions,sizes=history(repo,label)
        verified={}
        with subprocess.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
            for key,n in sorted(sizes.items()):
                if n>MAX:continue
                proc.stdin.write(key+b'\n')
                proc.stdin.flush()
                header=proc.stdout.readline().split()
                require(header==[key,b'blob',str(n).encode()],'unexpected Git object')
                data=proc.stdout.read(n)
                require(len(data)==n and proc.stdout.read(1)==b'\n','invalid Git blob length')
                verified[key.decode()]=scan(data,label)
            proc.stdin.close()
            require(proc.wait()==0,'history read failed')
        facts[label]=dict(commits=len(revisions),commit_set=fingerprint(sorted(revisions)),blobs=len(verified),
                          over_limit=len(sizes)-len(verified),inventory=fingerprint(verified))
    files=Counter()
    for case in [STORE/'cases',PRIVATE/'cases']:
        for i in IDS:
            for name in ['usage.bulk.json','usage.mac.json','handoff.mac.json','decision.bulk.json',
                         'decision.mac.json','decision.json','record.json']:
                p=case/i/name
                if p.is_file() or p.is_symlink():files[name]+=1
    return dict(inventories=facts,matched={i:sorted(v) for i,v in found.items()},record_counts=dict(files),
                max_bytes=MAX,identifiers=len(formal),batch_identifiers=len(batches),digests=len(hashes))

def render(stats):
    require(not stats['record_counts'],'new records require current authorized review')
    base=keyed(MAC/'usage/groups.csv','isolation_group',ids=GROUPS)
    trace=keyed(EX/'next/remaining/groups/usage.csv',ids=IDS)
    first=load(MAC/'reconciliation/summary.json')['first_groups']
    groups=[]
    for k in dict.fromkeys(r['isolation_group'] for r in ROSTER.values()):
        old=base[k]
        ids=old['members'].split()
        require(set(ids)==set(GROUPS[k]['members'].split()),'incomplete group')
        pri='首批' if k in first else '试点' if set(ids)&set(members(41)) else '其余'
        hits=sorted(i for i in ids if i in stats['matched'])
        vals={col:sum(int(trace[i][col]) for i in ids) for col in ('negative_run_or_ingestion_statements',
              'context_provenance','access_restricted','evaluator_calibrations')}
        missing='核实提示、检索、示例、选模和调优的使用时期与方法版本'
        if hits:missing='优先核实重合材料用途，'+missing
        if vals['evaluator_calibrations']:missing+='，分开评测器校准与方法反馈'
        if vals['negative_run_or_ingestion_statements']:missing+='，当次未运行声明限于记录本身'
        groups.append(dict(group=k,priority=pri,members=old['members'],first_batch=ROSTER[ids[0]]['group_first_batch'],
                          technical=GROUPS[k]['technical'],traceable_metadata=old['traceable_metadata'],
                          **vals,overlap_ids=' '.join(hits),usage='unknown',authority='unverified',review='not_submitted',
                          next_evidence=missing,source='macos/usage/groups.csv#'+k))
    require(Counter(r['priority'] for r in groups)=={'首批':4,'试点':8,'其余':97},'group priority')
    return {'additional.json':encoded(stats),'groups.csv':table(groups),
            'summary.json':encoded(dict(inputs=root_check(),groups=len(groups),ids=120,unknown=len(groups),
               with_attributable_metadata=sum(int(g['traceable_metadata'])>0 for g in groups),
               with_negative_statements=sum(g['negative_run_or_ingestion_statements']>0 for g in groups),
               with_access_restrictions=sum(g['access_restricted']>0 for g in groups),
               with_calibration=sum(g['evaluator_calibrations']>0 for g in groups),
               groups_with_overlap=sum(bool(g['overlap_ids']) for g in groups),
               known_used=0,verified_unused=0,qualified_authority=0,signed=0))}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--methods',type=Path)
    ap.add_argument('--create',action='store_true')
    a=ap.parse_args()
    require(not a.create or a.methods,'need actual methods directory')
    data=supplement(a.methods.resolve()) if a.methods else load(OUT/'P5.39/additional.json')
    output(39,render(data),a.create)
    print(data['inventories'], 'overlap review',len(data['matched']))
