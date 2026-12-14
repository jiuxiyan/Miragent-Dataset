# Miragent Real-world Dataset 历史材料恢复报告

<callout emoji_id="bulb" background_color="light_green">
**恢复结论**：原始历史附件与保留文件已整理为19个独立ZIP分卷，重点完整Evaluator归档均已取回；材料恢复不等于Benchmark已经完全可复现。
</callout>

---
## 一、交付与恢复结论

按内容SHA-256去重后保留 **431份原件/原件容器**，合计7,652,534,186字节，外层19卷合计7,653,065,136字节；所有外层分卷均通过SHA-256与ZIP CRC校验。

- 修复输入：1卷，保留36个历史累计版本及此前input-v1原包。
- Evaluator证据：15卷，保留源码、诊断、回执、测试、参考补丁与评测端材料。
- 清单：1卷，包含父清单、append31子清单及历史不同版本。
- 检查点：2卷，保留WIP、checkpoint及其版本来源。

每卷均为可独立解压的ZIP，不需要拼接二进制分卷。先解压外层，按SOURCE-REGISTRY.json找到originals/批次/ART编号/原始文件名，再打开原历史归档。嵌套历史归档的内容、名称与结构不改写；本地留存文件的新运输容器另有来源标识。

材料恢复清单为Miragent-Recovery-Inventory.csv，含213,716行数据记录，保留用户要求的13个字段，另补充catalog_id、snapshot_batch、archive_batch、artifact_id及binding_method。记录行数包含不同历史版本、文件、来源别名和Case映射，**不是缺陷条数**。

每个分卷的完整Case列表在Miragent-Recovery-Volume-Coverage.csv，逐原件映射在Miragent-Recovery-Archive-Index.csv；无法绑定的文件保留为unbound，缺失项不填写伪造的文件大小或哈希。

---
## 二、搜索范围与来源

