"""Small smoke test of nine benign, assertion-based examples from the original package."""
import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path
from stage import require, rows, sha, stage, sums

EXPECTED = {
    "A-005": "bra legal control clean: [1, 2, 3, 4]",
    "A-007": "legal control ok: 4 clean initialized zero samples",
    "A-008": "compact_arena nano roundtrip ok: 10 21 30",
    "A-019": "reorder legal control clean: [40, 60, 90, 50, 70]",
    "A-020": "rgb u8 legal control clean: len=3 sum=6",
    "A-062": "intaglio control clean: len=2 first=abc second=xyz",
    "A-073": "abox legal control clean: 2048",
    "A-074": "atom legal control clean: 7",
    "A-117": "obstack legal control clean: 7 9 11",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new JSONL outside the source tree")
    args = parser.parse_args()
    env = os.environ.copy()
    env.update(CARGO_NET_OFFLINE="true", MIRIFLAGS="", RUSTFLAGS="")
    for k in ("RUSTC_WRAPPER","RUSTC_WORKSPACE_WRAPPER","CARGO_ENCODED_RUSTFLAGS","CARGO_TARGET_DIR"):
        env.pop(k,None)
    def version(*args):
        return subprocess.check_output(args, text=True, env=env).strip()
    tools = {"rustc":version("rustc","-vV"), "cargo":version("cargo","-V"),
             "miri":version("cargo","miri","--version")}
    cases = {r["a_id"]:r for r in rows("cases.jsonl")}
    projects = rows("projects.jsonl")
    index = sums()
    output = []
    with tempfile.TemporaryDirectory() as d:
        for cid, expected in EXPECTED.items():
            name = "project-01" if cid=="A-062" else "project-02"
            dest = Path(d).resolve()/cid
            stage(cases[cid],[r for r in projects if r["a_id"]==cid],dest,index)
            cwd = dest/"checks"/name
            source = cwd/"src/bin/legal_control.rs"
            require("forbid(unsafe_code)" in source.read_text(), "unexpected control")
            cmd = ["cargo","miri","run","--quiet","--locked","--offline","--bin","legal_control"]
            r = subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=180)
            ok = r.returncode==0 and r.stdout.strip()==expected
            output.append({"a_id":cid,"project":name,"role":"legal_control_only",
                "archive_sha256":cases[cid]["source_sha256"],"control_sha256":sha(source.read_bytes()),
                "tools":tools,"profile":"dev","miriflags":"","rustflags":"","seed":"default",
                "command":cmd,"exit_code":r.returncode,"stdout":r.stdout,
                "stderr":r.stderr.replace(str(dest.parent),"<TEMP>").replace(str(Path.home()),"<HOME>"),
                "expected_stdout":expected,"matched":ok})
            print(cid,ok,r.returncode,flush=True)
    with args.output.open("x",encoding="utf8") as f:
        for r in output:
            f.write(json.dumps(r,ensure_ascii=False)+"\n")
    if not all(x["matched"] for x in output):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
