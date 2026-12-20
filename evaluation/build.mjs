// Node.js 18+. Rebuild derived records from the immutable A120 inventory.
import {readFileSync, writeFileSync, mkdirSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {resolve,dirname} from "node:path";
const here=dirname(fileURLToPath(import.meta.url));
const dir=resolve(here,"data");
function build(read) {
  const base = "Miragent-A120/";
  const doc = read("Miragent A级数据集全量目录（120条）.md").replace(/\\([\-_.+~*[\]()<>\\#!])/g, "$1");
  const must = (b, msg) => { if (!b) throw Error(msg) };
  const records = JSON.parse(read(base + "package_coverage.json"));
  const manifest = read(base + "input_manifest.jsonl").trim().split(/\r?\n/).map(x => JSON.parse(x));
  const sums = new Map(read(base + "SHA256SUMS").trimEnd().split("\n").map(l => [l.slice(66), l.slice(0,64)]));
  const blocks = [...doc.matchAll(/^### (A-\d{3}) (.*)\n([\s\S]*?)(?=^## |^### |(?![\s\S]))/gm)];
  const data = [], projects = [], recovery = [], history = [];
  const ev = { "是":true, "否":false, "未记录":null };
  const compile = new Set(["A-075","A-078","A-082","A-119"]);
  const csv = rows => [Object.keys(rows[0]), ...rows.map(x => Object.values(x))]
    .map(row => row.map(v => '"' + String(v ?? "").replaceAll('"','""') + '"').join(",")).join("\n") + "\n";
  const jsonl = rows => rows.map(x => JSON.stringify(x) + "\n").join("");
  const seen = new Map();
  const parent = new Map();
  function root(x) {
    while (parent.get(x) !== x) x = parent.get(x);
    return x;
  }
  function group(id, signal) {
    if (!signal) return;
    const prev = seen.get(signal);
    if (!prev) { seen.set(signal,id); return }
    const [a,b] = [root(id), root(prev)].sort();
    parent.set(b,a);
  }
  must(blocks.length === manifest.length && manifest.length === 120, "catalog length");
  for (const [i,m] of manifest.entries()) {
    const id = m.a_id, b = blocks[i];
    const row = Object.fromEntries([...b[3].matchAll(/^\*\*(.*?)\*\*：(.*)$/gm)].map(x => [x[1],x[2]]));
    const dir = "cases/" + id + "/";
    const t = JSON.parse(read(base + dir + "task.json"));
    must(b[1]===id && b[2]===t.crate && row["身份"].split("；")[0]===t.case_id &&
      row["版本对"].split(" → ")[0]===t.vulnerable_version, id + " identity");
    for (const key of ["a_id","case_id","crate","vulnerable_version","source_sha256","harness_status"])
      must(m[key] === t[key], id + " " + key);
    must(sums.get(dir+t.source_archive) === t.source_sha256 && t.source_checksum_verified===true, id + " archive");
    must(m.harness_project_count === t.harness_projects.length, id+" project count");
    const repo = row["身份"].match(/仓库：\[来源\]\((.*?)\)/)?.[1] || null;
    const commits = [...new Set(row["修复定位"].match(/\b[0-9a-f]{40}\b/gi) || [])];
    parent.set(id,id);
    group(id,"crate:"+t.crate);
    group(id,repo?.toLowerCase().replace(/(\.git)?\/?$/,""));
    group(id,t.source_sha256);
    for (const sha of commits) group(id,"fix:"+sha);
    const [snapshot,family] = row["快照与分类"].split("；");
    const [review,api,packed] = row["保留治理字段"].split("；").map(s => s.split("=")[1]);
    const trace = row["复现harness"] === "未记录" ? null : row["复现harness"];
    const batch = trace?.match(/(?:batch-evidence\/B|batch-)(\d{8}-\d{3})/)?.[1];
    const gate = row["编译门"].startsWith("原负例");
    const endpoint = row["版本对"].split(" → ")[1].split(/[（；]/)[0];
    const track = compile.has(id) ? "compile" : "runtime";
    const local = [];
    for (const h of t.harness_projects) {
      const rel = dir+h.directory+"/";
      const file = n => sums.has(rel+n) ? read(base+rel+n) : null;
      const toml = file("Cargo.toml"), lock = file("Cargo.lock"), cfg = file(".cargo/config.toml");
      const name = toml.split("[package]")[1].split("\n[")[0].match(/^name\s*=\s*"([^"]+)"/m)[1];
      const pkgs = lock?.split("[[package]]").slice(1) || [];
      const localPkgs = pkgs.filter(s => !/^source\s*=/m.test(s)).map(s => s.match(/^name\s*=\s*"([^"]+)"/m)[1]);
      const paths = [...toml.matchAll(/\bpath\s*=\s*"((?!src\/)[^"]+)"/g)].map(x => x[1]);
      const deps = paths.slice(1).map(p => p.split("/").pop());
      const files = [...sums.keys()].filter(p=>p.startsWith(rel+"src/") && p.endsWith(".rs"))
        .map(p=>p.slice(rel.length)).sort();
      const issues = [];
      if (h.private_in_crate_probe || id==="A-113") issues.push("adapter_review");
      if (deps.length) issues.push("external_paths");
      if (cfg && /^directory\s*=/m.test(cfg)) issues.push("source_override");
      if (!lock) issues.push("lock_missing");
      if (lock && !localPkgs.includes(name)) issues.push("lock_name");
      if (!paths.length) issues.push("registry_target");
      const rec = {a_id:id, project:h.directory.split("/").pop(), original_package:name,
        original_manifest_sha256:sums.get(rel+"Cargo.toml"), binding:!paths.length?"registry":paths[0][0]==="/"?"absolute":"relative",
        additional_local_deps:deps, registry_packages:lock ? pkgs.length-localPkgs.length : null,
        lock_sha256:sums.get(rel+"Cargo.lock")||null, config_sha256:sums.get(rel+".cargo/config.toml")||null,
        src_files:files, flags:issues};
      projects.push(rec);
      local.push(rec);
    }
    const flags = [...new Set(local.flatMap(r => r.flags))].sort();
    const queue = compile.has(id) ? "compile_only" : !local.length ? (trace?"trace_original":"trace_provenance") :
      flags.includes("adapter_review") ? "adapter_review" :
      flags.some(x=>["source_override","external_paths","lock_missing"].includes(x)) ? "dependencies" : "relocate";
    const line = doc.slice(0,b.index).split("\n").length;
    data.push({a_id:id,case_id:t.case_id,crate:t.crate,version:t.vulnerable_version,source_sha256:t.source_sha256,
      source_tree:dir+t.source_tree,source_archive:dir+t.source_archive,
      catalog_line:line,repository:repo,snapshot_batch:snapshot,family,track,queue,
      harness_projects:local.length,flags,reference_endpoint:endpoint,
      fixed_version:row["版本对"].endsWith("未记录")?null:endpoint,fix_commits:commits,
      reference_compile_rejection_confirmed:gate,api_contract_change:ev[api],historical_review:review,
      evidence_state:"historical_only",diagnostic_file:null,approved_oracle:null});
    history.push({a_id:id, catalog_line:line, historical_input_included:ev[packed],
      historical_harness_hint:trace,environment_text:row["环境与profile"],
      controls_text:row["重复与对照"],old_summary:row["旧臂结果"],reference_summary:row["新臂结果"]});
    if (!local.length) recovery.push({priority:compile.has(id)?4:ev[packed]?1:trace?2:3,
      a_id:id,case_id:t.case_id,crate:t.crate,version:t.vulnerable_version,track,
      snapshot_batch:snapshot,evidence_batch_hint:batch?"B"+batch:null,
      historical_input_included:packed,historical_harness_hint:trace,catalog_line:line});
  }
  for (const r of data) r.split_group=root(r.a_id);
  must(new Set(data.map(r=>r.case_id)).size===120 && projects.length===records.harness_projects &&
    recovery.map(r=>r.a_id).join()===records.missing_trigger_a_ids.join(), "coverage");
  recovery.sort((a,b)=>a.priority-b.priority || a.a_id.localeCompare(b.a_id));
  return {"cases.jsonl":jsonl(data),"projects.jsonl":jsonl(projects),"recovery.csv":csv(recovery),
    "history.jsonl":jsonl(history)};
}

const output=build(p=>readFileSync(resolve(here,"..",p),"utf8"));
const check=process.argv.includes("--check");
if (!check) mkdirSync(dir,{recursive:true});
for(const [name,text] of Object.entries(output)){
  const p=resolve(dir,name);
  if(check){
    if(readFileSync(p,"utf8")!==text) throw Error(name+" is stale");
  } else writeFileSync(p,text);
  console.log(name, text.trimEnd().split("\n").length);
}