历史主文档 [Miragent Rust UB Dataset 构建](https://bytedance.larkoffice.com/docx/Sf9Gd3zKjoQCUnxLplWcBOyqnkb) 是主要附件登记入口，搜索普通链接及原始lark_block内的text_run链接，并逐项取得真实文件。

- 使用当前用户身份下载299份初始云端资源，并补取50份遗漏的真实云端附件；原始下载回执、文件名元数据与每个来源别名均保留。
- 检查当前会话output/miragent、batch-evidence、repair-input-staging、neutral-input-staging、runtime、harness、evidence、validation、preflight及已下载归档。采用有时限、深度上限及缓存目录剪枝的目录搜索，不能宣称扫描所有不可访问历史会话。
- 31个历史目标目录在有界搜索中未取得文件；B248本地留存 evidence 2,826文件、scripts 368文件及checkpoint Harness 491文件已封装。空目录不算恢复成功。
- 核对原A120清单、父126、append31、原始Case路径、旧附件回执及先前input-v1；按原始MRG-CRATES-* case_id关联，A-xxx仅为现有目录编号。
- 只读检查 [Miragent-Dataset](https://github.com/jiuxiyan/Miragent-Dataset) 历史，取回历史提交29406da7779541f92bfdc8934d233576951cdfbf中的evaluation/data/recovery.csv作为来源追踪记录，不把较新重构文件当原始实验产物。
- 检索涉及cumulative、repair-input、evaluator-complete、batch-evidence、runtime-evidence、candidate-manifest、append31、WIP、checkpoint与preflight；未重复执行Rust、Miri或修复流程。

---
## 三、原始材料覆盖

以选定120条A记录为分母，按已取得真实文件且可关联原始Case计数；同Case多版本只计一次。

<table header-row="true">
<tr><td align="center">材料</td><td align="center">Case数</td><td align="center">计数边界</td></tr>
<tr><td align="left">漏洞源码</td><td align="center">120</td><td align="left">此前input-v1原件；不是本次新写源码</td></tr>
<tr><td align="left">原始负例/触发入口源码</td><td align="center">113</td><td align="left">排除普通上游source/tests和legal-only测试</td></tr>
<tr><td align="left">对应Cargo工程</td><td align="center">101</td><td align="left">入口所在工程保留Cargo.toml；依赖完整性未重新运行验证</td></tr>
<tr><td align="left">含原始UB诊断的日志</td><td align="center">82</td><td align="left">已读日志内容并识别UB诊断；非完整实验矩阵/轮次覆盖</td></tr>
<tr><td align="left">原始运行日志</td><td align="center">93</td><td align="left">包括无扩展名processes日志；不把描述性manifest当日志</td></tr>
<tr><td align="left">自定义功能/合法/回归测试源码</td><td align="center">89</td><td align="left">已有文件，不等于隐藏语义测试或全测试通过</td></tr>
<tr><td align="left">参考补丁</td><td align="center">85</td><td align="left">保留patch/diff；不宣称全部为最终正确修复</td></tr>
<tr><td align="left">固定版本源码归档</td><td align="center">46</td><td align="left">版本名与原Case固定版本字段对应</td></tr>
<tr><td align="left">修复端源码文件</td><td align="center">35</td><td align="left">原目录识别的修复端源码</td></tr>
<tr><td align="left">修复端原始运行证据</td><td align="center">61</td><td align="left">包括编译门/失败记录，不等于Miri修复成功</td></tr>
<tr><td align="left">Cargo/配置/环境材料</td><td align="center">120</td><td align="left">包含源码自带配置；非完整原工具链可复现环境</td></tr>
</table>

相比此前input-v1的51条Harness覆盖，本次增加62条原始负例入口；其中50条新增Case保留对应Cargo工程，使对应Cargo工程覆盖达到101条。input-v1仍保持原版本的51/69口径，不静默重写该原包。

当前仅恢复并整理材料，A级120、B级16、C级21合计157的构建台账未变；not_run 17包含在C级21中，不能再加到总量。未新增候选或提升评级。

---
## 四、重点归档核对

优先核对累计包成员保留情况，并单独确认指定complete与manifest原件。

### 4.1 累计输入包

36个累计版本按每个Case成员的真实SHA-256比较，后续包未丢失前一版本的Case成员；所要求优先批次均保留。

<table header-row="true">
<tr><td align="center">批次</td><td align="center">Case数</td><td align="center">丢失前序成员数</td><td align="center">变化成员数</td></tr>
<tr><td align="center">B039</td><td align="center">27</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B043</td><td align="center">28</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B046</td><td align="center">29</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B049</td><td align="center">30</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B051</td><td align="center">31</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B053</td><td align="center">32</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B055</td><td align="center">33</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B059</td><td align="center">34</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B062</td><td align="center">35</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B066</td><td align="center">36</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B069</td><td align="center">37</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B072</td><td align="center">38</td><td align="center">0</td><td align="center">0</td></tr>
<tr><td align="center">B073</td><td align="center">39</td><td align="center">0</td><td align="center">0</td></tr>
</table>

B074包含40个Case，其中有未选定/未批准记录。其NOT-APPROVED-v2原包仅为历史证据保留，不能作为A120获准输入的新版本。

### 4.2 完整Evaluator与清单

<table header-row="true">
<tr><td align="center">原始文件</td><td align="center">原件编号</td><td align="center">交付分卷</td></tr>
<tr><td align="left">miragent-B097-heapless-evaluator-checkpoint-v1.zip</td><td align="center">ART-0074</td><td align="left">Miragent-Recovered-Checkpoints-part02.zip</td></tr>
<tr><td align="left">miragent-B096-circular-buffer-evaluator-complete-v1.zip</td><td align="center">ART-0073</td><td align="left">Miragent-Recovered-Evaluator-Evidence-part14.zip</td></tr>
<tr><td align="left">miragent-B097-heapless-evaluator-complete-v1.zip</td><td align="center">ART-0075</td><td align="left">Miragent-Recovered-Evaluator-Evidence-part14.zip</td></tr>
<tr><td align="left">miragent-B098-xmas-elf-evaluator-complete-v1.zip</td><td align="center">ART-0076</td><td align="left">Miragent-Recovered-Evaluator-Evidence-part14.zip</td></tr>
<tr><td align="left">candidate-manifest-B20261125-248-append31.jsonl</td><td align="center">ART-0357</td><td align="left">Miragent-Recovered-Manifests.zip</td></tr>
</table>

B096、B097、B098三个complete原包均已取得，B097 checkpoint与complete并存，没有覆盖旧版。B100 crossbeam-epoch等其他Evaluator归档也已收集，完整原件表列出所有版本。

父清单candidate-manifest-B20261116-172.jsonl为126条，SHA-256：3904f7a9c432a00ca504463e9d51a97bd00596e946a74ffdcbc19c057939b14f；父记录A89/B16/C21。append31子清单为31条A记录，SHA-256：473f3278fd746faa51cc9d8e8aeb04e11ad4f50915b923c6744b27e37fb18387。不同父清单中间版本保留为独立原件，不混为同一哈希。

miragent-evaluator-WIP-B20261006-061.zip、miragent-WIP-checkpoint-B20261006-065.zip及073-entry-v3等检查点版本已恢复。B060/B067/B068/B070/B071精确简写文件名不强行改名匹配；是否有对应内容按原件索引与原始来源读取，存在路径或脚本不能认定完整检查点ZIP已取得。

---
## 五、缺失与路径记录

缺失按材料分别统计，同一Case可同时缺少多项，不跨材料相加为Case总数。

### 5.1 负例入口及完整工程

仍未取得可确认原始负例入口的7条如下；总计19条未达到“入口+同工程Cargo.toml”口径，其中包含这7条，详见缺失表。

<table header-row="true">
<tr><td align="center">目录编号</td><td align="center">原始Case</td><td align="center">Crate</td></tr>
<tr><td align="center">A-002</td><td align="center">MRG-CRATES-ASCII-0001</td><td align="left">ascii</td></tr>
<tr><td align="center">A-004</td><td align="center">MRG-CRATES-BORROWCK-SACRIFICES-0001</td><td align="left">borrowck_sacrifices</td></tr>
<tr><td align="center">A-028</td><td align="center">MRG-CRATES-CAJA-0001</td><td align="left">caja</td></tr>
<tr><td align="center">A-039</td><td align="center">MRG-CRATES-JXLGRID-0001</td><td align="left">jxl-grid</td></tr>
<tr><td align="center">A-040</td><td align="center">MRG-CRATES-JXLGRID-0002</td><td align="left">jxl-grid</td></tr>
<tr><td align="center">A-041</td><td align="center">MRG-CRATES-JXLGRID-0003</td><td align="left">jxl-grid</td></tr>
<tr><td align="center">A-054</td><td align="center">MRG-CRATES-XXHASH-RUST-0001</td><td align="left">xxhash-rust</td></tr>
</table>

A-054 xxhash-rust的B092 complete包、合法对照工程及原始运行记录已恢复，但legal-full/legal-g0…legal-g4不等于原始负例入口，未计作负例恢复。

### 5.2 十一处重点目录

<table header-row="true">
<tr><td align="center">编号</td><td align="center">Crate</td><td align="center">负例入口</td><td align="center">原始运行日志</td><td align="center">UB诊断</td></tr>
<tr><td align="center">A-002</td><td align="left">ascii</td><td align="center">未取得负例</td><td align="center">未取得</td><td align="center">未识别</td></tr>
<tr><td align="center">A-004</td><td align="left">borrowck_sacrifices</td><td align="center">未取得负例</td><td align="center">未取得</td><td align="center">未识别</td></tr>
<tr><td align="center">A-023</td><td align="left">stackvector</td><td align="center">已恢复</td><td align="center">已恢复</td><td align="center">已识别</td></tr>
<tr><td align="center">A-032</td><td align="left">dahl-salso</td><td align="center">已恢复</td><td align="center">已恢复</td><td align="center">已识别</td></tr>
<tr><td align="center">A-040</td><td align="left">jxl-grid</td><td align="center">未取得负例</td><td align="center">未取得</td><td align="center">未识别</td></tr>
<tr><td align="center">A-041</td><td align="left">jxl-grid</td><td align="center">未取得负例</td><td align="center">未取得</td><td align="center">未识别</td></tr>
<tr><td align="center">A-048</td><td align="left">smallbitvec</td><td align="center">已恢复</td><td align="center">已恢复</td><td align="center">已识别</td></tr>
<tr><td align="center">A-054</td><td align="left">xxhash-rust</td><td align="center">未取得负例</td><td align="center">已恢复</td><td align="center">未识别</td></tr>
<tr><td align="center">A-069</td><td align="left">salsa</td><td align="center">已恢复</td><td align="center">已恢复</td><td align="center">已识别</td></tr>
<tr><td align="center">A-103</td><td align="left">ringbuf</td><td align="center">已恢复</td><td align="center">已恢复</td><td align="center">已识别</td></tr>
<tr><td align="center">A-104</td><td align="left">rkyv</td><td align="center">已恢复</td><td align="center">已恢复</td><td align="center">已识别</td></tr>
</table>

### 5.3 Miri与其他材料缺口

当前未取得/未能正向关联原始UB诊断的38条：

- A-002 / MRG-CRATES-ASCII-0001
- A-004 / MRG-CRATES-BORROWCK-SACRIFICES-0001
- A-006 / MRG-CRATES-CDR-0001
- A-008 / MRG-CRATES-COMPACTARENA-0001
- A-012 / MRG-CRATES-DIRECTRINGBUFFER-0001
- A-016 / MRG-CRATES-LZF-0001
- A-021 / MRG-CRATES-SAFETRANSMUTE-0001
- A-022 / MRG-CRATES-SIMDJSONDERIVE-0001
- A-028 / MRG-CRATES-CAJA-0001
- A-031 / MRG-CRATES-CRYPTOKI-0001
- A-033 / MRG-CRATES-FASTABLE-0001
- A-035 / MRG-CRATES-GRID-0001
- A-039 / MRG-CRATES-JXLGRID-0001
- A-040 / MRG-CRATES-JXLGRID-0002
- A-041 / MRG-CRATES-JXLGRID-0003
- A-043 / MRG-CRATES-MS3D-0001
- A-044 / MRG-CRATES-PARTIALSORT-0001
- A-045 / MRG-CRATES-RUSTDX-0001
- A-046 / MRG-CRATES-SIMPLESLAB-0001
- A-051 / MRG-CRATES-SURREALKV-0001
- A-052 / MRG-CRATES-TRANSPOSE-0001
- A-054 / MRG-CRATES-XXHASH-RUST-0001
- A-070 / MRG-CRATES-SELFCELL-0001
- A-071 / MRG-CRATES-SMALLBOX-0001
- A-075 / MRG-CRATES-CONQUERONCE-0001
- A-078 / MRG-CRATES-FUTURESUTIL-0001
- A-085 / MRG-CRATES-THREADLOCAL-0001
- A-097 / MRG-CRATES-HTTP-0001
- A-098 / MRG-CRATES-IMBLSIZEDCHUNKS-0001
- A-100 / MRG-CRATES-ONCECELL-0001
- A-102 / MRG-CRATES-QWUTILS-0001
- A-106 / MRG-CRATES-RTRB-0001
- A-108 / MRG-CRATES-SIZEDCHUNKS-0001
- A-109 / MRG-CRATES-SKIPLIST-0001
- A-110 / MRG-CRATES-STABLEVEC-0001
- A-111 / MRG-CRATES-STACKCOLLECTIONS-0001
- A-119 / MRG-CRATES-BYTEMUCK-0001
- A-120 / MRG-CRATES-EYRE-0001

这不代表这些Case历史实验未发生，也不代表不存在其他模型、轮次或编译门记录。报告不把compile rejection、panic、defined abort、leak-only或无诊断文件统称为运行时UB。功能测试、参考修复和修复端证据逐Case缺失记录位于Missing.csv及Inventory.csv。

25个补查历史TOS入口返回HTTP404，主要涉及B001、B034、B035及B086/B087等旧链接。失效入口清单保留原URL、名称及实际响应；404只证明本次入口无法取回，不能证明其他云盘副本永久丢失。

---
## 六、版本与校验

原件按SHA-256去重，所有来源别名与Case映射保留；同Case不同批次/环境/目录文件名保持隔离，禁止按Crate名去重。累计输入比较发现B008中bumpalo的input.json与trigger.rs发生2处字节变化，两个历史版本均保留；其余已比较前序成员保持相同。

历史SHA256SUMS按其自身目录先解析成员路径，再回退归档根目录。曾出现的148个表面差异由同名路径误匹配引起，正确解析后已比较子集未发现实际哈希不一致，original-checksum-mismatches.csv为0条。缓存/依赖/上游巨量文件未逐个重哈希，不能宣称历史全部内部成员均核验。

外层分卷另做全文件SHA-256、ZIP CRC及云端回下载字节/哈希核对，结果以Download-Manifest与上传校验回执为准。内层原归档未修改，内容索引跳过缓存和依赖树，但原包仍完整包含它们。

original_batch仅在原始实验路径能够精确关联时填写，无法确认写未记录；snapshot_batch与archive_batch分别独立列出。最后验证批次不从归档名或快照推断。recovered_path采用“外层分卷::原件成员::原内层成员”定位，不是只有不可下载的本地路径。

---
## 七、使用边界与恢复途径

<callout emoji_id="warning" background_color="light_red">
**隔离要求**：Evaluator、checkpoint和审计原件可能包含正确答案、补丁及测试预期，必须与repair-agent输入隔离；本次恢复集合不是无污染的agent-ready输入包。
</callout>

- 先按Case覆盖和缺失表选材料齐全记录，再单独安排后续可复现性验证；本次没有跑漏洞、功能测试或自动修复。
- 完整工程还需确认原Cargo.lock、Rust/Cargo/Miri版本、依赖缓存及profile组合，不能以Cargo.toml存在替代环境复现成功。
- 对7条负例入口、38条UB日志缺口，优先从原持有人机器、历史会话附件缓存、旧云盘持久化副本、备份及上游提交的已保存实验文件恢复，避免先补写新测试冒充原件。
- 可由旧TOS对象存储持有人检查25个失效对象的保留/迁移记录；当前仅能报告实际404，不承诺无权访问存储可恢复。
- 继续按原始case_id核对reference fix、api_contract_change、人工复核和test visibility原记录，缺项保持未记录。

后续实验可以另立版本，但不得覆盖本次真实原件、input-v1或将补做结果标成历史结果。

---
## 八、材料下载

所有19个分卷均已通过当前用户身份回下载校验，字节数与SHA-256与本地原件完全相同；可见性按当前用户云空间权限，不代表所有文档协作者自动有权限。

### 8.1 修复输入

<table header-row="true">
<tr><td align="center">分卷下载</td><td align="center">体积（MB）</td><td align="center">文件材料关联Case数</td></tr>
<tr><td align="left">[Miragent-Recovered-Repair-Inputs.zip](https://www.feishu.cn/file/TpKdblgakoEqvGx8CwkcUPlEnGh)</td><td align="center">95.76</td><td align="center">120</td></tr>
</table>

### 8.2 原始清单

<table header-row="true">
<tr><td align="center">分卷下载</td><td align="center">体积（MB）</td><td align="center">文件材料关联Case数</td></tr>
<tr><td align="left">[Miragent-Recovered-Manifests.zip](https://www.feishu.cn/file/J0xZbRi0To9lmtxllCgcGOHunWh)</td><td align="center">99.33</td><td align="center">0</td></tr>
</table>

### 8.3 检查点

<table header-row="true">
<tr><td align="center">分卷下载</td><td align="center">体积（MB）</td><td align="center">文件材料关联Case数</td></tr>
<tr><td align="left">[Miragent-Recovered-Checkpoints-part01.zip](https://www.feishu.cn/file/EEHrbu4zhoQOFlxmyAPcFi6Fnjh)</td><td align="center">175.89</td><td align="center">15</td></tr>
<tr><td align="left">[Miragent-Recovered-Checkpoints-part02.zip](https://www.feishu.cn/file/FE8XbWatLoYqquxd6uWcK4dtnid)</td><td align="center">557.11</td><td align="center">75</td></tr>
</table>

### 8.4 Evaluator证据

<table header-row="true">
<tr><td align="center">分卷下载</td><td align="center">体积（MB）</td><td align="center">文件材料关联Case数</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part01.zip](https://www.feishu.cn/file/WaaPbK1iao0PC8xQ5bTcRMtRnT4)</td><td align="center">536.55</td><td align="center">37</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part02.zip](https://www.feishu.cn/file/NiKpbICcloMmUPxmKy4cW9aLn2e)</td><td align="center">482.24</td><td align="center">51</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part03.zip](https://www.feishu.cn/file/XR3ebBsbMo7Qf5xaU1BcAIqunhc)</td><td align="center">437.52</td><td align="center">59</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part04.zip](https://www.feishu.cn/file/TGHFbYSh1oipphxCu26c0WQ0nDh)</td><td align="center">438.87</td><td align="center">59</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part05.zip](https://www.feishu.cn/file/GUslbmqgzosq3gxHuAHcpebOnUh)</td><td align="center">472.74</td><td align="center">67</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part06.zip](https://www.feishu.cn/file/XZ7Rbvip6o0dvhxachmclLtDnjb)</td><td align="center">493.96</td><td align="center">67</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part07.zip](https://www.feishu.cn/file/WDcFbt5gEosM5xxWw8IcPxHPnJ4)</td><td align="center">526.68</td><td align="center">67</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part08.zip](https://www.feishu.cn/file/MOdfbIJy9omLrcxWKRLcNv28nFj)</td><td align="center">559.68</td><td align="center">67</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part09.zip](https://www.feishu.cn/file/OGnqbxGvVogJ3JxECCKcI95TnTb)</td><td align="center">321.95</td><td align="center">68</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part10.zip](https://www.feishu.cn/file/JJF9b63Zuoy0zsx6PsNccVR6nxh)</td><td align="center">330.87</td><td align="center">69</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part11.zip](https://www.feishu.cn/file/O6gpbEmvTo92nPx0sRycv7LjnPe)</td><td align="center">377.08</td><td align="center">70</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part12.zip](https://www.feishu.cn/file/W8V8b9FhUoCL09xXg1zchV1XnKf)</td><td align="center">426.65</td><td align="center">72</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part13.zip](https://www.feishu.cn/file/E6qIbrELboM7SCxhzdzc50gNnDe)</td><td align="center">562.38</td><td align="center">78</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part14.zip](https://www.feishu.cn/file/OsYEbZMFHonil5xU5qvcRwudnnc)</td><td align="center">579.02</td><td align="center">10</td></tr>
<tr><td align="left">[Miragent-Recovered-Evaluator-Evidence-part15.zip](https://www.feishu.cn/file/Ok5jbeSLfo2M3rxKPUmcmIGEnNg)</td><td align="center">178.78</td><td align="center">55</td></tr>
</table>

Case数按实际文件成员的关联并集计数，不将manifest声明计作文件恢复；因此清单分卷文件材料Case数为0，但其metadata覆盖父89+子31全部A120。各卷Case有交叠，不能相加。每卷完整MRG与A编号列表均在Volume-Coverage.csv和Download-Manifest中。
