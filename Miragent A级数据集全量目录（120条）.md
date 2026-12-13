# Miragent A级数据集全量目录（120条）

**选定范围**：本篇完整收录已选120条A级记录；族内按crate排序，并提供批次序索引和字段缺失清单。原A级口径与原始回执保留，不新增实验或宣称科学冻结。

## 数据集下载与输入

见 Miragent-A120

包内按本篇A级编号组织：A\-001对应cases/A\-001，依次至A\-120；每个目录的task\.json保留case\_id、crate、漏洞版本和实际材料状态。

|输入材料|覆盖条数|说明|
|---|---|---|
|漏洞版源码归档与解压源码|120/120|精确版本下载，SHA\-256已核验|
|原始旧臂harness文件|51/120|从已有文件或已上传证据包恢复|
|原始触发程序未恢复|69/120|提供真实源码，不用新编PoC填补|

**使用边界**：这是120条记录的输入材料集合，不是已经验证可直接运行的120条repair任务。51条有原始harness文件，不代表51条开箱即用；原Cargo路径可能需重定位，私有插桩入口可能依赖原实验源码。此次未重新编译或运行Miri、repair。

### 包内文件与编号定位

- cases/A\-xxx/source：该条漏洞版的不可变\.crate归档和解压源码；不含修复版归档或参考补丁。

- cases/A\-xxx/harness\-original：已恢复的原始旧臂项目，仅存在于有harness文件的条目；保留原字节，没有假造缺失程序。

- cases/A\-xxx/task\.json与README\.md：逐条输入身份、源码校验值、harness状态与路径依赖说明。

- input\_manifest\.jsonl与index\.csv：120条输入索引；可通过A级编号或case\_id查找。

- missing\_trigger\_files\.csv：69条原始触发程序未恢复的清单；package\_coverage\.json记录本次实际覆盖。

- SHA256SUMS：逐成员校验；解压后可执行sha256sum \-c SHA256SUMS，此命令不会运行crate。

**历史字段与本次打包口径**：下文repair input是否已入包仍保留原清单的历史值。本次120条源码覆盖、51条harness恢复与历史26条“是”不是同一指标；不因本次上传而改写原人工复核状态或入包字段。

### 下载完整性

归档大小：27,062,417字节；已完成上传后重新下载，文件哈希与本地原包一致。

SHA\-256：83aa3c860dfb7a9364cf6927304e12ba869b677a187e98be45ae359bfca21bfb

### 原始触发程序未恢复清单

以下条目已经包含漏洞版源码，但没有恢复可绑定到该条旧实验的原始触发文件；具体case\_id与crate见包内missing\_trigger\_files\.csv。仅描述本次文件恢复情况，不否定其历史A级证据。

A\-002、A\-003、A\-004、A\-006、A\-009、A\-012、A\-014、A\-021、A\-023、A\-024、A\-025、A\-026、A\-027、A\-028、A\-029

A\-030、A\-031、A\-032、A\-035、A\-037、A\-039、A\-040、A\-041、A\-044、A\-045、A\-047、A\-048、A\-049、A\-053、A\-054

A\-055、A\-056、A\-058、A\-061、A\-063、A\-064、A\-069、A\-070、A\-071、A\-072、A\-075、A\-076、A\-077、A\-078、A\-079

A\-081、A\-082、A\-085、A\-087、A\-088、A\-089、A\-092、A\-095、A\-096、A\-097、A\-099、A\-100、A\-102、A\-103、A\-104

A\-106、A\-107、A\-108、A\-109、A\-110、A\-111、A\-112、A\-114、A\-119

---

## 阅读口径

本目录按case\_id保留独立缺陷记录，同一crate的多个case不合并；共112个crate，已记录108个不同仓库，另两条仓库字段未记录。A编号按本篇排序生成，不是原批次编号。

- 缺陷族是按根因整理的派生标签；同条包含多个表现时只放入一个主族，编译门不另算缺陷族。

- 29条具有已确认的原负例修复臂编译拒绝；统一写“修复臂不执行，属编译门”，合法控制单独阅读。

- 运行rc0、捕获panic后rc0、未捕获安全panic rc101、defined abort与leak\-only分别保留；编译阶段的cargo\-miri rc1不表示解释器执行过。

- 各记录保留原模型、flags和profile；Miri release不等于优化原生执行，多种子覆盖与同种子重复也不同。

- “修复版本字段”忠实取原fixed\_version；九条只有fixed\_validation\_version，版本对注明验证端点，不补写为首次修复发布。

- 缺失字段写“未记录”；布尔false写“否”，不是缺失。每条末尾列缺失项，附录按字段汇总；复合字段内的缺失子项不自动扩成整列缺失。

- 治理字段仅保留人工复核状态、api\_contract\_change与repair input是否已入包。deferred/pending保持原值；不设置轮次文档链接列。

- 本次只汇总既有选定快照，没有重新运行120个crate，也未提升B/C、变更A级准入或完成尚未进行的人工复核。

### 缺陷族分布

|缺陷族|条数|编号范围|
|---|---|---|
|初始化与值有效性|25|A\-001—A\-025|
|边界与整数溢出|29|A\-026—A\-054|
|生命周期与借用别名|18|A\-055—A\-072|
|并发与线程安全|15|A\-073—A\-087|
|析构与panic安全|26|A\-088—A\-113|
|分配器与内存布局|5|A\-114—A\-118|
|其他不变量与类型契约|2|A\-119—A\-120|

### 快照规模

|类别|规模|范围|
|---|---|---|
|A级|120|本篇全部收录|
|B级|16|本篇不收录|
|C级|21|本篇不收录，含not\_run 17|
|待处理 not\_run|17|属于C，不另加总|
|累计记录|157|父清单126 \+ 子append31|

---

## 初始化与值有效性

未初始化存储、非法枚举或填充字节暴露，以运行诊断与实际入口界定范围。

### A\-001 array\-queue

**身份**：MRG\-CRATES\-ARRAYQUEUE\-0001；crate：array\-queue；仓库：未记录

**版本对**：0\.3\.3 → 0\.4\.0；原修复版本字段：0\.4\.0

**来源线索**：advisory\_id=RUSTSEC\-2025\-0054；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0054.html)"\]

**修复定位**：原始修复来源：[来源](https://github.com/raviqqe/array-queue/commit/daed4ba10f6cacfdcbdcd4d44fa87da72b7237ad.patch)、[来源](https://github.com/raviqqe/array-queue/commit/728fe1bdffb04896d218e962d989a2ae6bf1ea92.patch)；包内补丁：\["cases/MRG\-CRATES\-ARRAYQUEUE\-0001/evidence/candidate\-fix\-1\.patch", "cases/MRG\-CRATES\-ARRAYQUEUE\-0001/evidence/candidate\-fix\-2\.patch"\]

**快照与分类**：B20260923\-017；初始化与值有效性

**缺陷摘要**：array\-queue 0\.3\.3构造ManuallyDrop后备存储时使用mem::uninitialized，直接触发非法值UB；Clone panic窗口仅静态分析。

**根因链与修复**：ArrayQueue::new将未初始化T置于ManuallyDrop后备数组，ManuallyDrop不免除值有效性要求，运行在构造处即UB。push\_front先旋转start再Clone的展开窗口仅静态支持，未单独运行到；0\.4\.0改为MaybeUninit，push\_front按值接收T，pop\_back仅清理已初始化槽。

**unsafe与源位置**：implementation\_locus=array\-queue 0\.3\.0\~0\.3\.3: src/array\_queue\.rs, function array\_queue::ArrayQueue::push\_front

**旧臂结果**：array\-queue 0\.3\.3的mem::uninitialized后备存储直接触发无效值UB，原始九次旧臂运行均UB，包含非panic比较项，不能写为正常对照。

**新臂结果**：array\-queue 0\.4\.0改用MaybeUninit并移除原Clone展开窗口，原始六次新臂Miri运行无UB。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：默认Stacked Borrows Miri，空MIRIFLAGS，用户/网络隔离离线锁定构建，依赖arrayvec 0\.4\.12、nodrop 0\.1\.14

**技术证据边界**：正式15次Miri：旧三bin各三次共九次构造UB，新两bin各三次共六次无UB；包含旧非panic比较项也UB。advisory的Clone展开窗口仅静态支持，Miri被更早构造UB阻断，不能宣称已动态复现该窗口。

**复现harness**：batch\-20261117\-175/runtime/panic\-front\-033/src/bin/panic\_on\_clone\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：repository、api\_contract\_change

### A\-002 ascii

**身份**：MRG\-CRATES\-ASCII\-0001；crate：ascii；仓库：[来源](https://github.com/tomprogrammer/rust-ascii)

**版本对**：0\.9\.2 → 0\.9\.3（修复验证端点，不推断首个修复发布）；原修复版本字段：未记录

**来源线索**：alias\_ids=\["RUSTSEC\-2023\-0015"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2023-0015.html)","[来源](https://github.com/tomprogrammer/rust-ascii/issues/64)"\]

**修复定位**：fix\_commit=8a6c7798c202766bd57d70fb8d12739dd68fb9dc

**快照与分类**：B20261016\-086；初始化与值有效性

**缺陷摘要**：安全可变宽字节转换可向AsciiChar枚举底层写入超过其有效范围的非法字节，读取该非法枚举值会触发明确未定义行为，上游修复移除了该非法可变宽转换逻辑

**根因链与修复**：安全可变宽字节转换为写入操作提供了超出枚举合法范围的写入通道→将字节180写入AsciiChar枚举的判别式存储位置→读取该枚举时触发无效值未定义行为；修复后直接移除非法的可变宽转换，仅保留合法共享视图与AsciiChar类型安全可变操作

**unsafe与源位置**：old\_diagnostic\_location=evaluator nicheprobe\.rs:14:24; triggered after safe mutable byte conversion；old\_diagnostic=Miri TB/SB: constructing invalid value at \.\<enum\-tag\>: encountered 0xb4, but expected a valid enum tag

**旧臂结果**：Miri Tree Borrows/Stacked Borrows检测到枚举标签位置构造无效值：遇到值0xb4，不符合合法枚举标签要求

**新臂结果**：触发E0277编译拒绝，并非运行时Miri通过；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：validation\_job\_counts=\{"compile\_boundary":9,"old\_ub\_miri":6,"semantic\_miri":12,"semantic\_native":6,"upstream\_native":3\}；seeds=\[1,2,3\]

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；profile=release；RUSTFLAGS=\-\-cap\-lints=warn；borrow\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：修复版本字段、复现harness、api\_contract\_change

### A\-003 ash

**身份**：MRG\-CRATES\-ASH\-0001；crate：ash；仓库：[来源](https://github.com/ash-rs/ash)

**版本对**：0\.33\.0\+1\.2\.186 → 0\.33\.1\+1\.2\.186；原修复版本字段：0\.33\.1\+1\.2\.186

**来源线索**：alias\_ids=\["RUSTSEC\-2021\-0090","CVE\-2021\-45688","GHSA\-64wv\-8vwp\-xgw2","GHSA\-qj69\-c89v\-jwq2"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2021-0090)","[来源](https://github.com/ash-rs/ash/issues/354)"\]；fix\_pr=[来源](https://github.com/ash-rs/ash/pull/470)

**修复定位**：fix\_commit=ea809ba4ae37c4b0de54158e05699f1907c9e83e；fix\_pr=[来源](https://github.com/ash-rs/ash/pull/470)

**快照与分类**：B20261108\-153；初始化与值有效性

**缺陷摘要**：ash的read\_spv函数预分配Vec\<u32\>容量后未初始化，直接将其后备内存作为\&mut \[u8\]传给安全用户提供的Read实现的read\_exact，导致未初始化字节暴露，修复前触发未初始化内存读取UB

**根因链与修复**：vulnerable版本中read\_spv仅分配Vec\<u32\>的容量未初始化，就把未初始化后备内存作为合法可变字节切片传给安全Read的read\_exact方法。错位在于将未初始化内存伪装为合法初始化切片交给安全代码访问。修复前安全读取器可检查该内存区域触发未初始化内存读取UB，修复时提前将所有u32字初始化为零并移除不当的set\_len调用。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/util\.rs","function":"read\_spv","lines":\[104,124\],"sink":"read\_exact\(slice::from\_raw\_parts\_mut\(result\.as\_mut\_ptr\(\) as *mut u8, words * 4\)\) before result\.set\_len\(words\)","version":"0\.33\.0\+1\.2\.186"\}\]

**旧臂结果**：在read\_spv函数中读取未初始化内存区域的1字节，触发未定义行为，Tree Borrows模式下退出码1

**新臂结果**：修复版本Tree Borrows模式下退出码0，4项语义控制用例每轮运行均退出码0，无违规

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：tree\_borrows\_vulnerable\_exit\_1\_fixed\_exit\_0\_repeated3; semantic\_4\_controls\_exit0\_3\_rounds\_each\_on\_both\_releases

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), Miri 0\.1\.0；miriflags=\-Zmiri\-tree\-borrows

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：batch\-20261108\-154/cases/MRG\-CRATES\-ASH\-0001/harness\-ash\-vulnerable\-0\.33\.0\+1\.2\.186/tests/regression\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-004 borrowck\_sacrifices

**身份**：MRG\-CRATES\-BORROWCK\-SACRIFICES\-0001；crate：borrowck\_sacrifices；仓库：[来源](https://github.com/alexpyattaev/borrowck_sacrifices)

**版本对**：0\.1\.0 → 0\.2\.0（修复验证端点，不推断首个修复发布）；原修复版本字段：未记录

**来源线索**：alias\_ids=\["RUSTSEC\-2025\-0107","GHSA\-xcpm\-76hf\-c9cc"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0107.html)","[来源](https://github.com/alexpyattaev/borrowck_sacrifices/issues/1)"\]

**修复定位**：fix\_commit=1bdaa14da68a6e8207f9e81359116f53139800f2

**快照与分类**：B20261017\-087；初始化与值有效性

**缺陷摘要**：安全无约束的any\_as\_u8\_slice函数可将任意类型转换为字节切片访问到结构体未初始化填充区域，读取该区域触发未初始化内存读未定义行为，上游修复将该函数标记为unsafe

**根因链与修复**：安全无约束的泛型转字节切片API未限制访问范围，覆盖结构体未初始化填充内存→后续读取字节切片中对应填充区域的字节→触发Miri捕获的未初始化内存读取未定义行为；修复后将该函数标记为unsafe，无unsafe块的负例程序直接被编译拒绝

**unsafe与源位置**：old\_diagnostic\_location=evaluator src/padprobe\.rs:15:19 reads bytes\[1\] from repr\(C\) Padded object；old\_diagnostic=Miri TB/SB: reading memory that is uninitialized at \[0x1\.\.0x2\]

**旧臂结果**：Miri Tree Borrows/Stacked Borrows检测到读取未初始化内存：地址区间0x1\.\.0x2对应内存未初始化

**新臂结果**：触发E0133编译拒绝，并非运行时Miri通过；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：validation\_job\_counts=\{"compile\_boundary":3,"old\_ub\_miri":6,"semantic\_miri":6,"semantic\_native":3,"upstream\_doc":3,"upstream\_lib":3\}；seeds=\[1,2,3\]

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；profile=release；RUSTFLAGS=\-\-cap\-lints=warn；borrow\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：修复版本字段、复现harness、api\_contract\_change

### A\-005 bra

**身份**：MRG\-CRATES\-BRA\-0001；crate：bra；仓库：[来源](https://github.com/Enet4/bra-rs)

**版本对**：0\.1\.0 → 0\.1\.1；原修复版本字段：0\.1\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2021\-0008","CVE\-2021\-25905","GHSA\-j8qq\-58cr\-8cc7"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2021-0008)","[来源](https://github.com/Enet4/bra-rs/issues/1)"\]

**修复定位**：fix\_commit=4d273d2da31035c215f8bb1da311510df9e51513

**快照与分类**：B20261125\-248；初始化与值有效性

**缺陷摘要**：bra 0\.1\.0的GreedyBufReader BufRead实现因set\_len扩展缓冲区后在Read返回Err时未截断，让安全代码可读取未初始化堆字节触发UB，0\.1\.1改用resize零填充修复后程序运行干净

**根因链与修复**：bra 0\.1\.0的fill\_buf调用unsafe set\_len将缓冲区长度扩展至满容量，传入用户提供的Read读取。当Read返回Err时，实现未将缓冲区截断回原有合法长度，导致长度覆盖从未被写入的未初始化字节。后续安全的get方法读取该未初始化字节，触发未定义行为，修复方案改用resize零填充保证所有暴露字节已初始化

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"BufRead::fill\_buf for GreedyBufReader \(0\.1\.0; 0\.1\.1 greedy\.rs\)","sink":"self\.buf\.set\_len\(self\.buf\.capacity\(\)\) grows the Vec to full capacity and hands the unwritten tail to the caller's Read; on Err the arm returns without truncating \(line 245\), leaving len == capacity so a later safe get reads uninitialized bytes at line 104","vulnerable\_line":236\}\]

**旧臂结果**：vulnerable版本0\.1\.0在debug与release双profile下运行安全get操作时触发未初始化堆字节的未定义行为，返回rc1

**新臂结果**：fixed版本0\.1\.1在相同配置下零填充缓冲区，相同程序无未定义行为正常运行，返回rc0，可正确读取到0值

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\_1\_0\_error\_then\_read\_rc1\_debug\_and\_release\_interpreter\_uninitialized\_heap\_byte\_UB\_fixed\_0\_1\_1\_identical\_program\_rc0\_debug\_and\_release\_second\_get\_ok\_0\_legal\_control\_get\_slice\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=bra declares no \[features\] on either version; the four harness packages differ only in the bra path dependency version \(0\.1\.0 vs 0\.1\.1\), the one\-line type\-alias lib shim, and the bin \(legal\_control vs error\_then\_read\), with old/new bin sources byte\-identical；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-trait\-reachable uninitialized\-memory exposure on pinned x86\_64 default Stacked Borrows across debug and release, plus a sound get/slice legal control on both versions; the fixed release zero\-initialises the same buffer path so the identical safe program is clean under the same settings; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-bra\-ub\-old/src/bin/error\_then\_read\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-006 cdr

**身份**：MRG\-CRATES\-CDR\-0001；crate：cdr；仓库：[来源](https://github.com/hrektts/cdr-rs)

**版本对**：0\.2\.3 → 0\.2\.4；原修复版本字段：0\.2\.4

**来源线索**：来源=\["[来源](https://github.com/hrektts/cdr-rs/issues/10)","[来源](https://patch-diff.githubusercontent.com/raw/hrektts/cdr-rs/pull/11.patch)"\]

**修复定位**：fix\_commit=0e6006de464caa331643f86cd2d9ba3b32b09833；fix\_commits=\["0e6006de464caa331643f86cd2d9ba3b32b09833"\]

**快照与分类**：B20260923\-021；初始化与值有效性

**缺陷摘要**：cdr 0\.2\.3反序列化vec时提前设置Vec长度，将未初始化缓冲区暴露给安全read\_exact，升级到0\.2\.4后修复该未初始化内存暴露缺陷

**根因链与修复**：触发：调用cdr反序列化的read\_vec接口时，未初始化的Vec被提前设置长度形成可观测切片。错位：将该含未初始化字节的切片传给用户提供的安全Read实现。后果：违反安全Read只能接收初始化字节的不变量。修复：采用上游resize\-to\-zero方案避免未初始化元素被提前暴露

**unsafe与源位置**：implementation\_locus=cdr 0\.2\.3 src/de\.rs Deserializer::read\_vec

**旧臂结果**：0\.2\.3的Deserializer::read\_vec提前set\_len，暴露未初始化缓冲区给safe Read，检出目标UB；全矩阵132次中16目标UB、116通过是多端点合计。

**新臂结果**：最小resize\-to\-zero修复及发布0\.2\.4的对应见证与七种语义控制通过；发布新原生dev/release套件通过。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；计数回执：\{"logical\_executions\_with\_complete\_receipts":132,"strict\_leak\_checks":true,"exploratory\_smoke\_runs\_excluded":13,"non\_matrix\_completed\_outputs\_without\_exit\_codes":2\}；repetitions\_scope=String route old/rootfix/new x TB/SB x dev/release x3 same\-default\-seed; explicit byte\-buffer route once per endpoint/model/profile; seven controls once\. Separate delivered\-byte trigger validation adds 3 TB release runs and is not counted in 132\.

**环境与profile**：models=\["tree\-borrows","stacked\-borrows"\]；profiles=\["dev","release"\]；strict\_leak\_checks=是

**技术证据边界**：Technical A for one concrete Deserializer::read\_vec uninitialized\-slice exposure in cdr 0\.2\.3 \-\> 0\.2\.4\. Pristine old makes a Vec live with set\_len before a user\-supplied safe Read::read\_exact; exact upstream resize\-to\-zero repair and pristine new avoid UB under identical safe clients\. Pinned nightly\-2026\-01\-15 Linux x86\_64, TB/SB, dev/release, strict leak checks; String route repeated three times and explicit byte\-buffer route run once\. Seven normal/empty/bounded/error semantic controls pass on rootfix/new\. Published new unchanged native dev/release suites pass\. String and byte\-buffer are API routes for one root, not two defects\.

**复现harness**：batch\-evidence/B20260925\-030/isolated/harnesses/cdr\-old/src/bin/uninit\_string\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-007 claxon

**身份**：MRG\-CRATES\-CLAXON\-0001；crate：claxon；仓库：[来源](https://github.com/ruuda/claxon)

**版本对**：0\.3\.1 → 0\.3\.2；原修复版本字段：0\.3\.2

**来源线索**：alias\_ids=\["RUSTSEC\-2018\-0004","CVE\-2018\-20992","GHSA\-8c6g\-4xc5\-w96c"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2018-0004)"\]；fix\_pr=[来源](https://github.com/ruuda/claxon/commit/8f28ec275e412dd3af4f3cda460605512faf332c)

**修复定位**：fix\_commit=8f28ec275e412dd3af4f3cda460605512faf332c；fix\_pr=[来源](https://github.com/ruuda/claxon/commit/8f28ec275e412dd3af4f3cda460605512faf332c)

**快照与分类**：B20261125\-248；初始化与值有效性

**缺陷摘要**：claxon 0\.3\.1解码FLAC帧时分区样本数用地板除法计算，块大小无法被分区数整除时尾部样本未写入，predict\_fixed读取未初始化内存触发UB，0\.3\.2新增前置校验拦截非法参数

**根因链与修复**：claxon 0\.3\.1的ensure\_buffer\_len通过with\_capacity和unsafe set\_len创建元素全未初始化的Vec，decode\_residual中用块大小右移做地板除法得到分区样本数，无法整除时尾部槽未被写入。后续predict\_fixed直接读取该未初始化槽触发未初始化内存读取的UB，修复后新增整除校验直接拦截非法分区顺序。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/frame\.rs","function":"ensure\_buffer\_len","sink":"Vec::with\_capacity\(new\_len\) then unsafe set\_len\(new\_len\) exposes uninitialized Vec\<i32\>","vulnerable\_line":614\},\{"file":"src/subframe\.rs","function":"predict\_fixed","sink":"reads the unwritten tail residual slot window\[coefficients\.len\(\)\] after floor\-divided decode\_residual","vulnerable\_line":456\}\]

**旧臂结果**：v0\.3\.1处理CRC合法的畸形FLAC流时，通过公共安全API触发未初始化尾部i32读取UB，Miri返回rc1，合法控制用例返回rc0

**新臂结果**：v0\.3\.2相同输入下不再触发UB，返回合法的无效分区顺序格式错误，Miri返回rc0，合法控制用例返回rc0，跨debug/release双profile均一致

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\.3\.1\_uninit\_partition\_rc1\_debug\_and\_release\_fixed\_0\.3\.2\_uninit\_partition\_rc0\_debug\_and\_release\_via\_clean\_invalid\_partition\_order\_error\_legal\_control\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=claxon exposes no cargo features; four harness packages differ only in the claxon path dependency version \(0\.3\.1 vs 0\.3\.2\) and the bin \(legal\_control vs uninit\_partition\)；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API reachable uninitialized\-memory read trigger plus a sound legal control on pinned x86\_64 default Stacked Borrows across debug and release; formal memory\-corruption advisory \(not informational\); not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-clx\-ub\-old/src/bin/uninit\_partition\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-008 compact\_arena

**身份**：MRG\-CRATES\-COMPACTARENA\-0001；crate：compact\_arena；仓库：[来源](https://github.com/llogiq/compact_arena)

**版本对**：0\.3\.2 → 0\.4\.0；原修复版本字段：0\.4\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2019\-0015","CVE\-2019\-16139","GHSA\-7j36\-gc4r\-9x3r"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2019-0015)"\]；fix\_pr=[来源](https://github.com/llogiq/compact_arena/issues/22)

**修复定位**：fix\_pr=[来源](https://github.com/llogiq/compact_arena/issues/22)

**快照与分类**：B20261125\-248；初始化与值有效性

**缺陷摘要**：compact\_arena 0\.3\.2启用uninit特性时，通过mem::uninitialized构建带有效性约束的数组生成未初始化非法值，safe宏可触发UB，0\.4\.0改用MaybeUninit修复该问题

**根因链与修复**：启用uninit特性的0\.3\.2版本调用mem::uninitialized\(\)构造\[ManuallyDrop\<T\>; N\]，生成保留T有效性约束的未初始化非法值。safe mk\_nano\_arena宏可直接访问该非法值触发未定义行为。0\.4\.0改用MaybeUninit系列API仅初始化有效槽位修复问题。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"NanoArena::new","sink":"mem::uninitialized\(\) over \[ManuallyDrop\<T\>; 256\] under cfg\(feature = \\"uninit\\"\)","vulnerable\_line":613\},\{"file":"src/lib\.rs","function":"TinyArena::new","sink":"mem::uninitialized\(\) over \[ManuallyDrop\<T\>; 65536\] under cfg\(feature = \\"uninit\\"\)","vulnerable\_line":555\}\]

**旧臂结果**：v0\.3\.2启用uninit特性时触发未初始化内存构造非法整数值UB，Miri返回rc1，默认特性下合法控制执行返回rc0

**新臂结果**：v0\.4\.0启用uninit特性时该路径变为空操作无UB，Miri返回rc0，默认特性下合法控制执行返回rc0，跨debug/release双profile均一致

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\.3\.2\_uninit\_feature\_uninit\_construction\_rc1\_debug\_and\_release\_fixed\_0\.4\.0\_uninit\_feature\_noop\_rc0\_debug\_and\_release\_default\_feature\_legal\_control\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=\-\-cap\-lints warn；features=two harness packages because Cargo unifies features per package: legal\_control uses crate default features; uninit\_construction enables features=\["uninit"\] \(unsound module on 0\.3\.2, no\-op on 0\.4\.0\)；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-macro reachable uninitialized\-memory invalid\-integer trigger plus a default\-feature sound legal control on pinned x86\_64 default Stacked Borrows across debug and release; formal memory\-corruption advisory \(not informational\); not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-ca\-uninit\-old/src/bin/uninit\_construction\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-009 compact\_str

**身份**：MRG\-CRATES\-COMPACTSTR\-0002；crate：compact\_str；仓库：[来源](https://github.com/ParkMyCar/compact_str)

**版本对**：0\.9\.0 → 0\.10\.0；原修复版本字段：0\.10\.0

**来源线索**：advisory\_urls=\["[来源](https://github.com/ParkMyCar/compact_str/pull/468)"\]；issue\_urls=\["[来源](https://github.com/ParkMyCar/compact_str/issues/326)","[来源](https://github.com/ParkMyCar/compact_str/issues/453)"\]；fix\_pr=[来源](https://github.com/ParkMyCar/compact_str/pull/468)；source\_prs=\["[来源](https://github.com/ParkMyCar/compact_str/pull/468)"\]

**修复定位**：fix\_commit=c02473a72a7758b735feda17d5a5781c994971ef；fix\_commits=\["c02473a72a7758b735feda17d5a5781c994971ef","1f9da70c37aa75ab35ae4f20f862670dc0fb0554"\]；fix\_pr=[来源](https://github.com/ParkMyCar/compact_str/pull/468)；source\_prs=\["[来源](https://github.com/ParkMyCar/compact_str/pull/468)"\]

**快照与分类**：B20260921\-003；初始化与值有效性

**缺陷摘要**：compact\_str 0\.9\.0的as\_mut\_buf/as\_mut\_bytes路径将堆备用的未初始化字节对外通过可变切片暴露，读取触发未初始化内存UB，0\.10\.0版本修复该缺陷仅暴露已初始化长度范围的字节

**根因链与修复**：触发：对堆分配的CompactString调用reserve扩展备用容量后，as\_mut\_bytes将完整堆容量作为初始化可变切片返回。错位：读取该切片时越过已初始化长度边界访问到未初始化的备用堆字节。后果：触发Miri检测到的未初始化内存未定义行为。修复：0\.10\.0让as\_mut\_bytes仅返回已初始化长度的切片，备用容量单独通过MaybeUninit接口暴露。

**unsafe与源位置**：unsafe\_locations=\["cases/extract\-0\.9\.0/compact\_str\-0\.9\.0/src/lib\.rs CompactString::as\_mut\_bytes forwards to self\.0\.as\_mut\_buf\(\)","cases/extract\-0\.9\.0/compact\_str\-0\.9\.0/src/repr/mod\.rs Repr::as\_mut\_buf returns a \&mut \[u8\] over the entirely underlying buffer including uninitialized heap spare","cases/extract\-0\.10\.0/compact\_str\-0\.10\.0/src/lib\.rs as\_mut\_bytes narrowed to slice::from\_raw\_parts\_mut\(ptr, len\) over initialized bytes","cases/extract\-0\.10\.0/compact\_str\-0\.10\.0/src/lib\.rs spare\_capacity\_mut exposes cap \- len slots as \&mut \[MaybeUninit\<u8\>\]"\]；source\_locator\_hints=\[\{"file":"compact\_str/src/lib\.rs"\},\{"file":"compact\_str/src/repr/mod\.rs"\}\]

**旧臂结果**：0\.9\.0全容量只读见证三次rc1，读取len=30后的首个未初始化备用字节触发UB；安全API与遵约unsafe调用控制通过。

**新臂结果**：0\.10\.0相同见证三次rc0，输出iterated 30 bytes \(len=30, cap=46\)，无UB或泄漏。两端点编译18次与语义控制12次均为合计，不是每臂各18/12次。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds x 6 harness projects \(18 Miri invocations, empty MIRIFLAGS default Stacked Borrows\)\. Vulnerable 0\.9\.0 read\-only full\-slice harness 3/3 rc1 with Undefined Behavior: reading uninitialized heap spare byte at alloc1317\[0x1e\.\.0x1f\] \(offset == len 30, heap size 46\)\. Fixed 0\.10\.0 identical caller 3/3 rc0 \('iterated 30 bytes \(len=30, cap=46\)'\), no UB and no leak\. Safe CompactString API semantic controls 6/6 rc0 across both releases\. Contract\-respecting unsafe as\_mut\_bytes callers \(only the initialized \.\.len prefix touched, ASCII\-to\-ASCII UTF\-8\-preserving writes\) 6/6 rc0 on both releases, proving a caller honoring the documented Safety contract is clean even on 0\.9\.0 and pinning the differential to spare\-capacity exposure rather than the unsafe API itself\. Compile\-only cargo build: 18/18 invocations rc0, warnings only, zero hard errors, no native Running line\.

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=empty MIRIFLAGS = toolchain default Stacked Borrows; no tree\-borrows/disable\-stacked\-borrows/recursive\-validation/permissive\-provenance/ignore\-leaks/seed/preemption flag in formal runs；rustflags=未记录

**技术证据边界**：仅覆盖compact\_str 0\.9\.0与0\.10\.0版本的as\_mut\_bytes备用容量暴露soundness差分，不涉及其他crate、非默认Miri模型及原生执行场景，为本地隔离证据未进入全局审核集

**复现harness**：batch\-20261112\-167/runtime/real\-miri\-0\.9\.0/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=否

**本条缺失项**：无

### A\-010 crossbeam\-queue

**身份**：MRG\-CRATES\-CROSSBEAMQUEUE\-0001；crate：crossbeam\-queue；仓库：[来源](https://github.com/crossbeam-rs/crossbeam)

**版本对**：0\.2\.1 → 0\.2\.3；原修复版本字段：0\.2\.3

**来源线索**：alias\_ids=\["RUSTSEC\-2022\-0021","GHSA\-6888\-wf7j\-34jq"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2022-0021)","[来源](https://github.com/crossbeam-rs/crossbeam/pull/458)"\]；fix\_pr=[来源](https://github.com/crossbeam-rs/crossbeam/pull/458)

**修复定位**：fix\_pr=[来源](https://github.com/crossbeam-rs/crossbeam/pull/458)

**快照与分类**：B20261125\-248；初始化与值有效性

**缺陷摘要**：crossbeam\-queue 0\.2\.1使用unsafe mem::zeroed\(\)初始化SegQueue块时直接生成非法全零T值，对引用、Box等非零化类型触发UB，0\.2\.3改用MaybeUninit合法初始化完成修复

**根因链与修复**：触发：crossbeam\-queue 0\.2\.1的Block::\<T\>::new使用unsafe mem::zeroed\(\)整块初始化包含UnsafeCell\<ManuallyDrop\<T\>\>的槽位结构。错位：ManuallyDrop\<T\>并未豁免T本身的合法性不变量，非零布局类型的全零模式为非法值。后果：safe代码首次push即可直接触发生成空引用或空Box的未定义行为。修复：0\.2\.3将槽位载荷替换为UnsafeCell\<MaybeUninit\<T\>\>，通过MaybeUninit::zeroed\(\)\.assume\_init\(\)合法完成初始化

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/seg\_queue\.rs","function":"Block::\<T\>::new","sink":"unsafe \{ mem::zeroed\(\) \} \(:62\-63\) zero\-initialises the entire Block including every Slot\<T\>, while the slot payload is UnsafeCell\<ManuallyDrop\<T\>\> \(:33\); a zeroed T is an invalid value for any non\-zeroable T, and this runs on the first Block allocation triggered by any push\. 0\.2\.3 replaces it with unsafe \{ MaybeUninit::zeroed\(\)\.assume\_init\(\) \} \(:64\-70\) over UnsafeCell\<MaybeUninit\<T\>\> \(:34\)"\},\{"file":"src/lib\.rs","function":"extern crate maybe\_uninit","sink":"0\.2\.3 adds the maybe\-uninit 2 dependency so the payload can be a MaybeUninit on all supported toolchains; 0\.2\.1 has no such dependency and relies on ManuallyDrop plus raw zeroing"\}\]

**旧臂结果**：crossbeam\-queue 0\.2\.1存在UB，四枚测试单元均以rc1退出：构造零化引用时遇到空引用，构造零化Box时遇到空Box，两个运行剖面的观测结果完全一致无剖面分裂

**新臂结果**：crossbeam\-queue 0\.2\.3所有对应测试单元均以rc0干净运行，无未定义行为，SegQueue\<u32\>零化路径合法可执行，测试输出正常打印

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=12（保持原口径，非统一每臂重复次数）；原回执：12\_cell\_matrix\_reproduced\_in\_a\_second\_log\_directory\_with\_per\_cell\_rc\_equality\_and\_per\_cell\_signature\_equality\_ctrl\_rc0\_all\_four\_both\_arms\_both\_profiles\_ub\_old\_zeroed\_ref\_rc1\_null\_reference\_both\_profiles\_ub\_old\_zeroed\_box\_rc1\_null\_box\_both\_profiles\_ub\_new\_all\_four\_rc0\_clean\_derived\_cells\_zero

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default\-features = false plus features = \["std"\] on the crate dependency in all four probe packages; neither release enables anything else, and cfg\-if / crossbeam\-utils defaults are untouched；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API\-reachable invalid\-value UB on pinned x86\_64 default Stacked Borrows through two independent manifestations of the blanket mem::zeroed\(\) in crossbeam\-queue 0\.2\.1 Block::\<T\>::new, realized on the vulnerable arm in both profiles and both bins and absent on the fixed arm in both profiles and both bins, plus an in\-family control: SegQueue\<u32\>, a zeroable T, must stay clean on both arms on both profiles so the differential is the payload validity requirement and not a broken harness\. The record does NOT claim whole\-crate UB absence, does NOT claim the fix adds any validation \(0\.2\.3 removes the invalid intermediate value by storing MaybeUninit instead of validating T\), and does NOT claim first\-fixed\-release status for 0\.2\.3 specifically, since yanked 0\.2\.2 already carried the same fix\.

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-cq\-ub\-old/src/bin/zeroed\_ref\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-011 csv\-sniffer

**身份**：MRG\-CRATES\-CSVSNIFFER\-0001；crate：csv\-sniffer；仓库：[来源](https://github.com/jblondin/csv-sniffer)

**版本对**：0\.1\.1 → 0\.2\.0；原修复版本字段：0\.2\.0

**来源线索**：来源=\["[来源](https://github.com/jblondin/csv-sniffer/issues/1)","[来源](https://github.com/jblondin/csv-sniffer/pull/2)","[来源](https://rustsec.org/advisories/RUSTSEC-2021-0088.html)","[来源](https://github.com/jblondin/csv-sniffer/pull/2.patch)"\]

**修复定位**：fix\_commit=a6d7cdd2221ae5087fa354a100733b2cc4fd0082；fix\_commits=\["a6d7cdd2221ae5087fa354a100733b2cc4fd0082"\]

**快照与分类**：B20260926\-031；初始化与值有效性

**缺陷摘要**：csv\-sniffer 0\.1\.1的snip\_preamble通过with\_capacity分配4096字节后调用unsafe set\_len，直接对未初始化内存进行读取，触发未初始化内存UB，0\.2\.0改用vec\!零初始化缓冲区修复该问题

**根因链与修复**：snip\_preamble使用Vec::with\_capacity分配4096字节后直接调用unsafe set\_len将长度设为4096，得到全量未初始化的字节切片。该切片被直接传入safe Read和memchr，导致memchr读取Read从未写入的未初始化字节。修复时将缓冲区改用vec\!\[0; cap\]初始化，所有字节均为合法初始化值，不再出现未初始化内存访问

**unsafe与源位置**：implementation\_locus=\["snip\_preamble","preamble\_skipcount","Dialect::open\_reader"\]；target\_files=\["src/snip\.rs"\]

**旧臂结果**：使用Vec::with\_capacity配合unsafe set\_len创建未初始化缓冲区，经Read操作后调用memchr扫描包含未初始化字节的完整切片，触发默认Stacked Borrows Miri报告未初始化内存未定义行为，3次运行均命中异常

**新臂结果**：通过vec\!\[0; cap\]零初始化缓冲区，同一路径仅正常传播IO错误，rc0执行无未定义行为，3次运行结果全部正常

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：使用默认Stacked Borrows Miri，MIRIFLAGS为空，执行于非共享用户/网络隔离环境，离线锁定构建，校验和验证已发布归档，使用对应版本匹配的Cargo\.lock，分两个独立二进制工具集覆盖双端点

**技术证据边界**：12 default Stacked Borrows Miri runs with empty MIRIFLAGS \(two harness binaries x two endpoints x three repetitions\) under unshare user/net isolation and offline locked builds with checksum\-verified published archives and per\-endpoint vendored closures \(19 crates for 0\.1\.1 csv 1\.0\.0\-beta\.5 / regex 0\.2 line; 17 crates for 0\.2\.0 csv 1\.x / regex 1\.5 line\), each verified aligned to its Cargo\.lock and acquired through checksum\-gated crates\.io downloads in a separate non\-execution phase\. Runtime differential: 0\.1\.1 snip\_preamble builds its 4096\-byte buffer with Vec::with\_capacity followed by unsafe set\_len, then memchr scans the full slice including bytes never written by Read; default Stacked Borrows Miri reports uninitialized\-memory Undefined Behavior in 3/3 safe public\-API negative runs reached through Dialect::open\_reader\. 0\.2\.0 zero\-initializes with vec\!\[0; cap\], so the same witness yields a normal propagated IO error with rc0 and no UB in 3/3 runs\. A fully initialized legal control is clean rc0 on both versions in 6/6 runs\. Per\-cell logs are byte\-identical after stripping the variable cargo elapsed\-time token\. Receipts: b208\-preparation\.json, b208\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B208\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261119\-208/runtime/harness\-0\.1\.1/src/bin/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-012 direct\_ring\_buffer

**身份**：MRG\-CRATES\-DIRECTRINGBUFFER\-0001；crate：direct\_ring\_buffer；仓库：[来源](https://github.com/ain1084/direct_ring_buffer)

**版本对**：0\.2\.1 → 0\.2\.2；原修复版本字段：0\.2\.2

**来源线索**：来源=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0105.html)","[来源](https://github.com/ain1084/direct_ring_buffer/pull/2)","[来源](https://github.com/ain1084/direct_ring_buffer/issues/1)"\]

**修复定位**：fix\_commits=\["fe326527bb77359ccb1e816ef7397ec09547ed83"\]

**快照与分类**：B20261006\-059；初始化与值有效性

**缺陷摘要**：direct\-ringbuffer 0\.2\.1版本通过安全bool回调在初始化前暴露了类型化环形存储，修复新增Default约束并用resize\_with确保元素初始化，该问题已在0\.2\.2版本修正

**根因链与修复**：调用Vec::with\_capacity配合set\_len，创建出底层字节从未初始化的类型化元素。安全回调接收到该未初始化的bool值，直接产生UB。修复添加Default约束，改用resize\_with生成合法初值，保留原有src/lib\.rs之外的实现逻辑

**unsafe与源位置**：target\_files=\["src/lib\.rs"\]

**旧臂结果**：旧版本存在3个明确未定义行为观测

**新臂结果**：修复版本触发路径测试4次全部通过，语义验证4次全部通过

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：计数回执：\{"B056\_target\_runtimes":29,"B056\_Miri\_runtimes":23,"B056\_native\_legal\_runtimes":6,"B056\_old\_UB\_checks":3,"B056\_runtime\_passes":26,"B056\_fixed\_trigger\_passes":4,"B056\_legal\_control\_passes":18,"B056\_fixed\_semantic\_passes":4,"B058\_canonical\_fresh\_Miri\_runtimes":1,"B058\_canonical\_old\_TB\_UB\_checks":1,"B058\_native\_target\_runtimes":0,"native\_negative\_runs":0,"Miri\_checks\_disabled":false,"historical\_target\_runtimes\_total":30,"historical\_Miri\_runtimes\_total":24,"historical\_native\_legal\_runtimes\_total":6\}

**环境与profile**：rustflags=未记录；Miri\_checks\_disabled=否

**技术证据边界**：Capacity\-one initialization root only; does not repair or claim general alias, provenance or Send correctness

**复现harness**：batch\-evidence/B20261005\-056/neutral\-input\-staging\-v1/MRG\-CRATES\-DIRECTRINGBUFFER\-0001/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-013 flatbuffers

**身份**：MRG\-CRATES\-FLATBUFFERS\-0001；crate：flatbuffers；仓库：[来源](https://github.com/google/flatbuffers)

**版本对**：0\.8\.4 → 2\.0\.0；原修复版本字段：2\.0\.0

**来源线索**：source\_prs=\["[来源](https://github.com/google/flatbuffers/pull/6588)"\]

**修复定位**：fix\_commits=\["7829fe179452ca778812d2338e838f2f9ae133f9","77991e92337bb7474c439e1f579648e4e42cb595","afc246473078b19df7f3d4068db76618f83f47b9","55d2692eae1295e78e3fc2f7f52c9711dff637af"\]；source\_prs=\["[来源](https://github.com/google/flatbuffers/pull/6588)"\]

**快照与分类**：B20260922\-009；初始化与值有效性

**缺陷摘要**：flatbuffers 0\.8\.4的safe read\_scalar等函数未做值校验，直接assume\_init将非法字节转为无效bool引发UB，2\.0\.0通过将函数改为unsafe API收紧契约修复该问题

**根因链与修复**：触发：safe read\_scalar将调用者传入的非0/1字节拷贝到MaybeUninit后调用assume\_init构造bool；错位：生成了Rust不合法的无效bool值；后果：触发未定义行为；修复：将read\_scalar、read\_scalar\_at、emplace\_scalar改为pub unsafe fn，把值合法性校验责任转移给调用方

**unsafe与源位置**：原始文本定位：src/endian\_scalar\.rs

**旧臂结果**：flatbuffers 0\.8\.4下8/8发生无效布尔值未定义行为rc1，所有旧端控制全为干净状态rc0

**新臂结果**：2\.0\.0相同safe负例六次编译拒绝E0133；修复臂不执行，属编译门。有效字节合法控制每端点四次rc0，不能将六次拒绝写为六次合法运行。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）

**环境与profile**：默认Stacked Borrows Miri，空MIRIFLAGS，通过cargo miri run \-\-offline在校验摘要的发布归档上运行，无FFI执行路径，未启用特殊profile

**技术证据边界**：16 default Stacked Borrows Miri runs with empty MIRIFLAGS under unshare user/net isolation via cargo miri run \-\-offline against checksum\-verified published archives, plus 6 build\-stage compile\-rejection checks \(no execution\)\. The 10\-package closure is pure Rust \(8 external registry packages: bitflags, smallvec, thiserror\(\+impl\), syn, quote, proc\-macro2, unicode\-ident\) with no \-sys/cc; flatbuffers has no build\.rs and the only build\.rs files belong to proc\-macro/quote/thiserror helpers emitting cfg flags, so all 16 Miri jobs show zero foreign\-function/ABI errors and the executed path is FFI\-free\. No toolchain\-portability transform: every production file is byte\-identical to the fresh extraction and the three harness bins are byte\-identical across endpoints\. Distribution: 0\.8\.4 negative x5 and negative\_at x3 all invalid\-bool Undefined Behavior rc1 attributed to read\_scalar/read\_scalar\_at assume\_init in endian\_scalar\.rs; legal benign control x4 per endpoint all clean rc0; 2\.0\.0 safe negative/negative\_at x3 each compile\-rejected E0133\. Receipts: b224\-preparation\.json, b224\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B224\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261122\-224/runtime/b224\-harness/probe\-c0084/src/bin/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-014 generic\-array

**身份**：MRG\-CRATES\-GENERICARRAY\-0001；crate：generic\-array；仓库：[来源](https://github.com/fizyk20/generic-array.git)

**版本对**：0\.14\.4 → 0\.14\.5；原修复版本字段：0\.14\.5

**来源线索**：fix\_pr=[来源](https://github.com/fizyk20/generic-array/pull/120)；source\_prs=\["[来源](https://github.com/fizyk20/generic-array/pull/120)"\]

**修复定位**：fix\_commit=fd2e16bec41cab99dfa3cc31f0fede5958658d52；fix\_commits=\["fd2e16bec41cab99dfa3cc31f0fede5958658d52"\]；fix\_pr=[来源](https://github.com/fizyk20/generic-array/pull/120)；source\_prs=\["[来源](https://github.com/fizyk20/generic-array/pull/120)"\]

**快照与分类**：B20260922\-009；初始化与值有效性

**缺陷摘要**：GenericArrayIter在部分消耗后执行clone操作，会通过assume\_init生成含未初始化引用槽的GenericArray，构造出非法无效值触发未初始化内存UB。

**根因链与修复**：触发：部分消耗的GenericArrayIter调用clone方法；错位：克隆逻辑直接通过assume\_init将未初始化槽位视为已初始化生成GenericArray；后果：暴露的引用元素变为非法无效值触发UB；修复：调整克隆逻辑确保所有槽位完成合法初始化后再生成数组。

**unsafe与源位置**：原始文本定位：src/iter\.rs:111

**旧臂结果**：generic\-array 0\.14\.4版本触发未初始化内存构造非法引用UB，3次测试全部触发Miri告警，对应位置为src/iter\.rs第111行的array\.assume\_init操作

**新臂结果**：generic\-array 0\.14\.5版本相同触发场景下3次测试全部通过，官方全部61项测试通过，仅2项历史arr\!文档测试与指定nightly版本编译不兼容

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：default\-seed repeats only; auxiliary default SB and debug TB show same direction

**环境与profile**：toolchain=nightly\-2026\-01\-15；target=x86\_64\-unknown\-linux\-gnu；profile=release；MIRIFLAGS=\-Zmiri\-tree\-borrows；lint\_compatibility=\-\-cap\-lints=warn for crate/harness; doctest test\-builder injects linker only

**技术证据边界**：Partly\-consumed GenericArrayIter clone materializes an uninitialized reference slot; no whole\-crate safety claim\. Official fixed\-release code tests 61/61 passed; 2 historical arr\! doctests are compile\-incompatible with the pinned nightly \(12/14 passed\)\.

**复现harness**：cases/MRG\-CRATES\-GENERICARRAY\-0001/harness\-generic\-array\-0\.14\.4/tests/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=未记录

**本条缺失项**：api\_contract\_change、repair input是否已入包

### A\-015 hashbrown

**身份**：MRG\-CRATES\-HASHBROWN\-0001；crate：hashbrown；仓库：[来源](https://github.com/rust-lang/hashbrown)

**版本对**：0\.16\.1 → 0\.17\.0；原修复版本字段：0\.17\.0

**来源线索**：issue\_urls=\["[来源](https://github.com/rust-lang/hashbrown/issues/705)"\]；fix\_pr=[来源](https://github.com/rust-lang/hashbrown/pull/692)；source\_prs=\["[来源](https://github.com/rust-lang/hashbrown/pull/692)"\]

**修复定位**：fix\_commit=7b3bba6eb4b2f03636155c918552b5f30c1a05b3；fix\_commits=\["7b3bba6eb4b2f03636155c918552b5f30c1a05b3"\]；fix\_pr=[来源](https://github.com/rust-lang/hashbrown/pull/692)；source\_prs=\["[来源](https://github.com/rust-lang/hashbrown/pull/692)"\]

**快照与分类**：B20260921\-003；初始化与值有效性

**缺陷摘要**：hashbrown 0\.16\.1 RawTableInner::ctrl\_slice在未初始化的控制字节上构造已初始化Tag的可变切片引用，触发未初始化内存UB，默认SB Miri不可观测，递归验证可稳定检测，0\.17\.0改用MaybeUninit修复

**根因链与修复**：触发：hashbrown 0\.16\.1中fallible\_with\_capacity用new\_uninitialized分配控制字节后，直接通过slice::from\_raw\_parts\_mut构造\&mut \[Tag\]；错位：该引用指向未初始化内存，违反初始化值有效性契约；后果：形成未初始化内存的未定义行为；修复：0\.17\.0将返回类型改为\&mut \[MaybeUninit\<Tag\>\]，从类型层面消除非法引用

**unsafe与源位置**：原始文本定位：src/raw/mod\.rs:2671

**旧臂结果**：0\.16\.1仅在实验性 \-Zmiri\-recursive\-validation 增强检查下八次rc1，src/raw/mod\.rs:2671报告未初始化值构造UB；默认SB、空MIRIFLAGS对照四次rc0，未观测到该UB。

**新臂结果**：0\.17\.0同一增强配置下八次rc0；默认SB对照四次rc0。增强检查与默认配置结果分列，不作统一默认模型成功声明。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）

**环境与profile**：实验 \-Zmiri\-recursive\-validation 增强检查；默认SB空MIRIFLAGS另作对照；两profile但名称未记录；工具链未记录。无TB/ignore\-leaks/permissive\-provenance，强化与弱化不同。

**技术证据边界**：技术根范围限定于hashbrown 0\.16\.1中fallible\_with\_capacity相关的未初始化内存构造缺陷，实验仅覆盖该特定测试路径，该缺陷在默认SB配置下不具备可观测性，不代表全库无其他UB

**复现harness**：未记录

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=未记录

**本条缺失项**：复现harness、api\_contract\_change、repair input是否已入包

### A\-016 lzf

**身份**：MRG\-CRATES\-LZF\-0001；crate：lzf；仓库：[来源](https://github.com/badboy/lzf-rs)

**版本对**：0\.3\.1 → 0\.3\.2；原修复版本字段：0\.3\.2

**来源线索**：alias\_ids=\["RUSTSEC\-2022\-0067","GHSA\-5m39\-wx2q\-mxg3"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2022-0067)"\]；fix\_pr=[来源](https://github.com/badboy/lzf-rs/issues/9)

**修复定位**：fix\_pr=[来源](https://github.com/badboy/lzf-rs/issues/9)

**快照与分类**：B20261125\-248；初始化与值有效性

**缺陷摘要**：lzf 0\.3\.1的safe API存在两处健全性缺陷：compress读取未初始化哈希表槽生成非法整数值，decompress通过转换的共享裸指针违规写入，0\.3\.2版本修复后所有工作负载运行正常

**根因链与修复**：首先compress使用mem::uninitialized分配65536项usize哈希表，首次迭代读取未初始化槽赋值给ref\_offset生成非法整数值触发UB。同时decompress将共享slice引用转换为可变裸指针执行ptr::copy\_nonoverlapping，违反Stacked Borrows权限规则。版本通过零初始化哈希表与输出Vec、替换为checked copy\_from\_slice完成修复，不再触发UB。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/compress\.rs","function":"compress","sink":"mem::uninitialized::\<\[usize; 1\<\<16\]\>\(\) hash table, slot read into ref\_offset","vulnerable\_line":58\},\{"file":"src/decompress\.rs","function":"decompress","sink":"mem::transmute\(\&output\[\.\.\]\) to \*mut then ptr::copy\_nonoverlapping write","vulnerable\_line":53\}\]

**旧臂结果**：v0\.3\.1版本在debug与release双模式下，compress操作读取未初始化内存触发未定义行为返回rc1，decompress操作违反Stacked Borrows别名规则触发未定义行为返回rc1

**新臂结果**：v0\.3\.2版本所有6个测试单元全场景合法执行返回rc0，无未定义行为

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=12（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\.3\.1\_uninit\_compress\_rc1\_both\_profiles\_and\_sb\_aliasing\_decompress\_rc1\_both\_profiles\_fixed\_0\.3\.2\_all\_six\_cells\_rc0\_legal\_control\_buffertosmall\_rc0\_both\_arms\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；features=crate default features; harness path\-dependency, no extra features enabled；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API uninitialized\-memory and Stacked\-Borrows aliasing triggers plus a sound BufferTooSmall early\-return legal control on pinned x86\_64 default Stacked Borrows across debug and release; advisory is informational=unsound; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-lzf\-old/src/bin/uninit\_compress\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-017 marc

**身份**：MRG\-CRATES\-MARC\-0001；crate：marc；仓库：[来源](https://github.com/blackbeam/rust-marc)

**版本对**：1\.5\.0 → 2\.0\.0；原修复版本字段：2\.0\.0

**来源线索**：来源=\["[来源](https://github.com/blackbeam/rust-marc/issues/7)","[来源](https://rustsec.org/advisories/RUSTSEC-2021-0014.html)"\]

**修复定位**：fix\_commit=6299af0ab17f070a78b75367e14b9101c29ce475；fix\_commits=\["6299af0ab17f070a78b75367e14b9101c29ce475"\]

**快照与分类**：B20260926\-032；初始化与值有效性

**缺陷摘要**：marc 1\.5\.0的Record::read调用reserve后用unsafe set\_len暴露未初始化容量给安全Read，触发未初始化内存读UB，2\.0\.0改用resize零初始化修复该问题

**根因链与修复**：Record::read解析五字节长度头后调用reserve申请空间，随即通过unsafe set\_len将长度扩展到未初始化区域。将未初始化的缓冲区切片传递给安全Read::read\_exact。读取逻辑检查目标缓冲区时触发未初始化内存读取UB，修复后用resize全零初始化缓冲区，仅返回正常传播的Read错误

**unsafe与源位置**：implementation\_locus=\["Record::read"\]；target\_files=\["src/lib\.rs"\]

**旧臂结果**：marc 1\.5\.0中Record::read路径调用reserve后unsafe set\_len直接传递未初始化切片给safe Read操作，触发默认Stacked Borrows Miri报告的未初始化内存读取UB，3/3次触发运行均检出UB

**新臂结果**：marc 2\.0\.0修复后该路径调用resize完成零初始化，相同触发路径仅观测到初始化字节，Record::read返回正常传播错误rc0，无UB，3/3次运行均干净无异常

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：Miri使用空MIRIFLAGS默认Stacked Borrows模式，非共享用户网络隔离环境，离线锁定构建，校验发布包校验和，按端点vendored闭包处理依赖，分别校验对应Cargo\.lock，校验和门控crates\.io下载

**技术证据边界**：12 default Stacked Borrows Miri runs with empty MIRIFLAGS \(two harness binaries x two endpoints x three repetitions\) under unshare user/net isolation and offline locked builds with checksum\-verified published archives and per\-endpoint vendored closures \(13 crates for 1\.5\.0 on the error\-chain 0\.10 / backtrace line; 1 zero\-dependency crate for 2\.0\.0\), each verified aligned to its Cargo\.lock and acquired through checksum\-gated crates\.io downloads in a separate non\-execution phase\. Runtime differential: in 1\.5\.0 Record::read parses a five\-byte length leader, calls data\.reserve\(len\-5\) then unsafe data\.set\_len\(len\), and hands the still\-uninitialized slice data\[5\.\.len\] to a safe Read::read\_exact; a safe reader that observes its destination byte triggers an uninitialized\-memory read which default Stacked Borrows Miri reports as Undefined Behavior in 3/3 safe public\-API negative runs\. In 2\.0\.0 the same path calls data\.resize\(len, 0\), zero\-initializing the buffer, so the identical witness only observes initialized bytes and Record::read returns a normal propagated error with rc0 and no UB in 3/3 runs\. A fully\-initialized legal control is clean rc0 on both versions in 6/6 runs\. Per\-cell logs are byte\-identical after stripping the variable cargo elapsed\-time token\. Receipts: b209\-preparation\.json, b209\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B209\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261119\-209/runtime/harness\-1\.5\.0/src/bin/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-018 memoffset

**身份**：MRG\-CRATES\-MEMOFFSET\-0001；crate：memoffset；仓库：[来源](https://github.com/Gilnaa/memoffset)

**版本对**：0\.4\.0 → 0\.5\.0；原修复版本字段：0\.5\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2019\-0011","CVE\-2019\-15553","GHSA\-rh89\-x75f\-rh3c"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2019-0011)","[来源](https://github.com/Gilnaa/memoffset/issues/9#issuecomment-505461490)"\]

**修复定位**：fix\_commit=fe0dce0d460013356ade74fb7472b578ef0d6065

**快照与分类**：B20261125\-248；初始化与值有效性

**缺陷摘要**：memoffset 0\.4\.0的span\_of\!宏通过mem::uninitialized\(\)构造含未初始化整数字段的非法值触发UB，0\.5\.0改用MaybeUninit裸指针算术后运行正常，可通过禁止unsafe代码的安全 harness复现。

**根因链与修复**：vulnerable 0\.4\.0版本span\_of\!宏调用mem::uninitialized\(\)直接实例化结构体，生成含未初始化整数字段的非法标量值。该非法值违反Rust值有效性不变量，在读取未初始化内存时触发未定义行为。0\.5\.0版本替换为基于MaybeUninit的let\_base\_ptr\!实现，全程仅操作裸指针，不再生成非法初始化值，运行结果合法。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/span\_of\.rs","function":"span\_of\! macro entry \(cfg\(not\(memoffset\_constant\_expression\)\)\)","sink":"let root: $sty = $crate::mem::uninitialized\(\); materializes an uninitialized struct value whose integer fields violate validity, then field addresses are taken","vulnerable\_line":174\}\]

**旧臂结果**：vulnerable版本0\.4\.0的uninit\_span用例在debug与release双profile下触发未初始化内存读取UB，返回rc1；合法偏移控制用例双版本双profile均返回rc0

**新臂结果**：fixed版本0\.5\.0的uninit\_span用例通过MaybeUninit原始指针实现正确偏移，返回rc0，无外错

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\.4\.0\_uninit\_span\_rc1\_debug\_and\_release\_fixed\_0\.5\.0\_uninit\_span\_rc0\_debug\_and\_release\_via\_maybeuninit\_let\_base\_ptr\_raw\_pointer\_with\_span\_4\_8\_legal\_control\_offset\_of\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=memoffset exposes no cargo features; four harness packages differ only in the memoffset path dependency version \(0\.4\.0 vs 0\.5\.0\) and the bin \(legal\_control vs uninit\_span\)；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-macro\-reachable uninitialized\-value construction plus a sound legal control on pinned x86\_64 default Stacked Borrows across debug and release; unsound advisory \(informational=unsound\) backed by a real interpreter\-level rc1/rc0 differential, consistent with the 18 prior unsound tier\-A records; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-mof\-ub\-old/src/bin/uninit\_span\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-019 reorder

**身份**：MRG\-CRATES\-REORDER\-0001；crate：reorder；仓库：[来源](https://github.com/tiby312/reorder)

**版本对**：1\.0\.3 → 1\.1\.0；原修复版本字段：1\.1\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2021\-0050","CVE\-2021\-29941","CVE\-2021\-29942","GHSA\-3h87\-v52r\-p9rg","GHSA\-jpwg\-6gf5\-5vh9"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2021-0050)","[来源](https://github.com/tiby312/reorder/issues/1)"\]

**修复定位**：fix\_commit=5a7aa092eaf9de87300e6c5b25a2df953d60ee90

**快照与分类**：B20261125\-248；初始化与值有效性

**缺陷摘要**：reorder 1\.0\.3的safe swap\_index信任ExactSizeIterator::len\(\)返回值，允许谎报长度的安全迭代器通过set\_len暴露未初始化u32元素，引发内存未初始化读取UB，1\.1\.0将其改为pub unsafe fn形成编译门

**根因链与修复**：触发方为谎报len\(\)=3但仅产出2个元素的安全LieIter，传入reorder 1\.0\.3的safe swap\_index后，错位调用set\_len将未写入的第3个堆u32槽标记为初始化，后果是安全代码读取该未初始化内存触发UB；修复方式为1\.1\.0将swap\_index改为unsafe fn，强制调用者保证迭代器长度与产出元素数一致

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"swap\_index \(1\.0\.3 safe fn; 1\.1\.0 made pub unsafe fn\)","sink":"vec\.set\_len\(len\) with len from bla\.len\(\) asserts len initialized elements after only the yielded items were written \(from\_raw\_parts\_mut capacity slice at line 48; set\_len at line 54\), exposing the unwritten tail to safe reads","vulnerable\_line":54\}\]

**旧臂结果**：1\.0\.3版本双profile运行时触发未初始化堆槽读取的未定义行为，返回码1，合法置换控制项运行返回码0无异常

**新臂结果**：1\.1\.0版本双profile触发Rust编译错误E0133，因swap\_index标记为unsafe函数被安全代码直接调用遭编译拒绝，无执行过程；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_1\.0\.3\_uninit\_set\_len\_rc1\_debug\_and\_release\_interpreter\_uninitialized\_heap\_slot\_UB\_fixed\_1\.1\.0\_identical\_program\_rc1\_debug\_and\_release\_via\_E0133\_unsafe\_fn\_compile\_gate\_no\_execution\_legal\_control\_reorder\_index\_valid\_permutation\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=reorder defines no \[features\] on either version; the four harness packages differ only in the reorder path dependency version \(1\.0\.3 vs 1\.1\.0\) and the bin \(legal\_control vs uninit\_set\_len\), with the old/new bin sources byte\-identical within each arm；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-trait\-reachable uninitialized\-memory exposure on pinned x86\_64 default Stacked Borrows across debug and release, plus a sound reorder\_index legal control on both versions; the fixed release blocks the identical safe program at compile time \(E0133 unsafe\-fn bound\), a compile\-gate differential consistent with the lru and rgb tier\-A precedents; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-ro\-ub\-old/src/bin/uninit\_set\_len\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-020 rgb

**身份**：MRG\-CRATES\-RGB\-0001；crate：rgb；仓库：[来源](https://github.com/kornelski/rust-rgb)

**版本对**：0\.8\.18 → 0\.8\.20；原修复版本字段：0\.8\.20

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0029","CVE\-2020\-25016","GHSA\-g4rw\-8m5q\-6453"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0029)","[来源](https://github.com/kornelski/rust-rgb/issues/35)"\]

**修复定位**：fix\_commit=3c7036221ba7d96d2b904fbee6fb87d8bec1aadf

**快照与分类**：B20261125\-248；初始化与值有效性

**缺陷摘要**：rgb 0\.8\.18的ComponentBytes::as\_bytes通过unsafe从\_raw\_parts将带填充的组件切片重解释为\&\[u8\]，安全API读取未初始化填充字节触发UB，0\.8\.20收紧Pod trait bounds用E0599编译门拦截

**根因链与修复**：rgb 0\.8\.18为所有满足Copy\+Send\+Sync\+'static的类型无条件实现ComponentBytes，其安全的as\_bytes方法通过unsafe from\_raw\_parts将组件切片强制转换为字节切片。当组件类型存在结构体填充字节时，生成的字节切片覆盖未初始化的填充区域，通过安全API直接读取该区域触发未初始化内存访问UB。0\.8\.20将ComponentBytes移至默认开启的as\-bytes特性后，将类型约束收紧为T: rgb::Pod，非Pod类型调用as\_bytes时触发E0599编译错误，彻底阻止该非法重解释行为

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/internal/pixel\.rs","function":"ComponentBytes::as\_bytes \(0\.8\.18 unconditional Copy bound\)","sink":"core::slice::from\_raw\_parts\(slice\.as\_ptr\(\) as *const \_, slice\.len\(\) * core::mem::size\_of::\<T\>\(\)\) includes struct padding bytes in the returned \&\[u8\]","vulnerable\_line":23\}\]

**旧臂结果**：版本0\.8\.18下，带填充字节的RGB结构体通过safe trait方法触发未初始化填充字节读取的未定义行为，解释器返回rc1；合法对照rgb\_u8\_as\_bytes测试在所有配置下返回rc0无异常

**新臂结果**：版本0\.8\.20下，相同输入因不满足Pod trait约束触发rustc E0599编译拒绝，编译中止返回rc1，无任何程序执行与未定义行为发生；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\.8\.18\_padded\_bytes\_rc1\_debug\_and\_release\_interpreter\_uninitialized\_padding\_UB\_fixed\_0\.8\.20\_identical\_program\_rc1\_debug\_and\_release\_via\_E0599\_Pod\_compile\_gate\_no\_execution\_legal\_control\_rgb\_u8\_as\_bytes\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=rgb 0\.8\.18 defines no default feature; rgb 0\.8\.20 default = \["as\-bytes"\] which enables the Pod\-gated ComponentBytes and pulls bytemuck; four harness packages differ only in the rgb path dependency version and the bin \(legal\_control vs padded\_bytes\)；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-trait\-reachable uninitialized\-padding byte reinterpretation on pinned x86\_64 default Stacked Borrows across debug and release, plus a sound u8 legal control on both versions; the fixed release blocks the identical non\-Pod input at compile time \(E0599 Pod bound\), a compile\-gate differential consistent with the lru tier\-A precedent; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-rgb\-ub\-old/src/bin/padded\_bytes\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-021 safe\-transmute

**身份**：MRG\-CRATES\-SAFETRANSMUTE\-0001；crate：safe\-transmute；仓库：[来源](https://github.com/nabijaczleweli/safe-transmute-rs)

**版本对**：0\.10\.0 → 0\.10\.1；原修复版本字段：0\.10\.1

**来源线索**：来源=\["[来源](https://github.com/nabijaczleweli/safe-transmute-rs/pull/36)"\]

**修复定位**：fix\_commit=a134e06d740f9d7c287f74c0af2cd06206774364；fix\_commits=\["a134e06d740f9d7c287f74c0af2cd06206774364"\]

**快照与分类**：B20260924\-025；初始化与值有效性

**缺陷摘要**：Vec transmute包装器错误交换长度与容量参数，通过Vec::from\_raw\_parts构造出非法的Vec实例，在指定Miri配置下直接触发未初始化读取UB

**根因链与修复**：触发：调用存在缺陷的Vec transmute包装器；错位：将Vec的length与capacity参数交换传入Vec::from\_raw\_parts；后果：声明超出原有效长度的容量字节为已初始化，触发未初始化读取UB；修复：修正参数传入顺序，区分合法长度与容量值

**unsafe与源位置**：implementation\_locus=\["safe\_transmute::guarded\_transmute\_vec\_permissive","safe\_transmute::guarded\_transmute\_to\_bytes\_vec"\]；target\_files=\["src/lib\.rs","src/to\_bytes\.rs"\]

**旧臂结果**：旧版0\.10\.0在配置\-Zub\-checks=no的TB、SB检查模式下，前向/反向安全u8见证直接报告未初始化读取UB，三文件全新中立TB重建独立复现该UB，历史默认配置下为库前置条件abort非直接Miri UB

**新臂结果**：新版0\.10\.1正常运行退出码为0输出值66，22项编译检查、28项合法语义校验全部通过，8项固定运行时测试、8项原生合法测试全部通过

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）；计数回执：\{"old\_runtime\_UB\_primary\_checks":4,"neutral\_three\_file\_old\_TB\_UB\_checks":1,"fixed\_runtime\_passes":8,"compile\_checks":22,"legal\_semantics\_passes":28,"native\_legal\_passes":8,"native\_negative\_runs":0,"miri\_validation\_and\_alias\_checks\_disabled":false\}；repetitions\_scope=One recorded run per selected matrix cell plus separate fresh neutral TB rebuild; historical failed attempts are retained and not counted as successful repetitions\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustflags=\["\-Zub\-checks=no"\]；profile=dev；old\_UB\_models=\["Tree Borrows","Stacked Borrows"\]；target=x86\_64\-unknown\-linux\-gnu；default\_features=是；miri\_validation\_and\_alias\_checks\_disabled=否

**技术证据边界**：One swapped Vec len/capacity root across two source locations\.

**复现harness**：batch\-evidence/B20261005\-052/repair\-input\-staging\-v1/MRG\-CRATES\-SAFETRANSMUTE\-0001/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-022 simd\-json\-derive

**身份**：MRG\-CRATES\-SIMDJSONDERIVE\-0001；crate：simd\-json\-derive；仓库：[来源](https://github.com/simd-lite/simd-json-derive/)

**版本对**：0\.11\.0 → 0\.12\.0；原修复版本字段：0\.12\.0

**来源线索**：fix\_pr=[来源](https://github.com/simd-lite/simd-json-derive/pull/68)；source\_prs=\["[来源](https://github.com/simd-lite/simd-json-derive/pull/68)"\]

**修复定位**：fix\_pr=[来源](https://github.com/simd-lite/simd-json-derive/pull/68)；source\_prs=\["[来源](https://github.com/simd-lite/simd-json-derive/pull/68)"\]

**快照与分类**：B20260921\-005；初始化与值有效性

**缺陷摘要**：simd\-json\-derive 0\.11\.0的派生反序列化宏在填充字段前就调用assume\_init初始化未初始化聚合体，生成无效值，触发Miri检测到的未初始化内存未定义行为，0\.12\.0版本修复该问题。

**根因链与修复**：触发：派生反序列化宏在字段写入前对MaybeUninit::uninit\(\)直接调用assume\_init。错位：在所有字段未赋值前就把未初始化聚合体当作合法有效结构体使用。后果：生成包含未初始化数据的无效值，触发Miri报告构造无效值的未定义行为。修复：改用每个字段存入Option局部变量，全部字段填充完成后再组装最终结构体。

**unsafe与源位置**：unsafe\_locations=\["simd\-json\-derive\-int\-0\.11\.0/src/deserialize\.rs generated let mut \_\_res: Self = unsafe\{::std::mem::MaybeUninit::uninit\(\)\.assume\_init\(\)\}; before field population","simd\-json\-derive\-int\-0\.11\.0/src/deserialize\.rs generated ptr::write field writes and mem::forget error path operate around an initially invalid aggregate","simd\-json\-derive\-int\-0\.12\.0/src/deserialize\.rs replaces aggregate initialization with per\-field Option locals and final Ok\(Struct \{ \.\. \}\) assembly"\]；source\_locator\_hints=\[\{"file":"simd\-json\-derive\-int/src/deserialize\.rs"\},\{"file":"simd\-json\-derive/src/lib\.rs"\}\]

**旧臂结果**：simd\-json\-derive 0\.11\.0的String字段PoC与标量字段比较器均在3轮全中触发rc1，Miri检测到在生成的from\_tape内执行MaybeUninit::assume\_init时访问未初始化内存产生未定义行为

**新臂结果**：simd\-json\-derive 0\.12\.0移除了不安全的MaybeUninit与assume\_init调用，改为逐个初始化字段，对应相同语义测试用例3轮全中返回rc0，未检测到未定义行为

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds under unshare user/net namespace, CARGO\_NET\_OFFLINE=true, \-\-offline \-\-locked and empty MIRIFLAGS\. Main matrix: 4 harnesses x 3 = 12 cargo miri invocations\. The 0\.11\.0 String\-field PoC is rc1 with Miri 'Undefined Behavior: constructing invalid value at \.label\.vec\.\.\.ptr: using uninitialized data, but this operation requires initialized memory' in from\_tape in 3/3 rounds; the 0\.11\.0 scalar\-field comparator is also rc1 with an uninitialized\-memory UB in 3/3 rounds, so it is a positive UB comparator rather than a no\-UB control\. Both 0\.12\.0 harnesses are rc0 in 3/3 rounds, printing miri:7 or 13:7\. Independent contract matrix: a byte\-identical empty Vec\<Node\> tape reaches the pre\-aggregate ExpectedMap branch and returns ExpectedMap with rc0/no UB in 6/6 runs across both versions\. Compile matrix: 4 projects x 3 = 12 cargo build invocations, all rc0 Finished with no hard error; binaries are generated but never executed natively\.

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=empty MIRIFLAGS = default Stacked Borrows; no Miri weakening flag；rustflags=\-\-cap\-lints=warn \(build\-time lint compatibility for 2023 crates on 2025 nightly; does not suppress hard errors or Miri UB\)

**技术证据边界**：source\-supported discovery candidate; not evidence that the whole crate is unsound or that these are the first affected/fixed releases

**复现harness**：batch\-20261113\-169/runtime/vuln\-drop\-field\-0\.11\.0/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=否

**本条缺失项**：无

### A\-023 stackvector

**身份**：MRG\-CRATES\-STACKVECTOR\-0001；crate：stackvector；仓库：[来源](https://github.com/Alexhuszagh/rust-stackvector)

**版本对**：1\.2\.0 → 2\.0\.0（修复验证端点，不推断首个修复发布）；原修复版本字段：未记录

**来源线索**：alias\_ids=\["RUSTSEC\-2025\-0166"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0166.html)"\]；issue\_urls=\["[来源](https://github.com/Alexhuszagh/rust-stackvector/issues/5)"\]

**修复定位**：fix\_commit=b3c39dfa6078b3ec620cd78351c85b56ae7078e3

**快照与分类**：B20261017\-088；初始化与值有效性

**缺陷摘要**：StackVec::from\_vec调用未检查构造函数，在复制Vec有效元素前先创建了未初始化的非法数组A，触发Miri的未初始化内存UB诊断

**根因链与修复**：安全入口from\_vec调用from\_vec\_unchecked，后者在复制Vec有效元素前先构造了未初始化的非法数组A。该错位操作直接违反值初始化有效性契约。修复后移除非法的预初始化步骤，先复制有效元素再完成数组构造

**unsafe与源位置**：old\_diagnostic\_location=src/lib\.rs:309:27, mem::uninitialized\(\), safe caller from\_vec at line303；old\_diagnostic=Miri TB/SB: constructing invalid value at \[0\]: encountered uninitialized memory, but expected an integer

**旧臂结果**：Miri检测到未初始化内存构造非法整数值，触发未定义行为

**新臂结果**：Miri运行通过，目标见证无运行时违规

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：validation\_job\_counts=\{"fixed\_new\_target\_miri":12,"legal\_miri":6,"legal\_native":3,"new\_upstream\_native":2,"old\_fix\_upstream\_compile\_only":2,"old\_target\_UB\_miri":6\}；seeds=\[1,2,3\]

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；profile=release；RUSTFLAGS=\-\-cap\-lints=warn；borrow\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：修复版本字段、复现harness、api\_contract\_change

### A\-024 static\-alloc

**身份**：MRG\-CRATES\-STATICALLOC\-0001；crate：static\-alloc；仓库：[来源](https://github.com/197g/static-alloc)

**版本对**：0\.2\.5 → 0\.2\.6；原修复版本字段：0\.2\.6

**来源线索**：advisory\_id=RUSTSEC\-2025\-0042；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0042.html)"\]；fix\_pr=[来源](https://github.com/197g/static-alloc/pull/82)

**修复定位**：fix\_commit=d8d6a7d096d3aaafd963b356a8f1bbd8d26fd967；fix\_pr=[来源](https://github.com/197g/static-alloc/pull/82)

**快照与分类**：B20260923\-018；初始化与值有效性

**缺陷摘要**：MemBump::new未初始化首部Cell\<usize\>计数器，后续分配相关方法读写该未初始化计数器，触发未初始化内存读写UB，修复后该问题消除。

**根因链与修复**：MemBump::new申请存储空间后未将首部Cell\<usize\>计数器初始化为0。后续调用level、分配或reset方法时直接读写该未初始化计数器。修复后在MemBump初始化阶段显式将计数器置0，避免未初始化访问。

**unsafe与源位置**：implementation\_locus=static\_alloc::unsync::MemBump::new in src/unsync/bump\.rs

**旧臂结果**：static\-alloc 0\.2\.5在Tree Borrows和默认SB两种借用模型下，3次触发初始化未完成的MemBump头Cell根UB，sanitized旧触发器在两种模型下均触发UB，3次执行均失败

**新臂结果**：static\-alloc 0\.2\.6在Tree Borrows和默认SB两种借用模型下，3次全部验证通过，未出现未初始化内存相关UB，两种模型下触发器和语义确认均通过

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；repetition\_scope=Primary trigger repeated 3 times per endpoint/model with default Miri seed; repetitions do not establish multi\-seed coverage\. Additional post\-restore confirmations are separate\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustc=rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；miri=miri 0\.1\.0 \(86a49fd71f 2026\-01\-14\)；target=x86\_64\-unknown\-linux\-gnu；profile=release for custom harness; debug for official unsync; Miri ignores opt\-level；RUSTFLAGS=\-A dangerous\_implicit\_autorefs \-A invalid\_reference\_casting

**技术证据边界**：One uninitialized MemBump header Cell root, triggered by safe public API level\(\), allocation and reset paths; selected x86\_64 nightly/alloc feature only\.

**复现harness**：cases/MRG\-CRATES\-STATICALLOC\-0001/validation/isolated/harnesses/static\-alloc\-old/src/bin/trigger\_uninit\_level\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=是

**本条缺失项**：无

### A\-025 tokio

**身份**：MRG\-CRATES\-TOKIO\-0001；crate：tokio；仓库：[来源](https://github.com/tokio-rs/tokio)

**版本对**：1\.15\.0 → 1\.16\.0；原修复版本字段：1\.16\.0

**来源线索**：advisory\_urls=\["[来源](https://github.com/tokio-rs/tokio/pull/4428)"\]；fix\_pr=[来源](https://github.com/tokio-rs/tokio/pull/4428)

**修复定位**：fix\_pr=[来源](https://github.com/tokio-rs/tokio/pull/4428)

**快照与分类**：B20260921\-003；初始化与值有效性

**缺陷摘要**：tokio的io::Take存在缺陷，恶意安全AsyncRead可替换其使用的ReadBuf，通过安全API暴露未初始化内存，修复后通过运行时指针身份断言拦截该行为避免UB

**根因链与修复**：触发：恶意安全AsyncRead替换io::Take使用的嵌套ReadBuf；错位：Take::poll\_read后续直接调用assume\_init/advance；后果：安全API暴露未初始化内存触发未初始化内存UB；修复：记录传入ReadBuf指针，轮询后断言指针一致，异常时panic终止操作

**unsafe与源位置**：unsafe\_locations=\["vendor/tokio\-1\.15\.0/src/io/util/take\.rs Take::poll\_read unsafe assume\_init/advance after an untrusted inner poll\_read can replace the nested ReadBuf","vendor/tokio\-1\.16\.0/src/io/util/take\.rs caller pointer capture let buf\_ptr = buf\.filled\(\)\.as\_ptr\(\);","vendor/tokio\-1\.16\.0/src/io/util/take\.rs post\-poll identity guard assert\_eq\!\(b\.filled\(\)\.as\_ptr\(\), buf\_ptr\);","vendor/tokio\-1\.16\.0/tests/io\_take\.rs BadReader replacement regression marked \#\[should\_panic\]"\]；source\_locator\_hints=\[\{"file":"tokio/src/io/util/take\.rs"\}\]

**旧臂结果**：1\.15\.0恶意AsyncRead见证三次Miri均rc1，报未初始化内存UB。

**新臂结果**：1\.16\.0相同见证三次均因Take::poll\_read指针身份断言发生未捕获安全panic，rc101，无UB或泄漏诊断。两臂合法Take控制共六次rc0；两臂编译共12次rc0。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds x 4 harness projects\. Compile\-only cargo build: 12/12 invocations rc0 with warnings only and zero hard errors on both releases\. Formal default\-Stacked\-Borrows Miri: 6 legal Take semantic\-control invocations all rc0; vulnerable 1\.15\.0 malicious AsyncRead escape 3/3 rc1 with uninitialized\-memory Undefined Behavior; fixed 1\.16\.0 same escape 3/3 rc101 via Take::poll\_read pointer\-identity assertion panic and no Undefined Behavior or leak diagnostic\.

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miriflags=empty MIRIFLAGS = toolchain default Stacked Borrows; no tree\-borrows/disable\-stacked\-borrows/permissive\-provenance/ignore\-leaks flag in formal runs；rustflags=未记录

**技术证据边界**：技术根范围为tokio库io::Take组件的恶意安全AsyncRead引发的未初始化内存暴露问题，实验局限为仅在本地隔离Miri解释器环境验证，未执行原生候选运行，证据仅为技术A类候选，不属于全局去污染最终集

**复现harness**：batch\-20261110\-162/cases/MRG\-CRATES\-TOKIO\-0001/harness/uninit\_escape\_v1150/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=否

**本条缺失项**：无

---

## 边界与整数溢出

索引、容量、尺寸及指针算术的边界不变量，修复可能安全拒绝或移除入口。

### A\-026 bumpalo

**身份**：MRG\-CRATES\-BUMPALO\-0001；crate：bumpalo；仓库：[来源](https://github.com/fitzgen/bumpalo)

**版本对**：3\.2\.0 → 3\.2\.1；原修复版本字段：3\.2\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0006"\]；advisory\_urls=\["[来源](https://github.com/fitzgen/bumpalo/issues/69)","[来源](https://github.com/fitzgen/bumpalo/pull/70)","[来源](https://rustsec.org/advisories/RUSTSEC-2020-0006)"\]；fix\_pr=[来源](https://github.com/fitzgen/bumpalo/pull/70)

**修复定位**：fix\_commit=d08bc37de3dd471ea564a954a2de1d0caf045f65；fix\_pr=[来源](https://github.com/fitzgen/bumpalo/pull/70)

**快照与分类**：B20260921\-007；边界与整数溢出

**缺陷摘要**：bumpalo重分配已占用块时错误复制新容量长度而非已初始化旧长度，越界读取源分配外24字节触发Tree Borrows UB，修复后该异常消失。

**根因链与修复**：重分配增长路径将new\_size而非old\_size传入ptr::copy，超出源分配读取；已观测越界24字节，非单纯已分配备用字节读。修复使用旧长度作为复制长度。

**unsafe与源位置**：source\_locator\_hints=\[\{"file":"src/lib\.rs","function":"bump allocation/reallocation"\}\]

**旧臂结果**：bumpalo 3\.2\.0版本在Tree Borrows模式下触发Chunk尾部越界读取的未定义行为，3次重复均复现异常

**新臂结果**：bumpalo 3\.2\.1版本对应异常已修复，3次重复均无上述未定义行为，退出码为0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：tree\_borrows\_old\_UB\_fixed0\_repeated3; semantic\_3\_pass\_both\_releases; default\_arena\_growth\_probe\_old\_UB\_fixed0

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustc=rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；miri=miri 0\.1\.0 \(86a49fd71f 2026\-01\-14\)；cargo=cargo 1\.94\.0\-nightly \(6d1bd93c4 2026\-01\-10\)；host=x86\_64\-unknown\-linux\-gnu；seed=Miri default seed; three repeats establish default\-seed repeatability, not multi\-seed coverage；lint\_compatibility=RUSTFLAGS=\-\-cap\-lints=warn for harness builds; RUSTDOCFLAGS \-\-test\-builder rustc\-cap\-lints\-shim for doctests; environment\-only, released source untouched

**技术证据边界**：A claim limited to the RUSTSEC\-2020\-0006 / PR \#70 in\-place realloc grow over\-read under the pinned Tree Borrows primary profile and the documented safe\-API triggers; it does not assert 3\.2\.1 has no other UB\.

**复现harness**：cases/MRG\-CRATES\-BUMPALO\-0001/harness\-bumpalo\-3\.2\.0/tests/regression\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-027 bytes

**身份**：MRG\-CRATES\-BYTES\-0001；crate：bytes；仓库：[来源](https://github.com/tokio-rs/bytes)

**版本对**：1\.11\.0 → 1\.11\.1；原修复版本字段：1\.11\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0007","GHSA\-434x\-w66g\-qw3r"\]；advisory\_urls=\["[来源](https://github.com/advisories/GHSA-434x-w66g-qw3r)","[来源](https://rustsec.org/advisories/RUSTSEC-2026-0007)"\]

**修复定位**：fix\_commit=d0293b0e35838123c51ca5dfdf468ecafee4398f

**快照与分类**：B20260921\-008；边界与整数溢出

**缺陷摘要**：BytesMut的reserve接口未做合法校验，接受接近usize::MAX的非法容量，触发溢出后生成超大切片元数据引发未定义行为

**根因链与修复**：触发时传入接近usize::MAX的容量参数，reserve逻辑中的new\_cap\+offset未检查直接环绕溢出，导致回收条件误判、容量被破坏，后续安全的put操作构造出超大非法切片，根因修复为替换为checked\_add加法校验

**unsafe与源位置**：source\_locator\_hints=\[\{"file":"未记录","function":"BytesMut::reserve"\}\]

**旧臂结果**：bytes 1\.11\.0在release模式Tree Borrows配置下，reserve相关逻辑中arithmetic溢出导致超大切片调用slice::from\_raw\_parts\_mut触发未定义行为，3轮测试均触发UB；默认Stacked Borrows配置下同样触发UB，debug模式下触发panic

**新臂结果**：bytes 1\.11\.1修复后release Tree Borrows模式下溢出触发正常panic，3轮测试语义验证全部通过，默认Stacked Borrows配置下运行通过，debug模式下正常触发溢出panic

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：release TB: old oversized\-slice UB / fixed overflow panic 3/3; semantic 3 pass both; default SB old UB / fixed pass; debug profile both panic \(advisory scope excludes overflow=panic\)

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustc=rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；miri=miri 0\.1\.0 \(86a49fd71f 2026\-01\-14\)；cargo=cargo 1\.94\.0\-nightly \(6d1bd93c4 2026\-01\-10\)；host=x86\_64\-unknown\-linux\-gnu；profile=cargo miri test \-\-release \(overflow checks off / wrapping\); advisory scope；seed=Miri default seed; three repeats establish default\-seed repeatability, not multi\-seed coverage；lint\_compatibility=RUSTFLAGS=\-\-cap\-lints=warn for harness builds; doctest test\-builder shim injects the bfd linker without downgrading lints; released source untouched

**技术证据边界**：Limited to RUSTSEC\-2026\-0007 / GHSA\-434x\-w66g\-qw3r: unique\-reclaim reserve arithmetic overflow under release/wrapping overflow configuration with the documented safe\-API geometry; no assertion that 1\.11\.1 has no other UB\.

**复现harness**：cases/MRG\-CRATES\-BYTES\-0001/repair\-trigger/tests/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-028 caja

**身份**：MRG\-CRATES\-CAJA\-0001；crate：caja；仓库：[来源](https://github.com/EmanuelGCC/Caja)

**版本对**：0\.2\.1 → 0\.3\.0；原修复版本字段：0\.3\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0130"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0130.html)"\]；issue\_url=[来源](https://github.com/EmanuelGCC/Caja/issues/1)

**修复定位**：fix\_commit=564aef6ef7d6e722f54ddb42ee5aeccc4c1d48b1

**快照与分类**：B20261014\-081；边界与整数溢出

**缺陷摘要**：Safe Index和IndexMut\<usize\>未检查索引与长度的大小关系就生成引用，对含4个u32元素的容器使用索引4时，在16字节分配末尾偏移16处构造引用触发UB，修复方案在引用构造前添加索引小于长度的断言校验

**根因链与修复**：未做边界检查的索引参数传入Safe Index实现后，直接执行指针加法越界访问分配末尾偏移位置构造出非法引用。该非法引用指向16字节分配的边界外区域，触发Miri报告指针需可解引用4字节的UB。修复逻辑在引用构造前校验索引小于长度，提前终止非法操作执行预期panic。

**unsafe与源位置**：未记录

**旧臂结果**：caja 0\.2\.1版本在种子0、1的读/写路径下各自触发Miri未定义行为

**新臂结果**：caja 0\.3\.0版本在种子0、1下均可捕获预期panic且保留状态，精准修复与隔离读/写路径在种子0下通过校验

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=2（保持原口径，非统一每臂重复次数）；repetition\_scope=Two seeds per published old/new trigger; one seed per exact fix/isolated trigger and per semantic run\.

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=\-Zmiri\-tree\-borrows \-Zmiri\-preemption\-rate=0\.1 \-Zmiri\-seed=\<0\|1\>；features=default; no registry dependencies；miri\_profile\_caveat=release retains other profile settings; Miri ignores opt\-level

**技术证据边界**：Single missing\-bound root in retained real crate context\. No empty/ZST, invalid\-value constructor, mutable aliasing or whole\-crate soundness claim; as\_mut\_slice\(\&self\)\-\>\&mut\[T\] is out of scope\.

**复现harness**：batch\-20261014\-081/caja\-v1/inputs/harnesses/old/src/entry\.rs

**保留治理字段**：人工复核状态=deferred per user instruction；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：unsafe与源位置、repair input是否已入包

### A\-029 capnp

**身份**：MRG\-CRATES\-CAPNP\-0001；crate：capnp；仓库：[来源](https://github.com/capnproto/capnproto-rust)

**版本对**：0\.23\.1 → 0\.24\.0；原修复版本字段：0\.24\.0

**来源线索**：来源=\["[来源](https://github.com/capnproto/capnproto-rust/issues/605)","[来源](https://github.com/capnproto/capnproto-rust/pull/606)","[来源](https://github.com/capnproto/capnproto-rust/pull/607)","[来源](https://patch-diff.githubusercontent.com/raw/capnproto/capnproto-rust/pull/606.patch)","[来源](https://patch-diff.githubusercontent.com/raw/capnproto/capnproto-rust/pull/607.patch)"\]

**修复定位**：fix\_commit=ebf0e4ad4d42e2c32ccd2444732f3398c8e3196b；fix\_commits=\["ebf0e4ad4d42e2c32ccd2444732f3398c8e3196b","0f6955100c933c6a54f154cf367af29856d86a51"\]

**快照与分类**：B20260924\-025；边界与整数溢出

**缺陷摘要**：capnp库v0\.23\.1的constant::Reader公开字段绕过手动构造的不安全前置条件，安全代码可越界调用未检查读取触发UB，修复后拒绝违规构造并通过编译验证

**根因链与修复**：安全客户端利用constant::Reader的公开字段直接构造实例，绕过了文档规定的手动构造必须为unsafe的前置契约。调用get方法后进入未检查的根读取逻辑执行越界指针运算触发Tree Borrows与Stacked Borrows下的UB。修复后将相关字段改为非公开，违规构造触发E0451编译错误拦截该不安全路径。

**unsafe与源位置**：implementation\_locus=\["capnp::constant::Reader::\{public fields,get\}"\]；target\_files=\["src/constant\.rs"\]

**旧臂结果**：旧版0\.23\.1在TB、SB检查模式下，安全常量Reader字面量触发越界指针算术UB，三文件全新TB重建复现相同UB，保留历史原生消息处理间隙与无效常量v1panic

**新臂结果**：新版0\.24\.0在编译阶段以E0451错误拒绝非法构造，非Miri运行通过，6项编译检查、18项合法语义校验、9项常规消息测试、9项生成常量测试全部通过；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）；计数回执：\{"old\_runtime\_UB\_primary\_checks":2,"neutral\_three\_file\_old\_TB\_UB\_checks":1,"compile\_checks":6,"legal\_semantics\_passes":18,"ordinary\_message\_passes":9,"generated\_constant\_passes":9,"native\_negative\_runs":0\}；repetitions\_scope=One run per primary matrix cell; separately generated neutral three\-file TB reconstruction\. Historical new\-native message\-process gap and invalid constant\-v1 panic retained, not counted as passes\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustflags=未记录；profile=dev；old\_UB\_models=\["Tree Borrows","Stacked Borrows"\]；target=x86\_64\-unknown\-linux\-gnu；default\_features=是

**技术证据边界**：One constant::Reader field visibility and unsafe\-construction boundary root\. Old runtime TB/SB UB; fixed negative E0451; 18 legal controls\. Generated constants emulate capnpc output; actual capnpc not executed\.

**复现harness**：batch\-evidence/B20261004\-048/repair\-input\-staging/MRG\-CRATES\-CAPNP\-0001/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-030 crossbeam\-epoch

**身份**：MRG\-CRATES\-CROSSBEAMEPOCH\-0001；crate：crossbeam\-epoch；仓库：[来源](https://github.com/crossbeam-rs/crossbeam)

**版本对**：0\.9\.4 → 0\.9\.5；原修复版本字段：0\.9\.5

**来源线索**：advisory\_urls=\["[来源](https://github.com/crossbeam-rs/crossbeam/issues/693)","[来源](https://github.com/crossbeam-rs/crossbeam/pull/694)"\]；fix\_pr=[来源](https://github.com/crossbeam-rs/crossbeam/pull/694)

**修复定位**：fix\_commit=385bf3ef8ed0cd3c19e7df973395b16086d1f9b7；fix\_pr=[来源](https://github.com/crossbeam-rs/crossbeam/pull/694)

**快照与分类**：B20260921\-006；边界与整数溢出

**缺陷摘要**：crossbeam\-epoch 0\.9\.4的Pointable切片init接口误将分配字节数作为元素计数，生成非法切片长度，触发Tree Borrows下的OOB指针越界问题，0\.9\.5版本修复后通过Miri校验

**根因链与修复**：Pointable的init实现错误将分配得到的字节总数直接作为切片元素计数传入，生成元素数远超合法范围的非法切片值。后续通过该切片执行指针解引用操作时，Miri检出越界访问的未定义行为。上游PR \#694修正计数逻辑后，目标测试用例全部通过校验。

**unsafe与源位置**：source\_locator\_hints=\[\{"file":"src/atomic\.rs","function":"\<\[MaybeUninit\<T\>\] as Pointable\>::init"\}\]

**旧臂结果**：crossbeam\-epoch 0\.9\.4在Tree Borrows模型下触发OOB未定义行为，3轮检测全部命中，报错为指针可 dereference 所需704字节但对应分配仅含80字节

**新臂结果**：crossbeam\-epoch 0\.9\.5在相同Tree Borrows配置下3轮检测全部通过，未触发对应OOB UB

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：主要模型Tree Borrows；工具链/其他flags未记录。原始范围只承诺该TB目标OOB，不承诺SB无其他UB。

**技术证据边界**：仅PR \#694的byte\-count作为元素数所致OOB，在Tree Borrows目标配置下旧三次UB/新三次通过；不承诺0\.9\.5在SB或全crate无其他UB。

**复现harness**：cases/MRG\-CRATES\-CROSSBEAMEPOCH\-0001/harness\-crossbeam\-epoch\-0\.9\.4/tests/regression\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-031 cryptoki

**身份**：MRG\-CRATES\-CRYPTOKI\-0001；crate：cryptoki；仓库：[来源](https://github.com/parallaxsecond/rust-cryptoki)

**版本对**：0\.12\.0 → 0\.12\.1；原修复版本字段：0\.12\.1

**来源线索**：来源=\["[来源](https://github.com/parallaxsecond/rust-cryptoki/pull/368)","[来源](https://rustsec.org/advisories/RUSTSEC-2026-0286.html)","[来源](https://github.com/parallaxsecond/rust-cryptoki/pull/368.patch)"\]

**修复定位**：fix\_commit=2416870cc7ab4ab59ac86d136599fc1b0275009f；fix\_commits=\["2416870cc7ab4ab59ac86d136599fc1b0275009f"\]

**快照与分类**：B20260926\-031；边界与整数溢出

**缺陷摘要**：cryptoki 0\.12\.0的AllowedMechanisms转换时将CK\_MECHANISM\_TYPE的字节长度误作为元素计数，引发越界，修复后校验对齐并拒绝非倍数长度输入。

**根因链与修复**：触发：使用字节长度ulValueLen直接构造\&\[CK\_MECHANISM\_TYPE\]切片；错位：机制类型尺寸大于1时，切片范围超出底层存储边界；后果：触发OOB未定义行为，修复：改用chunks\_exact解析字节切片，校验非倍数长度并防护空非空值。

**unsafe与源位置**：implementation\_locus=\["Attribute::len AllowedMechanisms","From\<\&Attribute\> for CK\_ATTRIBUTE","TryFrom\<CK\_ATTRIBUTE\> for Attribute"\]；target\_files=\["src/object\.rs"\]

**旧臂结果**：cryptoki 0\.12\.0版本下AllowedMechanisms字节长度/元素计数逻辑存在OOB UB，在TB/SB模型、dev/release配置下共触发12次目标UB，原生运行下2次非零退出非UB证据留存

**新臂结果**：cryptoki 0\.12\.1根修复版本所有对应Miri运行通过，dev/release、TB/SB配置下全部校验合规，未修改的公开allowed\_mechanisms测试在原生与Miri环境下全部运行通过

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；计数回执：\{"logical\_executions\_with\_complete\_receipts":60,"strict\_leak\_checks":true,"native\_matrix\_executions":18,"native\_matrix\_pass":16,"delivered\_trigger\_byte\_identical\_to\_formal\_matrix":true\}；repetitions\_scope=Three primary executions per endpoint/model/profile at same default seed; two controls once each\. No extra execution is claimed for byte\-identical delivered trigger\.

**环境与profile**：models=\["tree\-borrows","stacked\-borrows"\]；profiles=\["dev","release"\]；strict\_leak\_checks=是

**技术证据边界**：One concrete AllowedMechanisms byte\-length/element\-count UB root in cryptoki 0\.12\.0 \-\> bounded src/object\.rs rootfix \-\> published 0\.12\.1\. Safe public roundtrip client uses library\-generated CK\_ATTRIBUTE with live backing\. Pinned x86\_64 Linux nightly\-2026\-01\-15; old triggers same OOB under TB/SB and dev/release, rootfix/new and controls pass\. Unchanged published no\-HSM allowed\_mechanisms tests pass native dev/release and Miri TB/SB; exact test source also passes against rootfix\.

**复现harness**：batch\-evidence/B20260928\-033/isolated/harnesses/cryptoki\-old/src/bin/attribute\_roundtrip\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-032 dahl\-salso

**身份**：MRG\-CRATES\-DAHLSALSO\-0001；crate：dahl\-salso；仓库：[来源](https://github.com/dbdahl/rust-dahl-salso)

**版本对**：0\.6\.6 → 0\.6\.9（修复验证端点，不推断首个修复发布）；原修复版本字段：未记录

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0129"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0129.html)"\]；issue\_urls=\["[来源](https://github.com/dbdahl/rust-dahl-salso/issues/1)"\]

**修复定位**：fix\_commit=6067e2b825afb46a094505b70058bfa33bc73396

**快照与分类**：B20261017\-090；边界与整数溢出

**缺陷摘要**：Safe Clusterings::label使用无边界守卫的get\_unchecked做索引计算，在合法构造的2draw、2item场景下调用label\(2,0\)会越界访问向量末尾之后的位置

**根因链与修复**：安全入口Clusterings::label直接调用不带任何边界守卫的get\_unchecked，传入draw\_index\*n\_items\+item\_index作为访问下标。该错位操作直接触发Miri的assume\(false\)未定义行为。修复后替换为带边界检查的安全索引，越界场景下抛出预期捕获的panic

**unsafe与源位置**：root\_location\_old=src/clustering\.rs:94\-100; get\_unchecked at96\-98；old\_diagnostic=Miri Undefined Behavior: assume called with false at get\_unchecked in clustering\.rs:96:14\-98:71

**旧臂结果**：Miri检测到clustering\.rs第96\-98行的get\_unchecked调用传入false执行assume，触发未定义行为

**新臂结果**：Miri运行通过，捕获预期的已检查绘制索引panic并符合预期载荷要求

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：validation\_job\_counts=\{"fixed\_new\_target\_miri":12,"legal\_miri":6,"legal\_native":3,"new\_upstream\_native":2,"old\_fix\_upstream\_compile\_only":2,"old\_target\_UB\_miri":6\}；seeds=\[1,2,3\]

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；target=x86\_64\-unknown\-linux\-gnu；profile=release；MIRIFLAGS=\-Zmiri\-seed=N \-Zmiri\-preemption\-rate=0\.1; plus \-Zmiri\-tree\-borrows forTB；RUSTFLAGS=\-\-cap\-lints=warn；miri\_optimization\_note=Miri ignores opt\-level; remaining release profile settings apply；borrow\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：修复版本字段、复现harness、api\_contract\_change

### A\-033 fast\-able

**身份**：MRG\-CRATES\-FASTABLE\-0001；crate：fast\-able；仓库：[来源](https://gitee.com/guoyucode/sync-data.git)

**版本对**：1\.13\.6 → 1\.13\.7；原修复版本字段：1\.13\.7

**来源线索**：alias\_ids=\["RUSTSEC\-2025\-0063","GHSA\-95hm\-pr6q\-298w"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0063)"\]

**修复定位**：未记录

**快照与分类**：B20261125\-248；边界与整数溢出

**缺陷摘要**：SyncVec的安全公开get\_uncheck方法未做边界检查直接转发越界索引给slice::get\_unchecked触发UB，1\.13\.7版本改用带锁的checked索引读取，越界时触发安全panic替代UB

**根因链与修复**：安全公开的SyncVec::get\_uncheck方法未做任何边界校验，直接将传入的越界索引转发给内部unsafe块内的slice::get\_unchecked。该操作违反了slice::get\_unchecked的非越界前置契约，触发未定义行为。修复版本1\.13\.7通过重写方法在ReadGuard内使用带边界检查的索引访问，将越界行为转换为安全panic。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/vec\.rs","function":"SyncVec::get\_uncheck","sink":"unsafe \{ \(\&\*self\.dirty\.get\(\)\)\.get\_unchecked\(index\) \} on a safe public method with no bounds check","vulnerable\_line":200\}\]

**旧臂结果**：越界访问调用get\_unchecked触发assume\(false\)未定义行为，进程退出码1；合法索引对照场景退出码0

**新臂结果**：越界访问触发安全panic，退出码101，无未定义行为；合法索引对照场景退出码0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=4（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_oob\_exit\_1\_UB\_fixed\_oob\_exit\_101\_safe\_panic\_zero\_ub\_legal\_control\_exit\_0\_both\_arms

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；features=crate default features; harness path\-dependency, no extra features enabled；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API out\-of\-bounds get\_uncheck trigger plus an in\-bounds legal control on pinned x86\_64 default Stacked Borrows, debug profile only; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-fastable\-old/src/bin/oob\_get\_uncheck\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：修复定位、repair input是否已入包

### A\-034 fast\-float2

**身份**：MRG\-CRATES\-FASTFLOAT2\-0001；crate：fast\-float2；仓库：[来源](https://github.com/Alexhuszagh/fast-float-rust)

**版本对**：0\.2\.1 → 0\.2\.2；原修复版本字段：0\.2\.2

**来源线索**：advisory\_id=RUSTSEC\-2025\-0002；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0002.html)"\]

**修复定位**：原始修复来源：[来源](https://github.com/Alexhuszagh/fast-float-rust/pull/7.patch)、[来源](https://github.com/Alexhuszagh/fast-float-rust/pull/7/commits/9d91b3aa214fe8588208e059e364feb4ca31219a.patch)；包内补丁：\["cases/MRG\-CRATES\-FASTFLOAT2\-0001/evidence/candidate\-fix\-1\.patch", "cases/MRG\-CRATES\-FASTFLOAT2\-0001/evidence/candidate\-fix\-2\.patch"\]

**快照与分类**：B20260923\-017；边界与整数溢出

**缺陷摘要**：fast\-float2 0\.2\.1中safe方法AsciiStr::first未校验缓冲区非空就直接解引用原始指针，空边界切片触发越界读取产生未定义行为，0\.2\.2版本通过空值防护返回Option修复问题

**根因链与修复**：触发：将AsciiStr构造在真实\[u8;1\]的空末端边界切片上后调用safe方法first\(\)。错位：0\.2\.1版本的first\(\)无条件执行unsafe\{\*self\.ptr\}，未检查缓冲区是否为空。后果：产生越界读取的未定义行为，修复后将first\(\)返回值改为Option\<u8\>，空分支提前返回None，非空分支才执行解引用，消除越界访问

**unsafe与源位置**：implementation\_locus=fast\_float2::common::AsciiStr::first in src/common\.rs, plus associated safe wrappers step\_by, step, read\_u64, get\_first in the AsciiStr impl and ByteSlice trait

**旧臂结果**：fast\-float2 0\.2\.1的AsciiStr::first边界处理逻辑存在切片越界读取UB，5次测试全部触发rc1

**新臂结果**：fast\-float2 0\.2\.2通过Option守卫修正边界判断，5次测试全部干净返回rc0，所有对照端点运行均无异常

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=5（保持原口径，非统一每臂重复次数）

**环境与profile**：默认Stacked Borrows Miri，空MIRIFLAGS，用户/网络隔离离线校验归档，零外部依赖，纯Rust无FFI路径

**技术证据边界**：16 default Stacked Borrows Miri runs with empty MIRIFLAGS under unshare user/net isolation and cargo miri run \-\-offline against checksum\-verified published archives\. The dependency closure is zero external registry packages \(each Cargo\.lock holds only the harness and fast\-float2 itself\); the crate has no build\.rs, no \-sys dependency, and all 16 jobs show zero foreign\-function/ABI errors, so the executed path is pure\-Rust FFI\-free\. No toolchain\-portability transform is applied: every production file is byte\-identical to the fresh archive except Cargo\.toml \(one feature key\) and src/lib\.rs \(one cfg module registration\), with src/b221\_probe\.rs the sole additive file; the defect\-bearing src/common\.rs is byte\-identical\. Distribution: 0\.2\.1 negative x5 all out\-of\-bounds read Undefined Behavior rc1 attributed to AsciiStr::first in common\.rs; 0\.2\.2 negative x5 all clean rc0 \(Option guard\); legal benign control x3 per endpoint all clean rc0\. Receipts: b221\-preparation\.json, b221\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B221\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261121\-221/runtime/b221\-harness/probe\-c021/src/bin/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-035 grid

**身份**：MRG\-CRATES\-GRID\-0001；crate：grid；仓库：[来源](https://github.com/becheran/grid)

**版本对**：1\.0\.0 → 1\.0\.1；原修复版本字段：1\.0\.1

**来源线索**：advisory\_id=GHSA\-38c5\-483c\-4qqp；advisory\_urls=\["[来源](https://github.com/becheran/grid/security/advisories/GHSA-38c5-483c-4qqp)"\]

**修复定位**：upstream\_commit=be213bd3528727148bef2d523c89e95d1fd9c072

**快照与分类**：B20261006\-062；边界与整数溢出

**缺陷摘要**：grid 1\.0\.0版本的Grid::expand\_rows未执行检查算术，底层长度算术环绕后生成非法逻辑边界，后续安全get调用触发越界引用UB，该缺陷在1\.0\.1版本得到修复

**根因链与修复**：原root\_cause\_summary：未记录；原ub\_category\.mechanism：expand\_rows computes self\.data\.len\(\) \+ rows * cols and self\.rows \+ rows without checked arithmetic\. Starting with two row\-major elements and cols=2, release\-mode expand\_rows\(usize::MAX/2\) computes \(usize::MAX/2\)*2 == usize::MAX\-1; adding backing len 2 wraps to 0\. resize\_with\(0\) truncates the Vec to len 0, but rows is advanced to usize::MAX/2\+1\. A safe get\(0,0\) passes logical row/col checks then calls get\_unchecked at backing index 0 on a zero\-length slice, which is UB\.；修复概述：对应根修复及发布端点通过；详细修复顺序未记录。

**unsafe与源位置**：target\_files=\["src/lib\.rs"\]

**旧臂结果**：旧版本存在明确未定义行为观测

**新臂结果**：修复版本根修复通过TB与SB校验

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：计数回执：\{"B060\_Miri\_runs":22,"B060\_legal\_native\_runs":6,"B061\_fresh\_entry\_Miri\_runs":6,"historical\_target\_runtimes\_total":34,"historical\_Miri\_runtimes\_total":28,"historical\_native\_legal\_runtimes\_total":6,"native\_negative\_runs":0,"Miri\_checks\_disabled":false\}

**环境与profile**：rustflags=未记录；profile=release；Miri\_checks\_disabled=否

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：cases/MRG\-CRATES\-GRID\-0001/evidence/neutral\-trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change、原root\_cause\_summary

### A\-036 i\_tree

**身份**：MRG\-CRATES\-ITREE\-0001；crate：i\_tree；仓库：[来源](https://github.com/iShape-Rust/iTree)

**版本对**：0\.9\.0 → 0\.10\.0；原修复版本字段：0\.10\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2025\-0165"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0165)","[来源](https://github.com/iShape-Rust/iTree/issues/1)","[来源](https://github.com/iShape-Rust/iTree/commit/a948b891cf159233bfed5b16bf185268fd9e1985)","[来源](https://github.com/iShape-Rust/iTree/compare/0.9.0...0.10.0)"\]

**修复定位**：fix\_commit=a948b891cf159233bfed5b16bf185268fd9e1985

**快照与分类**：B20261125\-248；边界与整数溢出

**缺陷摘要**：i\_tree 0\.9\.0的公开安全方法Tree::node、Tree::mut\_node未校验传入u32索引直接转发给Vec::get\_unchecked，导致安全代码可触发越界引用，0\.10\.0删除对应公开模块修复问题

**根因链与修复**：i\_tree 0\.9\.0将调用者传入的未校验u32索引直接转发给Vec的get\_unchecked接口，未执行任何边界检查。该错位导致安全代码无需unsafe块即可获得越界的Node共享或可变引用，触发未定义行为。0\.10\.0删除全部公开的tree/node/store/array模块，将对应访问器改为pub\(super\)消除外部可达性以修复缺陷

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/tree\.rs","function":"Tree::node","sink":"pub fn node\(\&self, index: u32\) \-\> \&Node\<T\> \(:63\) on 0\.9\.0 is safe and public and calls self\.store\.buffer\.get\_unchecked\(index as usize\) \(:65\) with no bounds check; 0\.10\.0 has no such public accessor \(src/key/tree\.rs:96 is pub\(super\)\)"\},\{"file":"src/tree\.rs","function":"Tree::mut\_node","sink":"pub fn mut\_node\(\&mut self, index: u32\) \-\> \&mut Node\<T\> \(:70\) on 0\.9\.0 is safe and public and calls self\.store\.buffer\.get\_unchecked\_mut\(index as usize\) \(:72\) with no bounds check; 0\.10\.0 has no such public accessor \(src/key/tree\.rs:101 is pub\(super\)\)"\},\{"file":"src/store\.rs","function":"Store::new","sink":"let capacity = capacity\.max\(8\) \(:13\) is the only thing that keeps the reachable index range non\-zero: a Tree::new\(0, 1\) still gets an 8\-node buffer, and index 8 is the first out\-of\-bounds slot, not index 1"\}\]

**旧臂结果**：0\.9\.0读见证两profile均assume\(false\)/rc1；写见证debug为get\_unchecked\_mut前置条件违规加abort，release为len8/index8越界诊断/rc1，两类诊断保留。

**新臂结果**：0\.10\.0四个原负例编译rc1/E0432；修复臂不执行，属编译门。双臂仅构建控制通过；真实in\_bounds控制只在0\.9\.0，不能宣称双臂公共API语义一致。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=14（保持原口径，非统一每臂重复次数）；原回执：14\_cell\_matrix\_reproduced\_in\_a\_second\_log\_directory\_with\_per\_cell\_rc\_equality\_and\_per\_cell\_signature\_equality\_ctrl\_rc0\_all\_six\_build\_only\_legal\_control\_both\_arms\_both\_profiles\_real\_control\_in\_bounds\_rc0\_clean\_7\_on\_0\_9\_0\_both\_profiles\_ub\_old\_oob\_node\_rc1\_assume\_false\_both\_profiles\_ub\_old\_oob\_mut\_rc1\_precondition\_abort\_debug\_and\_indexing\_out\_of\_bounds\_release\_ub\_new\_all\_four\_rc1\_E0432\_both\_profiles\_derived\_cells\_zero

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default\-features = false on both arms; neither i\_tree release declares a \[features\] section, so the four probe packages differ only in the path\-dependency version and in which bins exist on which arm \(in\_bounds exists only on the 0\.9\.0 arm because the accessors it exercises are gone on 0\.10\.0\)；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API\-reachable out\-of\-bounds Node references on pinned x86\_64 default Stacked Borrows through two independent manifestations of the unchecked index in i\_tree 0\.9\.0 Tree::node / Tree::mut\_node, realized on the vulnerable arm in both profiles and both bins and rejected on the fixed arm in both profiles and both bins, plus a split control: a build\-only legal\_control on both arms \(0\.9\.0 and 0\.10\.0 share no public API, so nothing can be asserted across the pair\) and a real positive control, in\_bounds, on the vulnerable arm asserting that the same safe accessor returns value 7 from a proven in\-bounds index on both profiles, which is what makes the out\-of\-bounds runs a defect rather than a broken harness\. The record does NOT claim whole\-crate UB absence, does NOT claim the fix adds any validation \(0\.10\.0 removes the public accessors instead of bounds\-checking them, so the defect can be reopened by re\-exposing them\), and does NOT claim first\-fixed\-release status for any version other than 0\.10\.0

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-itree\-ub\-old/src/bin/oob\_node\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-037 iced\-x86

**身份**：MRG\-CRATES\-ICEDX86\-0001；crate：iced\-x86；仓库：[来源](https://github.com/icedland/iced)

**版本对**：1\.10\.3 → 1\.11\.0；原修复版本字段：1\.11\.0

**来源线索**：未记录

**修复定位**：fix\_commit=3c607a003e03b773108401d109167d1840487dce；fix\_commits=\["3c607a003e03b773108401d109167d1840487dce"\]

**快照与分类**：B20260922\-012；边界与整数溢出

**缺陷摘要**：iced\-x86 1\.10\.3的Decoder::new通过get\_unchecked\(len\)构造过界一后继引用，即使指针未解引用也触发UB，1\.11\.0修复后Miri语义验证通过

**根因链与修复**：触发：Decoder构造函数调用slice::get\_unchecked\(data\.len\(\)\)；错位：生成data\_ptr\_end形成越界的一后继引用；后果：即使该指针从未被解引用也触发未定义行为；修复：移除越界get\_unchecked构造逻辑

**unsafe与源位置**：未记录

**旧臂结果**：iced\-x86 1\.10\.3目标构造器越界引用UB，3轮Miri运行全部触发UB，原生语义3轮均正常

**新臂结果**：iced\-x86 1\.11\.0相同触发条件下Miri 3轮全部通过，原生语义3轮全部正常，Miri语义运行3轮全部正常

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：same default seed repeats only

**环境与profile**：toolchain=nightly\-2026\-01\-15；target=x86\_64\-unknown\-linux\-gnu；profile=release；MIRIFLAGS=\-Zmiri\-tree\-borrows；RUSTFLAGS=\-\-cap\-lints=warn；features=\["std","decoder"\]；default\_features=否；miri\_profile\_note=opt\-level ignored; other release settings still apply

**技术证据边界**：One constructor out\-of\-bounds reference root\. Published\-pair Miri differential and upstream patch verified\. Native semantic 3/3 both with opt0, fixed Miri semantic 3/3, old Miri semantics blocked by same target UB\. No successful direct\-release rootfix\-only, strict\-provenance or full\-feature\-code\-test safety claim; no new root counted for line\-462 diagnostic\.

**复现harness**：cases/MRG\-CRATES\-ICEDX86\-0001/harness\-iced\-x86\-1\.10\.3/tests/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：advisory与PR线索、unsafe与源位置、repair input是否已入包

### A\-038 imageproc

**身份**：MRG\-CRATES\-IMAGEPROC\-0001；crate：imageproc；仓库：[来源](https://github.com/image-rs/imageproc.git)

**版本对**：0\.26\.1 → 0\.26\.2；原修复版本字段：0\.26\.2

**来源线索**：source\_prs=\["[来源](https://github.com/image-rs/imageproc/pull/777)"\]

**修复定位**：fix\_commit=c481d6b23bac06fae4b802d0016d9f759de12e7c；fix\_commits=\["c481d6b23bac06fae4b802d0016d9f759de12e7c"\]；source\_prs=\["[来源](https://github.com/image-rs/imageproc/pull/777)"\]

**快照与分类**：B20260922\-009；边界与整数溢出

**缺陷摘要**：Kernel构造函数中u32类型宽高乘积溢出环绕为0，接受空内核切片，后续filter调用未校验get\_unchecked触发越界UB

**根因链与修复**：触发：传入65536\*65536的非法内核尺寸→错位：u32乘法溢出环绕为0，构造函数错误接受空切片→后果：后续filter调用get\_unchecked越界产生UB，修复将乘积转为u64校验，提前panic拒绝非法输入，3/3运行无UB

**unsafe与源位置**：未记录

**旧臂结果**：imageproc 0\.26\.1接受宽高65536的空数据输入，u32乘积环绕为0后调用Kernel::get\_unchecked，3轮Miri运行全部检测到越界未定义行为

**新臂结果**：imageproc 0\.26\.2修改Kernel::new使用u64做乘积校验，触发panic前不会执行unchecked获取，3轮Miri运行均观察到安全拒绝，无UB返回退出码0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：未记录完整工具链信息，空MIRIFLAGS，隔离采用unshare用户/网络命名空间，离线锁定构建使用校验和验证的发布归档与vendored依赖，禁止unsafe代码捕获 unwind  harness验证返回码

**技术证据边界**：12 default Stacked Borrows Miri runs with empty MIRIFLAGS \(two harness binaries x two endpoints x three repetitions\) under unshare user/net isolation and offline locked builds with checksum\-verified published archives and vendored dependencies\. Runtime differential: 0\.26\.1 accepts width=height=65536 with empty data because the u32 product wraps to zero, then imageproc::filter reaches Kernel::get\_unchecked and Miri reports invalid assume / out\-of\-bounds Undefined Behavior in 3/3 runs\. 0\.26\.2 changes Kernel::new to assert width as u64 \* height as u64 == data\.len\(\) as u64, panics before filter can reach the unchecked getter, and a forbid\(unsafe\_code\) catch\_unwind harness observes that documented safe rejection as rc0 with no UB in 3/3 runs\. Both endpoints also pass the legal 3x3 semantic filter control with rc0 and asserted output in 3/3 runs each\. Receipts: b199\-preparation\.json, b199\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B199\-gate\-lift\-confirmation\-receipt\.json, archive\-equivalence\.json\.

**复现harness**：batch\-20261119\-199/runtime/harness\-0\.26\.1/src/bin/negative\_overflow\_oob\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：unsafe与源位置、repair input是否已入包

### A\-039 jxl\-grid

**身份**：MRG\-CRATES\-JXLGRID\-0001；crate：jxl\-grid；仓库：[来源](https://github.com/tirr-c/jxl-oxide)

**版本对**：0\.6\.1 → 0\.6\.2；原修复版本字段：0\.6\.2

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0151"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0151.html)"\]

**修复定位**：fix\_commit=3986dadd3926a95656a642e74a0702d52f5c92e2

**快照与分类**：B20261014\-082；边界与整数溢出

**缺陷摘要**：MutableSubgrid::from\_buf接受宽度0且高度大于0的空切片后，get\_row/get\_row\_mut仅校验行号小于高度便对悬空指针做偏移1字节的加法，在0字节分配上触发越界指针算术UB，修复方案在指针算术前判断宽度为0时直接返回空切片

**根因链与修复**：传入宽度为0、高度大于0的非法参数初始化MutableSubgrid后，行号1传入get\_row/get\_row\_mut仅通过行号小于高度的校验，便对空分配的悬空指针执行偏移1字节的加法。该越界指针算术触发Miri Tree Borrows报告地址超出0字节分配范围的UB。修复逻辑先判断宽度为0直接返回空切片，完全避免非法指针算术执行。

**unsafe与源位置**：原始文本定位：src/mutable\_subgrid\.rs:170、src/mutable\_subgrid\.rs:223

**旧臂结果**：jxl\-grid 0\.6\.1版本在种子1、2、3的读/写路径下各自触发Miri Tree Borrows未定义行为

**新臂结果**：jxl\-grid 0\.6\.2版本已发布程序、精准修复版本与隔离端点在种子1、2、3的读/写路径下全部通过校验

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；repetition\_scope=Three Tree Borrows seeds for every endpoint and both row faces; one Miri and one native ordinary\-semantics job per endpoint; one native upstream job for published new\.

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=\-Zmiri\-tree\-borrows \-Zmiri\-preemption\-rate=0\.1 \-Zmiri\-seed=\<1\|2\|3\>；miri\_profile\_caveat=release retains overflow\-check/profile settings; Miri ignores opt\-level

**技术证据边界**：只零宽mutable行API，读写是同根两个表现；旧种子1/2/3均UB，发布新/精确根修复/隔离端点通过。SharedSubgrid、底边指针、面积溢出、AlignedGrid及组别名等复合根排除。

**复现harness**：batch\-20261014\-082/jxl\-grid\-v1/inputs/harnesses/old/src/entry\.rs

**保留治理字段**：人工复核状态=deferred per user instruction；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-040 jxl\-grid

**身份**：MRG\-CRATES\-JXLGRID\-0002；crate：jxl\-grid；仓库：[来源](https://github.com/tirr-c/jxl-oxide)

**版本对**：0\.6\.1 → 0\.6\.2（修复验证端点，不推断首个修复发布）；原修复版本字段：未记录

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0151"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0151.html)"\]

**修复定位**：fix\_commit=3986dadd3926a95656a642e74a0702d52f5c92e2

**快照与分类**：B20261015\-083；边界与整数溢出

**缺陷摘要**：MutableSubgrid::from\_buf与SharedSubgrid::from\_buf计算所需区域长度时采用绕回算术，当缓冲区仅1元素、参数取width=1、height=2、stride=usize::MAX时长度绕回为0，构造成功后访问会触发指针偏移超出isize的UB

**根因链与修复**：使用释放模式绕回算术计算stride\*\(height\-1\)\+width得到绕回后的零值所需长度，使带溢出的非法子网格构造通过校验。后续在坐标\(0,1\)处执行ptr\.add\(usize::MAX\)操作，生成的字节偏移超出isize可表示范围。上游改用checked\_mul和checked\_add计算所需长度，在子网格构造前触发panic拦截非法逻辑。

**unsafe与源位置**：old\_locations=\{"mutable":"src/mutable\_subgrid\.rs:121:18","shared":"src/shared\_subgrid\.rs:87:18"\}；old\_diagnostic=Miri Tree Borrows: overflowing pointer arithmetic: the total offset in bytes does not fit in an isize

**旧臂结果**：Miri Tree Borrows检测到溢出指针算术：总字节偏移超出isize可表示范围

**新臂结果**：修复验证端点0\.6\.2已记录；本清单未单独记录新臂逐次rc/诊断，写未记录。目标Miri24、消融12为整体作业计数，不能推出新臂24次rc0。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：目标Miri24、交叉消融12、语义Miri4/原生4、上游原生1，总45作业；种子1/2/3。均为整体数量，不推算每臂结果；加法溢出已触发，乘法独立触发未记录。

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；engine=Miri Tree Borrows；preemption\_rate=0\.1

**技术证据边界**：仅构造required\_len的加法溢出已触发；乘法溢出虽被同上游块防护但未单独触发。两源码端点统一采用0\.6\.2依赖闭包；初始并发日志/缓存错误不计UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=未记录

**本条缺失项**：修复版本字段、复现harness、api\_contract\_change、repair input是否已入包、新臂逐次rc与诊断

### A\-041 jxl\-grid

**身份**：MRG\-CRATES\-JXLGRID\-0003；crate：jxl\-grid；仓库：[来源](https://github.com/tirr-c/jxl-oxide)

**版本对**：0\.6\.1 → 0\.6\.2（修复验证端点，不推断首个修复发布）；原修复版本字段：未记录

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0151"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0151.html)"\]

**修复定位**：fix\_commit=3986dadd3926a95656a642e74a0702d52f5c92e2

**快照与分类**：B20261015\-084；边界与整数溢出

**缺陷摘要**：合法底边split产生零高度分区时，旧实现提前构造超出分配边界的指针，未解引用也触发UB。

**根因链与修复**：单字节合法分配width=1,height=1,stride=4，split\_vertical\(1\)产生零高度底区；旧实现提前计算ptr\.add\(4\)，未解引用也违反分配内指针算术边界。隔离补丁使用三处wrapping\_add改写，仅为evaluator边界适配，不冒充上游提交或新增panic校验。

**unsafe与源位置**：old\_locations=\{"mutable":"src/mutable\_subgrid\.rs:121:18","shared":"src/shared\_subgrid\.rs:87:18"\}；old\_diagnostic=Miri Tree Borrows: in\-bounds pointer arithmetic failed, offset 4 bytes from a one\-byte allocation

**旧臂结果**：Miri Tree Borrows检测到越界指针算术：从单字节分配起始处偏移4字节触发越界

**新臂结果**：修复验证端点0\.6\.2已记录；本清单未单独记录新臂逐次rc/诊断，写未记录。目标Miri36、消融24为整体作业计数，不能推测新臂panic或rc0。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：目标Miri36、交叉消融24、语义Miri4/原生4、上游原生1，总69作业；种子1/2/3。69含29复用v2\+40v3，未单列新臂逐次rc；196仪器步不是196断言。

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；engine=Miri Tree Borrows；preemption\_rate=0\.1

**技术证据边界**：仅零高度底边指针算术；三个wrapping\_add隔离改写为evaluator适配，不是上游精确修复；公共0\.6\.2依赖闭包用于两源码端点，不承诺历史旧依赖一致；196步不是196断言。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=未记录

**本条缺失项**：修复版本字段、复现harness、api\_contract\_change、repair input是否已入包、新臂逐次rc与诊断

### A\-042 lz4\_flex

**身份**：MRG\-CRATES\-LZ4FLEX\-0001；crate：lz4\_flex；仓库：[来源](https://github.com/pseitz/lz4_flex)

**版本对**：0\.12\.0 → 0\.12\.1；原修复版本字段：0\.12\.1

**来源线索**：advisory\_id=RUSTSEC\-2026\-0041；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0041.html)"\]

**修复定位**：原始修复来源：[来源](https://github.com/PSeitz/lz4_flex/commit/055502ee5d297ecd6bf448ac91c055c7f6df9b6d.patch)；包内补丁：\["cases/MRG\-CRATES\-LZ4FLEX\-0001/evidence/candidate\-fix\-1\.patch"\]

**快照与分类**：B20260923\-017；边界与整数溢出

**缺陷摘要**：lz4\_flex 0\.12\.0的安全公共解压API可返回含未初始化字节的Vec，读取该字节触发Miri检测的未初始化内存UB，0\.12\.1版本提前校验并拒绝非法偏移量修复该问题

**根因链与修复**：畸形零值或越界LZ4匹配偏移量触发旧版本解码器逻辑，绕过初始化校验直接执行匹配拷贝操作，导致从尚未初始化的输出缓冲区区域读取数据，暴露未初始化内存引发未定义行为，修复版本在校验阶段直接拒绝非法偏移量阻止危险拷贝

**unsafe与源位置**：implementation\_locus=lz4\_flex::block::decompress\_internal \(src/block/decompress\.rs unsafe impl, src/block/decompress\_safe\.rs safe impl\), shared match offset validation logic for all affected block decompress APIs

**旧臂结果**：lz4\_flex 0\.12\.0的安全公开解压API通过unsafe解码器返回包含未初始化字节的Vec，后续读取触发Miri未初始化内存UB，所有对应场景运行均返回rc1

**新臂结果**：lz4\_flex 0\.12\.1对异常输入直接返回OffsetZero或OffsetOutOfBounds错误，所有Miri运行均干净无UB返回rc0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：默认Stacked Borrows Miri，空MIRIFLAGS，用户/网络隔离离线锁定构建

**技术证据边界**：24 default Stacked Borrows Miri runs with empty MIRIFLAGS and 12 isolated offline locked builds\. Through the safe public lz4\_flex::block::decompress API, unsafe\-decode 0\.12\.0 returns a Vec containing uninitialized bytes for complete malformed zero\-offset and OOB blocks; a subsequent safe byte read triggers Miri uninitialized\-memory UB 3/3 for each scenario \(6/6 old unsafe runs, rc1\)\. Published 0\.12\.1 rejects the same inputs with OffsetZero or OffsetOutOfBounds in 6/6 clean Miri runs\. The safe\-decode feature has an old contaminated\-success vs new clean\-reject logic differential but no Miri UB and is not folded into the soundness claim\. Receipts: technical\-evidence\-post\-verification\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B172\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261116\-172/runtime/unsafe\-decode\-0\.12\.0/src/bin/hot\_zero\_offset\_complete\_vec\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-043 ms3d

**身份**：MRG\-CRATES\-MS3D\-0001；crate：ms3d；仓库：[来源](https://github.com/andrewhickman/ms3d)

**版本对**：0\.1\.2 → 0\.1\.3；原修复版本字段：0\.1\.3

**来源线索**：来源=\["[来源](https://github.com/andrewhickman/ms3d/issues/1)"\]

**修复定位**：fix\_commit=599313b39c249ee89144c69eb09da0f56d579922；fix\_commits=\["599313b39c249ee89144c69eb09da0f56d579922"\]

**快照与分类**：B20260923\-021；边界与整数溢出

**缺陷摘要**：ms3d 0\.1\.2的IoReader::read在Vec逻辑长度为0时调用get\_unchecked\_mut获取超出合法初始化范围的切片，引发未定义行为，0\.1\.3通过resize零初始化缓冲区修复该问题

**根因链与修复**：触发：IoReader::read调用Vec::reserve预留指定容量但未更新Vec逻辑长度；错位：直接调用get\_unchecked\_mut\(\.\.len\)获取可变切片覆盖未初始化容量；后果：read\_exact写入未初始化内存触发未定义行为；修复：改用resize\(len,0\)初始化缓冲区后使用普通可变切片

**unsafe与源位置**：implementation\_locus=ms3d 0\.1\.2 src/read\.rs IoReader::\<io::Read\>::Read::read

**旧臂结果**：旧版本0\.1\.2中IoReader::read调用get\_unchecked\_mut时在未初始化容量上生成可变切片，默认Stacked Borrows Miri在3次安全公开API负向运行中全部报告该位置未定义行为

**新臂结果**：修复后版本0\.1\.3使用resize\(len,0\)初始化缓冲区，同见证运行返回正常EOF错误，退出码0，无未定义行为，Model::from\_bytes的SliceReader路径在新旧版本共6次运行中全部干净通过，退出码0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：默认Stacked Borrows Miri检查，空MIRIFLAGS配置，用户/网络非共享隔离环境，离线校验归档构建，通过校验门控crates\.io下载20个依赖闭包，其余未记录

**技术证据边界**：12 default Stacked Borrows Miri runs with empty MIRIFLAGS \(two harness binaries x two endpoints x three repetitions\) under unshare user/net isolation and offline locked builds with checksum\-verified published archives and a 20\-crate vendored closure acquired through checksum\-gated crates\.io downloads in a separate non\-execution phase\. Runtime differential: 0\.1\.2 IoReader::read calls Vec::reserve then get\_unchecked\_mut\(\.\.len\) while the Vec logical len is zero, forming a mutable slice over uninitialized capacity; default Stacked Borrows Miri reports the get\_unchecked\_mut precondition Undefined Behavior at src/read\.rs:22 in 3/3 safe public\-API negative runs driven through Model::from\_reader\. 0\.1\.3 uses resize\(len, 0\) to initialize the buffer and an ordinary mutable slice, so the same witness returns a normal EOF error with rc0 and no UB in 3/3 runs\. The safe Model::from\_bytes SliceReader path is clean rc0 on both versions in 6/6 runs\. Receipts: b206\-preparation\.json, b206\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B206\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261119\-206/runtime/harness\-0\.1\.2/src/bin/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-044 partial\_sort

**身份**：MRG\-CRATES\-PARTIALSORT\-0001；crate：partial\_sort；仓库：[来源](https://github.com/sundy-li/partial_sort)

**版本对**：0\.1\.2 → 0\.2\.0；原修复版本字段：0\.2\.0

**来源线索**：advisory\_id=RUSTSEC\-2023\-0016；advisory\_aliases=\["GHSA\-5x36\-7567\-3cw6"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2023-0016.html)"\]

**修复定位**：upstream\_patch\_commit=fe2a5e7632c1270cee9f98f4908e739c996e3ff3

**快照与分类**：B20261007\-072；边界与整数溢出

**缺陷摘要**：release模式下调试断言被移除，安全传入的超大last参数直接进入get\_unchecked，违反其下标在界内的前置契约，触发未定义行为

**根因链与修复**：原root\_cause\_summary：未记录；原ub\_category\.mechanism：debug\_assert\!\(last \<= v\.len\(\)\) is omitted with debug assertions disabled; safe oversized last reaches get\_unchecked with an invalid index\.；修复概述：采用release仍生效的边界检查。

**unsafe与源位置**：target\_files=\["src/lib\.rs"\]

**旧臂结果**：0\.1\.2 release下超大last违反get\_unchecked前置条件，Miri报告assume\(false\)，不是已观测原生越界加载。

**新臂结果**：根修复与0\.2\.0在TB/SB下目标/合法路径通过。B071的34目标Miri中3旧UB、31通过是全矩阵；不写为31个新臂专属通过。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：计数回执：\{"B071\_target\_Miri\_runs":34,"B071\_Miri\_passes":31,"B071\_native\_legal\_semantic\_runs":9,"B071\_fresh\_entry\_Miri\_runs":6,"combined\_B070\_B071\_native\_passes":12,"native\_invalid\_runs":0,"Miri\_checks\_disabled":false\}

**环境与profile**：Miri\_checks\_disabled=否

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：cases/MRG\-CRATES\-PARTIALSORT\-0001/evidence/neutral\-trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change、原root\_cause\_summary

### A\-045 rustdx

**身份**：MRG\-CRATES\-RUSTDX\-0001；crate：rustdx；仓库：[来源](https://github.com/zjp-CN/rustdx)

**版本对**：0\.4\.3 → 0\.4\.4；原修复版本字段：0\.4\.4

**来源线索**：未记录

**修复定位**：upstream\_commit=927d874cdf06b92d4801895c03dbdfd96bb3cc89

**快照与分类**：B20261006\-066；边界与整数溢出

**缺陷摘要**：into\_arr2在接收长度不足的1字节输入切片时，通过安全API暴露出要求2字节可 dereference 的未校验切片，触发Miri检出的指针可访问性违规UB

**根因链与修复**：原root\_cause\_summary：未记录；原ub\_category\.mechanism：A safe call with a 1\-byte slice at pos 0 forms an unchecked 2\-byte slice, violating reference validity\.；修复概述：对应根修复及发布端点通过；详细修复顺序未记录。

**unsafe与源位置**：target\_files=\["src/bytes\_helper\.rs"\]

**旧臂结果**：旧版本存在明确未定义行为观测

**新臂结果**：修复版本根修复通过TB与SB校验

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：计数回执：\{"B065\_actual\_target\_Miri\_runs":16,"B065\_native\_legal\_runs":3,"B066\_fresh\_entry\_Miri\_runs":6,"B066\_full\_harness\_compile\_runs":6,"cumulative\_rustdx\_target\_Miri\_runs":22,"cumulative\_rustdx\_native\_legal\_runs":3,"native\_negative\_runs":0,"Miri\_checks\_disabled":false\}

**环境与profile**：rustflags=未记录；profile=release；Miri\_checks\_disabled=否

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：cases/MRG\-CRATES\-RUSTDX\-0001/evidence/neutral\-trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：advisory与PR线索、api\_contract\_change、原root\_cause\_summary

### A\-046 simple\-slab

**身份**：MRG\-CRATES\-SIMPLESLAB\-0001；crate：simple\-slab；仓库：[来源](https://github.com/nathansizemore/simple-slab)

**版本对**：0\.3\.2 → 0\.3\.3；原修复版本字段：0\.3\.3

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0039","CVE\-2020\-35892","CVE\-2020\-35893","GHSA\-438g\-fx34\-4h9m","GHSA\-hqc8\-j86x\-2764"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0039)"\]；fix\_pr=[来源](https://github.com/nathansizemore/simple-slab/issues/2)

**修复定位**：fix\_pr=[来源](https://github.com/nathansizemore/simple-slab/issues/2)

**快照与分类**：B20261125\-248；边界与整数溢出

**缺陷摘要**：Slab 0\.3\.2的index\(\)无边界检查触发安全API后的越界读，remove\(\)存在off\-by\-one无效地址读，0\.3\.3新增边界断言并修正尾指针偏移量修复该问题

**根因链与修复**：触发：安全代码传入超出范围的索引调用Slab::index，或正常调用Slab::remove。错位：index未校验index \< self\.len直接偏移指针解引用，remove按self\.len偏移得到分配末端外指针执行ptr::read。修复：0\.3\.3新增index边界断言，将remove尾指针偏移修正为self\.len \- 1。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"Slab::index \(Index impl\)","sink":"unsafe \{ \&\(\*\(self\.mem\.offset\(index as isize\)\)\) \} with no bounds check","vulnerable\_line":163\},\{"file":"src/lib\.rs","function":"Slab::remove","sink":"last\_elem\_ptr = self\.mem\.offset\(self\.len as isize\); ptr::read\(last\_elem\_ptr\) one\-past\-end","vulnerable\_line":93\}\]

**旧臂结果**：v0\.3\.2版本在debug与release双模式下，越界索引读取触发未定义行为返回rc1，remove操作存在差一错误触发未定义行为返回rc1

**新臂结果**：v0\.3\.3版本下越界索引访问触发安全panic返回rc101，remove操作全场景合法执行返回rc0，无未定义行为

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=12（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\.3\.2\_oob\_index\_rc1\_both\_profiles\_and\_remove\_offbyone\_rc1\_both\_profiles\_fixed\_0\.3\.3\_oob\_index\_rc101\_safe\_panic\_both\_profiles\_and\_remove\_rc0\_both\_profiles\_legal\_control\_rc0\_both\_arms\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；features=crate default features; harness path\-dependency, no extra features enabled；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API out\-of\-bounds Index read and off\-by\-one remove read triggers plus an in\-bounds legal control on pinned x86\_64 default Stacked Borrows across debug and release; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-slab\-old/src/bin/oob\_index\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-047 slab

**身份**：MRG\-CRATES\-SLAB\-0001；crate：slab；仓库：[来源](https://github.com/tokio-rs/slab)

**版本对**：0\.4\.10 → 0\.4\.11；原修复版本字段：0\.4\.11

**来源线索**：alias\_ids=\["RUSTSEC\-2025\-0047","CVE\-2025\-55159","GHSA\-qx2v\-8332\-m4fv"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0047)"\]；fix\_pr=[来源](https://github.com/tokio-rs/slab/pull/152)

**修复定位**：fix\_commit=fcdece2a616a23f79c9b9ad3fec3740abc6ad017；fix\_pr=[来源](https://github.com/tokio-rs/slab/pull/152)

**快照与分类**：B20260921\-003；边界与整数溢出

**缺陷摘要**：Slab 0\.4\.10的get\_disjoint\_mut将入参key与容量比较而非长度，生成指向未初始化Entry的可变引用，读取未初始化内存触发UB，0\.4\.11修复该问题返回越界错误

**根因链与修复**：触发：传入大于已初始化长度但小于容量的key调用Slab::get\_disjoint\_mut。错位：边界校验误将key与Vec::capacity比较，偏移出指向未初始化Entry的可变引用。后果：读取未初始化内存触发未定义行为，修复改为与Vec::len比较越界直接返回IndexOutOfBounds。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"Slab::get\_disjoint\_mut","sink":"match unsafe \{ \&mut \*entries\_ptr\.add\(key\) \}","vulnerable\_line":836\}\]

**旧臂结果**：slab 0\.4\.10版本PoC执行触发未初始化内存读取的未定义行为，退出码为1

**新臂结果**：slab 0\.4\.11版本PoC执行无上述未定义行为，退出码为0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_exit\_1\_fixed\_exit\_0

**环境与profile**：rustc=1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；miri=rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；cargo=1\.94\.0\-nightly \(6d1bd93c4 2026\-01\-10\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=\-Zmiri\-tree\-borrows；features=default for harness; upstream tests resolved with crate default dev\-dependencies；seed=Miri default \(no explicit \-Zmiri\-seed\); repeated deterministic execution, not multi\-seed coverage

**技术证据边界**：given PoC and pinned Tree Borrows configuration only; not whole\-crate UB absence

**复现harness**：cases/MRG\-CRATES\-SLAB\-0001/harness\-slab\-0\.4\.10/tests/regression\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-048 smallbitvec

**身份**：MRG\-CRATES\-SMALLBITVEC\-0001；crate：smallbitvec；仓库：[来源](https://github.com/servo/smallbitvec)

**版本对**：2\.6\.0 → 2\.6\.1（修复验证端点，不推断首个修复发布）；原修复版本字段：未记录

**来源线索**：alias\_ids=\["GHSA\-97wc\-2hqc\-cjgr","CVE\-2026\-44983"\]；advisory\_urls=\["[来源](https://github.com/servo/smallbitvec/security/advisories/GHSA-97wc-2hqc-cjgr)"\]

**修复定位**：fix\_commit=5d195c909130a732a8b9520d129af36446711a6a

**快照与分类**：B20261017\-091；边界与整数溢出

**缺陷摘要**：SmallBitVec未检查容量舍入加法导致包装溢出，创建长度为0的后备缓冲区后，安全的set函数索引0访问空缓冲区触发未定义行为

**根因链与修复**：未检查的容量舍入加法发生整数包装溢出，生成大小为0的堆存储缓冲区，随后安全调用set函数对空缓冲区执行越界的unchecked索引访问。修复时在buffer\_len处增加checked\_add容量防护。

**unsafe与源位置**：root\_location\_old=src/lib\.rs:201 buffer\_len; observed unchecked access at342:18；old\_diagnostic=error: Undefined Behavior: indexing out of bounds: the len is 0 but the index is 0; src/lib\.rs:342:18

**旧臂结果**：检测到数组索引越界，数组长度为0却访问索引0，触发未定义行为

**新臂结果**：Miri运行通过，捕获预期的容量溢出panic并完成运行标记

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：validation\_job\_counts=\{"old\_target\_UB\_miri":6,"fixed\_new\_target\_miri":12,"legal\_miri":59,"legal\_native":3,"old\_fix\_upstream\_compile\_only":2,"new\_upstream\_native":1\}；seeds=\[1,2,3\]；negative\_control\_scope=Invalid parameters rejected rc64 before namespace/Cargo; separate from83 selected jobs\.；legal\_coverage=\{"endpoints":3,"engines":\["TB","SB"\],"shapes\_per\_endpoint\_engine":17,"large\_shape\_check\_ids":\[0,1,2,3,4,5,6,7,8,9\],"phase\_union\_verified":true,"native\_full\_oracle\_unchanged":true\}

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；rustc=1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；target=x86\_64\-unknown\-linux\-gnu；profile=release；MIRIFLAGS=\-Zmiri\-seed=N \-Zmiri\-preemption\-rate=0\.1; plus \-Zmiri\-tree\-borrows forTB；RUSTFLAGS=\-\-cap\-lints=warn；miri\_optimization\_note=Miri ignores opt\-level; remaining release profile settings apply；borrow\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：修复版本字段、复现harness、api\_contract\_change

### A\-049 smallvec

**身份**：MRG\-CRATES\-SMALLVEC\-0001；crate：smallvec；仓库：[来源](https://github.com/servo/rust-smallvec)

**版本对**：1\.6\.0 → 1\.6\.1；原修复版本字段：1\.6\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2021\-0003","CVE\-2021\-25900","GHSA\-43w2\-9j62\-hq99"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2021-0003)","[来源](https://github.com/servo/rust-smallvec/issues/252)"\]；fix\_pr=[来源](https://github.com/servo/rust-smallvec/pull/254)

**修复定位**：fix\_commit=9998ba0694a6b51aa6604748b00b6a98f0a0039e；fix\_pr=[来源](https://github.com/servo/rust-smallvec/pull/254)

**快照与分类**：B20260921\-003；边界与整数溢出

**缺陷摘要**：SmallVec 1\.6\.0的insert\_many在迭代器产出元素超出size\_hint下界时触发堆越界写，UB在Tree Borrows模型下稳定复现，1\.6\.1通过修正元素插入逻辑完成修复

**根因链与修复**：触发：传入产出元素数超出size\_hint下界的迭代器调用SmallVec::insert\_many。错位：临时置长度为0后仅调用reserve\(1\)，预留空间不足。后果：迭代器后续元素写入已分配边界外的堆内存触发堆缓冲区溢出，修复恢复长度后通过普通insert处理超出提示的元素。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"SmallVec::insert\_many","sink":"ptr::write\(cur, element\)","vulnerable\_lines":\[1032,1044,1054\]\}\]

**旧臂结果**：smallvec 1\.6\.0版本PoC执行触发越界内存访问的未定义行为，退出码为1

**新臂结果**：smallvec 1\.6\.1版本PoC执行无上述未定义行为，退出码为0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_exit\_1\_fixed\_exit\_0

**环境与profile**：rustc=1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；miri=rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；cargo=1\.94\.0\-nightly \(6d1bd93c4 2026\-01\-10\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=\-Zmiri\-tree\-borrows；features=default for harness; upstream tests resolved with crate default dev\-dependencies；seed=Miri default \(no explicit \-Zmiri\-seed\); repeated deterministic execution, not multi\-seed coverage

**技术证据边界**：given PoC and pinned Tree Borrows configuration only; not whole\-crate UB absence

**复现harness**：cases/MRG\-CRATES\-SMALLVEC\-0001/harness\-smallvec\-1\.6\.0/tests/regression\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-050 stack

**身份**：MRG\-CRATES\-STACK\-0001；crate：stack；仓库：[来源](https://github.com/arcnmx/stack-rs)

**版本对**：0\.3\.0 → 0\.3\.1；原修复版本字段：0\.3\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0042","CVE\-2020\-35895","GHSA\-h45v\-vgvp\-3h5v"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0042)","[来源](https://github.com/arcnmx/stack-rs/issues/4)"\]

**修复定位**：fix\_commit=784769e34532a0ec08569a74d4f8ef0f8de028d4

**快照与分类**：B20261125\-248；边界与整数溢出

**缺陷摘要**：stack 0\.3\.0版本的ArrayVec::insert缺少index上界校验，传入大于len的index会触发指针越界偏移写出界数据，0\.3\.1版本新增assert\!\(index \<= len\)修复该问题。

**根因链与修复**：Vulnerable 0\.3\.0版本中，调用ArrayVec::insert时未校验传入的index是否不大于容器当前长度len。未校验的超大index直接传入裸指针偏移操作，导致指针偏移超出分配边界。最终触发Miri检测到的解释器UB，后续0\.3\.1版本新增断言在偏移前拦截非法index完成修复。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/vector\.rs","function":"Vector::insert \(ArrayVec::insert delegates to it\)","sink":"let ptr = self\.as\_mut\_ptr\(\)\.uoffset\(index\); \(line 55\) offsets the data pointer by the caller\-supplied index with no index \<= len check, so any index past len leaves the allocation; the following write\(ptr, element\) \(line 57\) then writes out of bounds","vulnerable\_line":55\},\{"file":"src/util\.rs","function":"PointerExt::uoffset for \*mut T","sink":"self\.offset\(off as isize\) \(line 15\) performs the raw pointer offset that Miri rejects as out\-of\-bounds pointer arithmetic; it inherits the unvalidated offset computed at vector\.rs:55","vulnerable\_line":15\}\]

**旧臂结果**：vulnerable版本0\.3\.0双profile下执行越界插入触发解释器UB，返回rc1，观察到越界指针算术访问分配尾后12字节的非法偏移，合法边界插入测试双版本双profile均返回rc0

**新臂结果**：fixed版本0\.3\.1双profile下执行相同越界插入操作被断言拦截，返回rc0，程序打印insert\(8\) rejected=true，插入后长度保持3，无UB触发

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\_3\_0\_oob\_insert\_rc1\_interpreter\_UB\_both\_profiles\_fixed\_0\_3\_1\_rc0\_debug\_and\_release\_with\_insert\_rejected\_and\_len\_unchanged\_legal\_control\_in\_bounds\_insert\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=stack declares only an empty unstable feature on both versions, which the harness does not enable; the four harness packages differ only in the stack path dependency version \(0\.3\.0 vs 0\.3\.1\) and the bin \(legal\_control vs oob\_insert\), with old/new bin sources byte\-identical within each arm；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API\-reachable out\-of\-bounds write on pinned x86\_64 default Stacked Borrows, realized on the vulnerable arm in both profiles and blocked on the fixed arm by assert\!\(index \<= len\), plus an in\-bounds insert legal control on both versions; the record does not claim whole\-crate UB absence and does not prove first\-fixed\-release status for any version other than 0\.3\.1

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-st\-ub\-old/src/bin/oob\_insert\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-051 surrealkv

**身份**：MRG\-CRATES\-SURREALKV\-0001；crate：surrealkv；仓库：[来源](https://github.com/surrealdb/surrealkv)

**版本对**：1\.0\.0 → 1\.1\.0；原修复版本字段：1\.1\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0452","GHSA\-9fm9\-c4h4\-8g93"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0452)"\]；fix\_pr=[来源](https://github.com/surrealdb/surrealkv/pull/497)

**修复定位**：fix\_pr=[来源](https://github.com/surrealdb/surrealkv/pull/497)

**快照与分类**：B20261125\-248；边界与整数溢出

**缺陷摘要**：surrealkv中safe构造器InternalKeyRef::from\_encoded仅靠release模式下失效的debug\_assert校验长度，短切片触发usize下溢，导致unsafe指针偏移越界产生UB，1\.1\.0版修复后返回合法零值

**根因链与修复**：触发：release模式下传入长度不足8的短字节切片给safe的InternalKeyRef::from\_encoded，debug\_assert校验被编译移除。错位：访问器计算encoded\.len\(\)\-8触发usize下溢，传递给read\_u64\_be的偏移量溢出isize。后果：unsafe原始指针执行越界加载产生指针算术溢出UB；修复将所有减法替换为saturating\_sub，使用带边界检查的slice::get兜底，返回合法零值无UB。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"read\_u64\_be","sink":"unsafe \{ u64::from\_be\_bytes\(*\(buffer\.as\_ptr\(\)\.add\(offset\) as *const \[u8; 8\]\)\) \} with no bounds check","vulnerable\_line":857\},\{"file":"src/lib\.rs","function":"InternalKey::trailer\_from\_encoded","sink":"let n = encoded\.len\(\) \- 8 \(release usize underflow on short key\)","vulnerable\_line":971\},\{"file":"src/lib\.rs","function":"InternalKeyRef::from\_encoded","sink":"debug\_assert\!\(encoded\.len\(\) \>= 8\) compiled out in release","vulnerable\_line":1058\}\]

**旧臂结果**：1\.0\.0短key见证debug为断言安全panic/rc101，release为usize下溢后的指针算术UB/rc1；合法key两profile rc0。

**新臂结果**：1\.1\.0已测release同短key返回合法零值，rc0，无UB；采用saturating\_sub与checked slice::get，不将零值说成未定义行为，也不推测新臂debug结果。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=6（保持原口径，非统一每臂重复次数）；原回执：old\_legal\_debug\_rc0\_old\_legal\_release\_rc0\_old\_oob\_debug\_rc101\_debug\_assert\_panic\_old\_oob\_release\_rc1\_ub\_new\_legal\_release\_rc0\_new\_oob\_release\_rc0\_zero\_ub

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；features=crate default features; harness path\-dependency, no extra features enabled；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API release\-mode short\-key trigger plus legal\-control on pinned x86\_64 default Stacked Borrows; zstd native closure present but never called on this path; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-skvald\-old/src/bin/oob\_short\_key\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-052 transpose

**身份**：MRG\-CRATES\-TRANSPOSE\-0001；crate：transpose；仓库：[来源](http://github.com/ejmahler/transpose)

**版本对**：0\.2\.2 → 0\.2\.3；原修复版本字段：0\.2\.3

**来源线索**：alias\_ids=\["RUSTSEC\-2023\-0080","CVE\-2023\-53156","GHSA\-5gmm\-6m36\-r7jh"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2023-0080)"\]

**修复定位**：未记录

**快照与分类**：B20261125\-248；边界与整数溢出

**缺陷摘要**：transpose长度校验守卫使用原生乘法，大尺寸参数下整数环绕绕过长相等检查，通过get\_unchecked触发越界写，0\.2\.3改用checked\_mul修复转为安全panic

**根因链与修复**：用户传入巨大的宽高参数触发校验处的整数乘法环绕模2^64，让原本不成立的长度相等判定意外通过。随后transpose\_small等例程调用get\_unchecked、get\_unchecked\_mut执行分配外的越界访问。修复使用checked\_mul替换原生乘法，将可利用的溢出转为安全panic。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/out\_of\_place\.rs","function":"transpose\_small","sink":"output\.get\_unchecked\_mut\(output\_index\) / input\.get\_unchecked\(input\_index\)","vulnerable\_line":23\},\{"file":"src/out\_of\_place\.rs","function":"transpose","sink":"assert\_eq\!\(input\_width\*input\_height, input\.len\(\)\) overflowable guard","vulnerable\_line":231\}\]

**旧臂结果**：release模式下wrap相乘溢出后get\_unchecked触发assume\(false\)未定义行为，进程退出码1；debug模式下溢出提前安全panic，退出码101

**新臂结果**：所有模式下均触发安全panic，退出码101，无未定义行为

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_release\_exit\_1\_UB\_debug\_exit\_101\_safe\_panic\_fixed\_both\_profiles\_exit\_101\_safe\_panic\_zero\_ub

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；features=crate default features; harness path\-dependency, no extra features enabled；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API release\-mode overflow trigger plus legal 3x3 control on pinned x86\_64 default Stacked Borrows; debug overflow panics before unsafe code; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-transpose\-old/src/bin/overflow\_oob\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：修复定位、repair input是否已入包

### A\-053 xmas\-elf

**身份**：MRG\-CRATES\-XMASELF\-0001；crate：xmas\-elf；仓库：[来源](https://github.com/nrc/xmas-elf)

**版本对**：0\.9\.1 → 0\.10\.0；原修复版本字段：0\.10\.0

**来源线索**：advisory\_id=RUSTSEC\-2025\-0018；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0018.html)"\]

**修复定位**：fix\_commit=57685c35512a57269086314a42a70441af4ef451；fix\_commits=\["57685c35512a57269086314a42a70441af4ef451"\]

**快照与分类**：B20260923\-017；边界与整数溢出

**缺陷摘要**：畸形ELF哈希表令访问逻辑对照输入控制计数而非真实ELF节边界校验索引，触发越界读取，漏洞版本0\.9\.1，修复版0\.10\.0，在SB和TB模型下均验证OOB问题存在

**根因链与修复**：触发：解析畸形恶意构造的ELF数据；错位：HashTable::get\_bucket/get\_chain仅将索引与输入控制的bucket\_count/chain\_count比对，未关联真实ELF节边界校验；后果：读取操作越出底层ELF节字节切片范围；修复：补丁补全双文件边界校验逻辑，强制基于ELF节真实大小做索引合法性检查，安全拒止畸形输入

**unsafe与源位置**：implementation\_locus=xmas\-elf src/hash\.rs HashTable::get\_bucket\(\), HashTable::get\_chain\(\), src/sections\.rs HashTable construction path

**旧臂结果**：xmas\-elf 0\.9\.1旧版本桶链分配在默认SB和TB模式下均触发越界访问UB，TB模式下3次重复均复现该问题

**新臂结果**：xmas\-elf 0\.10\.0新版本在TB模式下4个线束的语义/安全矩阵全部通过，合法拒绝异常输入；但在默认SB模式下别名场景仍存在UB，全库Miri未全部通过

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；repetition\_scope=Tree Borrows four target harnesses per endpoint, same seed=0; not multi\-seed

**环境与profile**：toolchain=nightly\-2026\-09\-09\-x86\_64\-unknown\-linux\-gnu；profile=release；primary\_MIRIFLAGS=\-Zmiri\-disable\-isolation \-Zmiri\-seed=0 \-Zmiri\-tree\-borrows；secondary\_MIRIFLAGS=\-Zmiri\-disable\-isolation \-Zmiri\-seed=0；default\_features=是；leak\_checking\_disabled=否

**技术证据边界**：旧bucket/chain OOB在SB及TB三次重复支持；目标修复拒绝畸形输入。合法chain读取在SB所有端点仍有别名UB，TB四harness矩阵通过；全库Miri未通过。MIRIFLAGS含disable\-isolation，不能写Miri默认隔离。

**复现harness**：endpoints/old/tests/b098\_hash\_bucket\_oob\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-054 xxhash\-rust

**身份**：MRG\-CRATES\-XXHASH\-RUST\-0001；crate：xxhash\-rust；仓库：[来源](https://github.com/DoumanAsh/xxhash-rust)

**版本对**：0\.8\.15 → 0\.8\.16（修复验证端点，不推断首个修复发布）；原修复版本字段：未记录

**来源线索**：alias\_ids=\["GHSA\-6g2r\-675j\-hx59"\]；advisory\_urls=\["[来源](https://github.com/DoumanAsh/xxhash-rust/security/advisories/GHSA-6g2r-675j-hx59)"\]

**修复定位**：fix\_commit=200cadb1a442c7f6cd9747e7d4297379b6b74200

**快照与分类**：B20261018\-092；边界与整数溢出

**缺陷摘要**：xxh3库的两个安全哈希函数在release模式下缺失自定义密钥最小长度校验，传入过短密钥切片后触发无效对齐引用构造，产生未定义行为。

**根因链与修复**：两个安全哈希函数未在release模式下执行自定义密钥的最小长度校验，传入过短密钥切片后流入get\_aligned\_chunk\_ref函数，构造出超出密钥分配边界的无效不可空引用。修复时在入口处增加密钥长度断言防护。

**unsafe与源位置**：root\_location\_old=src/xxh3\.rs:744 and1517 public APIs; observed UB src/utils\.rs:10:9；old\_diagnostic=Undefined Behavior: pointer not dereferenceable: pointer must be dereferenceable for 4 bytes \.\.\. allocation of size0; package src/utils\.rs:10:9; get\_aligned\_chunk\_ref::\<\[u8; 4\]\>

**旧臂结果**：访问大小为0的分配区时指针未按要求实现4字节可解引用，触发未定义行为

**新臂结果**：Miri返回rc0，完成预期断言panic载荷校验与36项无效密钥检查

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：validation\_job\_counts=\{"old\_target\_UB\_miri":12,"fixed\_new\_target\_miri":24,"legal\_miri":30,"legal\_native":3,"upstream\_size\_native":3\}；seeds=\[1,2,3\]；legal\_coverage=\{"reference":"system C xxHash0\.8\.1, separately implemented relative to Rust, not algorithm\-family independence","reference\_library\_sha256":"f2ee17e5e928cd4a30d19657ecc4c30b64660371178d9bdf7d0a4ea1d680b24e","vectors\_per\_endpoint\_engine":99,"distinct\_input\_lengths":33,"secret\_lengths":\[136,192,257\],"group\_count":5,"disjoint\_vector\_id\_union":"0\.\.98","each\_vector\_checks":\["64\-bit hash","128\-bit hash","input unchanged","secret unchanged"\],"fixture\_sha256":"65c9bbe9fd4c190485c55d8976e0a7605caf3294ed1948975230cfb44ff2c16d"\}

**环境与profile**：toolchain=nightly\-2026\-01\-15\-x86\_64\-unknown\-linux\-gnu；rustc=1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；target=x86\_64\-unknown\-linux\-gnu；profile=release；MIRIFLAGS=\-Zmiri\-seed=N \-Zmiri\-preemption\-rate=0\.1; TB adds \-Zmiri\-tree\-borrows；RUSTFLAGS=\-\-cap\-lints=warn；miri\_optimization\_note=opt\-level ignored, remaining profile settings apply；borrow\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：修复版本字段、复现harness、api\_contract\_change

---

## 生命周期与借用别名

引用有效期、守卫关联与别名权限，编译拒绝和运行修复分别记录。

### A\-055 anyhow

**身份**：MRG\-CRATES\-ANYHOW\-0001；crate：anyhow；仓库：[来源](https://github.com/dtolnay/anyhow)

**版本对**：1\.0\.102 → 1\.0\.103；原修复版本字段：1\.0\.103

**来源线索**：advisory\_id=RUSTSEC\-2026\-0190；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0190.html)"\]；fix\_pr=[来源](https://github.com/dtolnay/anyhow/pull/452)

**修复定位**：fix\_commit=6e8c000690151cba99305092024535905b2be162；fix\_pr=[来源](https://github.com/dtolnay/anyhow/pull/452)

**快照与分类**：B20260923\-020；生命周期与借用别名

**缺陷摘要**：anyhow库1\.0\.102版本中Error经context调用后执行downcast\_mut，通过共享借用链创建可变引用，违反Rust别名规则引发未定义行为，1\.0\.103版本修复该问题

**根因链与修复**：触发：调用Error::context对Error对象进行包装后调用downcast\_mut；错位：通过共享引用派生的指针直接被重新标记为可变权限，未重建独占访问；后果：违反Stacked Borrows与Tree Borrows别名规则触发未定义行为，修复后该别名违规路径被阻断

**unsafe与源位置**：implementation\_locus=anyhow::error::\<impl anyhow::Error\> downcast\_mut related pointer extraction paths in src/error\.rs for ContextError\-wrapped values \(lines 819\-860 of affected releases\)

**旧臂结果**：anyhow 1\.0\.102在Tree Borrows下3/3触发Frozen子写入UB，Stacked Borrows下3/3触发SharedReadOnly转Unique重标记UB

**新臂结果**：anyhow 1\.0\.103单根修复版本在两个借用模型下各3/3全部通过，相同触发场景无UB

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；repetition\_scope=Same PoC three times for each endpoint and borrow model; fixed\-nightly default Miri seed only, not multi\-seed coverage\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；miri=0\.1\.0 \(86a49fd71f 2026\-01\-14\)；target=x86\_64\-unknown\-linux\-gnu；profile=debug；RUSTFLAGS=\-A dangerous\_implicit\_autorefs \-A invalid\_reference\_casting；features=default; no third\-party runtime dependencies

**技术证据边界**：One downcast\_mut provenance/aliasing root across context\-wrapped errors\. Tree Borrows and Stacked Borrows report different diagnostics for the same unsafe reference chain; semantic mutation/drop assertions and read\-only behavior are independently tested\.

**复现harness**：cases/MRG\-CRATES\-ANYHOW\-0001/validation/isolated/harnesses/anyhow\-old/src/bin/trigger\_downcast\_mut\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=是

**本条缺失项**：无

### A\-056 arc\-swap

**身份**：MRG\-CRATES\-ARCSWAP\-0001；crate：arc\-swap；仓库：[来源](https://github.com/vorner/arc-swap)

**版本对**：1\.0\.0 → 1\.1\.0；原修复版本字段：1\.1\.0

**来源线索**：fix\_pr=[来源](https://github.com/vorner/arc-swap/commit/baff7e899fc95fa68a8f426fec00cf889b8ffe36)；source\_prs=\["[来源](https://github.com/vorner/arc-swap/issues/45)"\]

**修复定位**：fix\_commit=baff7e899fc95fa68a8f426fec00cf889b8ffe36；fix\_commits=\["baff7e899fc95fa68a8f426fec00cf889b8ffe36"\]；fix\_pr=[来源](https://github.com/vorner/arc-swap/commit/baff7e899fc95fa68a8f426fec00cf889b8ffe36)；source\_prs=\["[来源](https://github.com/vorner/arc-swap/issues/45)"\]

**快照与分类**：B20260922\-011；生命周期与借用别名

**缺陷摘要**：arcswap的MapGuard缓存指向Access守卫内部的指针，当安全Access实现如Constant被移动后指针失效，旧版本会触发悬空已释放指针访问

**根因链与修复**：触发端：安全代码在Map::load缓存投影指针后移动Access守卫。错位端：缓存指针未随守卫移动同步更新指向地址。后果端：旧版本解引用缓存指针时访问已释放的栈存储，修复后该中性触发用例全部通过。

**unsafe与源位置**：原始定位状态：locally\_validated\_cached\_dangling\_projection\_pointer\_in\_access\_MapGuard\_deref；精确行号未记录

**旧臂结果**：arc\-swap 1\.0\.0版本触发悬垂释放指针访问UB，3次测试全部触发Miri告警，对应位置为access\.rs第240行，根因为Map::load缓存投影指针后移动Access守卫

**新臂结果**：arc\-swap 1\.1\.0版本相同触发场景下3次测试全部通过，官方49项测试全部通过，仅应用根修复补丁的版本也可全部通过触发用例

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：default\-seed repeats only; auxiliary default SB and debug TB show same direction

**环境与profile**：toolchain=nightly\-2026\-01\-15；target=x86\_64\-unknown\-linux\-gnu；profile=release；MIRIFLAGS=\-Zmiri\-tree\-borrows；features=未记录；miri\_profile\_note=Miri ignores opt\-level; release controls assertions/overflow settings, not optimized machine\-code testing

**技术证据边界**：Safe code moves an Access guard after Map::load caches a projection pointer; old 1\.0\.0 dereferences a freed stack allocation at access\.rs:240\. Official code tests 51/51 on 1\.0\.0 and 49/49 on 1\.1\.0, with 9 large stress tests ignored by upstream each; doctests 35/35 each\. Root\-cause commit applies cleanly and rootfix\-only passes the same trigger/semantic suite\. No whole\-crate safety claim\.

**复现harness**：cases/MRG\-CRATES\-ARCSWAP\-0001/harness\-arc\-swap\-1\.0\.0/tests/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=未记录

**本条缺失项**：api\_contract\_change、repair input是否已入包

### A\-057 av\-data

**身份**：MRG\-CRATES\-AVDATA\-0001；crate：av\-data；仓库：未记录

**版本对**：0\.2\.2 → 0\.3\.0；原修复版本字段：0\.3\.0

**来源线索**：来源=\["[来源](https://github.com/rust-av/rust-av/pull/137)","[来源](https://github.com/rust-av/rust-av/pull/137.patch)"\]

**修复定位**：fix\_commit=b6edd59e9b1f9e52791ef06e6e63cce97b8f5f32；fix\_commits=\["b6edd59e9b1f9e52791ef06e6e63cce97b8f5f32"\]

**快照与分类**：B20260924\-024；生命周期与借用别名

**缺陷摘要**：safe Frame::copy\_from\_raw\_parts 0\.2\.2接收未校验原始指针调用slice::from\_raw\_parts，安全调用方可传入空指针触发UB，0\.3\.0移除该入口替换为仅接收安全引用的copy\_from\_slice

**根因链与修复**：安全API直接接收未校验的调用方原始指针；内部未验证指针合法性便调用slice::from\_raw\_parts；安全传入空指针触发未定义行为，修复后删除原始指针入口改用安全引用接口，非法调用编译时报错

**unsafe与源位置**：implementation\_locus=\["src/frame\.rs::Frame::copy\_from\_raw\_parts","src/frame\.rs::FrameBuffer","src/frame\.rs::Frame"\]；target\_files=\["src/frame\.rs"\]

**旧臂结果**：0\.2\.2版本下3次运行均触发safe公共API copy\_from\_raw\_parts空指针UB

**新臂结果**：0\.3\.0版本移除原始指针方法，违规触发路径出现E0599编译拒绝，合法copy\_from\_slice路径运行结果为rc0，全部干净；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：空MIRIFLAGS，启用默认Stacked Borrows，unshare用户/网络隔离离线锁定构建，经校验和验证的发布归档与15个vendored crate闭包，无外部构建修改

**技术证据边界**：9 default Stacked Borrows Miri runs with empty MIRIFLAGS \(three harness binaries across two endpoints x three repetitions\) plus one compile\-time rejection record, under unshare user/net isolation and offline locked builds with checksum\-verified published archives and two 15\-crate vendored closures \(the two 0\.3\.0 harnesses share one byte\-identical closure\) acquired through checksum\-gated crates\.io downloads in a separate non\-execution phase\. Runtime differential: 0\.2\.2 safe Frame::copy\_from\_raw\_parts builds slice::from\_raw\_parts from an unchecked caller pointer; a forbid\(unsafe\_code\) client passing null triggers Undefined Behavior at src/frame\.rs:393 in 3/3 runs\. 0\.3\.0 removes the raw\-pointer method and provides copy\_from\_slice over safe references, so the trigger fails to compile \(E0599\) and the safe\-slice legal path is clean rc0 in 3/3; the 0\.2\.2 valid\-pointer legal control is clean rc0 in 3/3\. Receipts: b211\-preparation\.json, b211\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B211\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261119\-211/runtime/harness\-0\.2\.2/src/bin/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：repository、api\_contract\_change

### A\-058 crossbeam\-epoch

**身份**：MRG\-CRATES\-CROSSBEAMEPOCH\-0002；crate：crossbeam\-epoch；仓库：[来源](https://github.com/crossbeam-rs/crossbeam)

**版本对**：0\.9\.19 → 0\.9\.20；原修复版本字段：0\.9\.20

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0204"\]；advisory\_urls=\["[来源](https://github.com/crossbeam-rs/crossbeam/pull/1276)","[来源](https://rustsec.org/advisories/RUSTSEC-2026-0204)"\]；fix\_pr=[来源](https://github.com/crossbeam-rs/crossbeam/pull/1276)

**修复定位**：fix\_commit=2d5276a0901b48465682096dd52221bf819634ef；fix\_pr=[来源](https://github.com/crossbeam-rs/crossbeam/pull/1276)

**快照与分类**：B20261022\-100；生命周期与借用别名

**缺陷摘要**：crossbeam\-epoch 0\.9\.19的Atomic\<T\>与Shared\<T\>的fmt::Pointer实现构造了指向无出处悬空指针的无效引用，在Tree Borrows与Stacked Borrows下均检出UB，0\.9\.20官方补丁移除不当解引用后验证通过

**根因链与修复**：触发：Atomic和Shared的fmt::Pointer格式化逻辑尝试将合法悬空原始指针直接转成\&Rust引用。错位：构造出没有任何有效出处的悬空引用，违反引用有效性契约。后果：Miri直接检出无效引用构造UB，官方补丁移除该不安全解引用逻辑后缺陷修复

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/atomic\.rs","lines":\[204,948,1673\],"version":"0\.9\.19"\}\]；source\_locator\_hints=\[\{"file":"src/atomic\.rs","old\_atomic\_call\_line":948,"old\_shared\_call\_line":1673,"old\_sink\_line":204,"traits":"fmt::Pointer"\}\]

**旧臂结果**：0\.9\.19的Atomic/Shared两个见证合计12次目标UB，覆盖TB、SB及种子0/1/2；不是每个见证各12次。

**新臂结果**：最小修复12次通过，发布0\.9\.20端点12次通过；计数均为各端点两个见证的合计。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：\{"minimum\_fix\_pass":12,"models":\["tree\_borrows","stacked\_borrows"\],"new\_pass":12,"old\_target\_ub":12,"seeds":\[0,1,2\],"witness\_tests":\["b100\_atomic\_dangling\_pointer\_format","b100\_shared\_dangling\_pointer\_format"\]\}

**环境与profile**：toolchain=nightly\-2026\-09\-09；target=x86\_64\-unknown\-linux\-gnu

**技术证据边界**：Atomic\<T\> and Shared\<T\> fmt::Pointer constructs a reference to a permitted dangling raw pointer on 0\.9\.19; official release\-branch production patch removes dereference\. Both are one root, not two cases\.

**复现harness**：B100\-evaluator/evaluator\-v3/tests/b100\_atomic\_dangling\_pointer\_format\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-059 dashmap

**身份**：MRG\-CRATES\-DASHMAP\-0001；crate：dashmap；仓库：[来源](https://github.com/xacrimon/dashmap)

**版本对**：5\.0\.0 → 5\.1\.0；原修复版本字段：5\.1\.0

**来源线索**：source\_prs=\["[来源](https://github.com/xacrimon/dashmap/pull/180)"\]

**修复定位**：fix\_commits=\["fbb6ffb1d70ae520889062728476d7d607c9309e","45c7a3ca716b40b5444d308e0c1b0a7433a0648a","f01fc7580bac624fcccc0c7ce475631899022002","2f488a06643cbcea7a6b572f313b273bc6b0dabf","1f3709632dccdfd49cbcb152a2f81b95c0b1a3e6"\]；source\_prs=\["[来源](https://github.com/xacrimon/dashmap/pull/180)"\]

**快照与分类**：B20260922\-009；生命周期与借用别名

**缺陷摘要**：dashmap 5\.0\.0的Ref系列访问器返回生命周期绑定到映射的引用，允许安全代码在守卫丢弃后持有悬空引用触发UAF，5\.1\.0收紧生命周期使逃逸程序编译报错E0515

**根因链与修复**：触发：dashmap 5\.0\.0中Ref/RefMut/RefMulti的value方法返回绑定到映射生命周期的引用，脱离本地守卫的作用域约束；错位：安全代码可在守卫丢弃后继续持有该引用，随后对映射执行施压操作触发内部重分配；后果：原有引用变为悬空引用，触发使用后释放未定义行为；修复：5\.1\.0收紧访问器返回生命周期以借用守卫，内部仅存储原始指针，使逃逸程序编译拒绝

**unsafe与源位置**：未记录

**旧臂结果**：dashmap 5\.0\.0下8/8发生悬垂引用释放后使用未定义行为

**新臂结果**：5\.1\.0原逃逸程序六次编译拒绝E0515；修复臂不执行，属编译门。合法守卫范围控制每端点四次Miri rc0。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）

**环境与profile**：默认Stacked Borrows Miri，空MIRIFLAGS，通过cargo miri run \-\-offline在unshare用户/网络隔离下运行，无工具链特殊profile，未启用额外增强检查

**技术证据边界**：16 default Stacked Borrows Miri runs with empty MIRIFLAGS under unshare user/net isolation via cargo miri run \-\-offline, plus 6 build\-stage E0515 compile\-rejection checks that do not execute\. The two endpoint closures are pure Rust \(15 external packages for 5\.0\.0, 12 for 5\.1\.0 after the upstream parking\_lot 0\.12 upgrade\), contain no \-sys/cc/ring package, no build\.rs and zero foreign\-function/ABI errors across all Miri logs\. windows\-link is a Windows target\-only dependency and is not compiled on the Linux Miri path\. Every dashmap production file is byte\-identical to the checksum\-verified fresh archive; the two external harness source files are byte\-identical across endpoints and both forbid unsafe code with zero unsafe keywords\. Receipts: b226\-preparation\.json, b226\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B226\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261122\-226/runtime/b226\-harness/probe\-c5000/src/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：unsafe与源位置、repair input是否已入包

### A\-060 error\-stack

**身份**：MRG\-CRATES\-ERRORSTACK\-0001；crate：error\-stack；仓库：[来源](https://github.com/hashintel/hash)

**版本对**：0\.7\.1 → 0\.8\.0；原修复版本字段：0\.8\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0198"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0198)","[来源](https://github.com/hashintel/hash/pull/8946)","[来源](https://github.com/hashintel/hash/issues/8945)"\]；fix\_pr=[来源](https://github.com/hashintel/hash/pull/8946)

**修复定位**：fix\_pr=[来源](https://github.com/hashintel/hash/pull/8946)

**快照与分类**：B20261125\-248；生命周期与借用别名

**缺陷摘要**：error\-stack 0\.7\.1的Report::frames\_mut返回的迭代器Item生命周期绑定报告而非迭代器，安全代码可构造别名\&mut触发UB，0\.8\.0替换为闭包访问器并删除FramesMut类型修复问题

**根因链与修复**：error\-stack 0\.7\.1中FramesMut迭代器声明Item为\&'r mut Frame，生命周期独立于迭代器本身。安全代码可同时持有迭代器 yielded的子帧\&mut，再通过父帧的sources\_mut获取指向同一帧的第二个\&mut，触发别名可变引用UB。0\.8\.0将frames\_mut改为接收访问闭包的API，遍历栈保存在调用内部，禁止引用超出调用生命周期。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/iter\.rs","function":"FramesMut::next","sink":"let frame: *mut Frame = frame; then self\.stack\.push\(\(*frame\)\.sources\_mut\(\)\.iter\_mut\(\)\); then Some\(\&mut \*frame\) \(:135\-145 in 0\.7\.1\)\. The raw pointer is the only reason the borrow checker accepts returning a \&'r mut while also retaining a \&mut to the same frame in the stack\. Deleted in 0\.8\.0, where iter\.rs has no unsafe block"\},\{"file":"src/iter\.rs","function":"FramesMut / impl Iterator for FramesMut","sink":"pub struct FramesMut\<'r\> \(:118\) and type Item = \&'r mut Frame; \(:131\) \- the item type is where the unsound lifetime is declared\. The type is removed in 0\.8\.0"\},\{"file":"src/report\.rs","function":"Report::frames\_mut","sink":"pub fn frames\_mut\(\&mut self\) \-\> FramesMut\<'\_\> in 0\.7\.1 hands out the iterator; 0\.8\.0 replaces it with pub fn frames\_mut\(\&mut self, mut visitor: impl FnMut\(\&mut Frame\) \-\> ControlFlow\<\(\)\>\) \-\> ControlFlow\<\(\)\> and keeps the traversal stack inside the call"\},\{"file":"src/frame/mod\.rs","function":"Frame::sources\_mut","sink":"the second half of the aliasing: it returns \&mut \[Frame\] for a frame's sources, which for the parent frame contains the very frame the iterator yielded\. It stays public in 0\.8\.0, but a visitor cannot call it on a frame it is currently holding"\}\]

**旧臂结果**：0\.7\.1三个主见证双profile合计六个别名UB/rc1；12clean单元是两臂合计，不归旧臂独占。

**新臂结果**：0\.8\.0相同六程序E0061/E0599，编译rc1；修复臂不执行，属编译门。共享帧控制另行通过；mutable API为破坏性变更。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=24（保持原口径，非统一每臂重复次数）；原回执：24\_cell\_matrix\_reproduced\_in\_a\_second\_log\_directory\_with\_per\_cell\_kind\_equality\_per\_cell\_rc\_equality\_per\_cell\_diagnostic\_family\_equality\_and\_per\_cell\_counter\_equality\_twelve\_clean\_cells\_rc0\_six\_vulnerable\_arm\_defect\_cells\_rc1\_interpreter\_UB\_none\_compile\_gate\_on\_the\_old\_arm\_six\_fixed\_arm\_defect\_cells\_rc1\_compile\_gate\_none\_panic\_derived\_cells\_zero

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=0\.1\.0 \(adcb3d3b4c 2025\-07\-31\) on rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default features only, identical on both arms: std, backtrace\. Every normal dependency \(anyhow, eyre, futures\-core, pin\-project\-lite, serde\_core, spin, tracing, tracing\-error\) is optional and stays off, so the resolved package set is error\-stack plus rustc\_version, semver and anyhow as build dependencies\. The dependency endpoint returns 24 rows on both arms with an identical normal\-dependency set, so the comparison is like for like\.；seed=Miri default \(no explicit \-Zmiri\-seed\); one deterministic configuration per cell

**技术证据边界**：frames\_mut迭代器给出能超出调用范围的可变引用；0\.8\.0换visitor并删除FramesMut，属破坏性API变更。合法共享控制与按次释放借用的mutable派生使用另有支持，不声称所有mutable路径都坏或上游全套已执行。

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-es7/src/bin/defect\_attach\_parent\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-061 futures\-task

**身份**：MRG\-CRATES\-FUTURESTASK\-0001；crate：futures\-task；仓库：[来源](https://github.com/rust-lang/futures-rs)

**版本对**：0\.3\.5 → 0\.3\.6；原修复版本字段：0\.3\.6

**来源线索**：advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0060.html)"\]；fix\_pr=[来源](https://github.com/rust-lang/futures-rs/pull/2206)；source\_prs=\["[来源](https://github.com/rust-lang/futures-rs/pull/2206)"\]

**修复定位**：fix\_commit=543687d6c85f39338a283d72614ea96a7fc81881；fix\_commits=\["543687d6c85f39338a283d72614ea96a7fc81881"\]；fix\_pr=[来源](https://github.com/rust-lang/futures-rs/pull/2206)；source\_prs=\["[来源](https://github.com/rust-lang/futures-rs/pull/2206)"\]

**快照与分类**：B20260922\-009；生命周期与借用别名

**缺陷摘要**：futures\_task::waker构造器缺少对wakeable对象的'static生命周期约束，允许Waker在引用目标被释放后保留引用，唤醒时触发释放后使用的未定义行为

**根因链与修复**：非'static ArcWake值被传入waker构造器生成Waker，引用所属对象提前被释放后Waker仍持有悬垂引用，后续调用wake时读取已释放内存触发使用后释放，修复为添加强'static生命周期约束在编译期拦截非法传入

**unsafe与源位置**：unsafe\_locations=\["vendor/futures\-task\-0\.3\.5/src/waker\.rs:25\-27 constructs Waker from RawWaker after the constructor accepts a non\-static W"\]

**旧臂结果**：futures\-task 0\.3\.5下3轮Tree Borrows Miri复现释放后使用未定义行为退出码1，4个语义控制每轮3轮全为退出码0

**新臂结果**：futures\-task 0\.3\.6下3轮Miri语义控制全部退出码0，非静态arc wake触发编译拒绝E0521，退出码101；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：tree\_borrows\_miri\_vulnerable\_uaf\_exit1\_repeated3; semantic\_4\_controls\_exit0\_3\_rounds\_each\_on\_both\_releases; fixed\_0\.3\.6\_compile\_negative\_E0521\_repeated3

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=\-Zmiri\-tree\-borrows

**技术证据边界**：One source\-supported root cause, not a claim of whole\-crate safety or first affected/fixed version\.

**复现harness**：batch\-20261108\-155/cases/MRG\-CRATES\-FUTURESTASK\-0001/harness\-futures\-task\-vulnerable\-0\.3\.5/tests/regression\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=否

**本条缺失项**：无

### A\-062 intaglio

**身份**：MRG\-CRATES\-INTAGLIO\-0001；crate：intaglio；仓库：[来源](https://github.com/artichoke/intaglio)

**版本对**：1\.8\.0 → 1\.9\.1；原修复版本字段：1\.9\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2023\-0048","GHSA\-gch5\-hwqf\-mxhp"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2023-0048)","[来源](https://github.com/artichoke/intaglio/pull/236)"\]；fix\_pr=[来源](https://github.com/artichoke/intaglio/pull/236)

**修复定位**：fix\_pr=[来源](https://github.com/artichoke/intaglio/pull/236)

**快照与分类**：B20261125\-248；生命周期与借用别名

**缺陷摘要**：intaglio 1\.8\.0 SymbolTable::intern在将拥有所有权的缓冲区移入条目向量前，提前取出派生引用作为哈希表键，移动操作重标记分配栈使键失效，安全API可触发UB，1\.9\.1重排操作顺序修复。

**根因链与修复**：触发：SymbolTable::intern先调用as\_static\_slice取出派生自Owned缓冲区的'static引用作为哈希映射键插入，随后执行self\.vec\.push移动Owned值。错位：移动操作触发Stacked Borrows的Unique重标记，弹出已插入映射键对应的SharedReadOnly借用。后果：后续通过安全API查表或重入同名intern、运行crate内debug断言都会触发未定义行为。修复：将入向量操作移到引用生成之前，同时改用PinBox以原始指针存储内容，后续移动成为无类型拷贝不破坏借用合法性。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/str\.rs","function":"SymbolTable::intern","sink":"let slice = unsafe \{ name\.as\_static\_slice\(\) \}; \(:648\) is inserted into the map \(:650\) one statement before self\.vec\.push\(name\) \(:651\) moves the same Interned, which retags the boxed allocation and pops the borrow the key depends on\. 1\.9\.1 pushes first \(:741\-746\), reserves map capacity, re\-reads vec\.last\(\)\.unwrap\_unchecked\(\) and only then takes the reference; the same reordering is applied in bytes\.rs, cstr\.rs, osstr\.rs and path\.rs"\},\{"file":"src/internal\.rs","function":"Slice::as\_static\_slice / PinBox","sink":"Slice::as\_static\_slice derives a 'static reference out of the Box\<T\> payload \(:277\-282\); the pre\-fix owner moves then invalidate it\. 1\.9\.1 replaces the owning payload with a raw\-pointer PinBox so moves are untyped copies, which is the second half of the fix"\}\]

**旧臂结果**：1\.8\.0两个主见证双profile均SharedReadOnly retag UB；辅助owned\_intern\_only为debug rc1、release rc0。不要把八个旧单元全部称UB。

**新臂结果**：1\.9\.1八个新臂单元rc0；两臂合法控制四单元合计rc0，主根是移动前后生成引用的顺序。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=16（保持原口径，非统一每臂重复次数）；原回执：16\_cell\_matrix\_reproduced\_in\_a\_second\_log\_directory\_with\_per\_cell\_rc\_equality\_and\_per\_cell\_signature\_equality\_legal\_control\_rc0\_all\_four\_on\_both\_arms\_and\_both\_profiles\_ub\_old\_intern\_lookup\_and\_intern\_reintern\_rc1\_retag\_SharedReadOnly\_in\_crate\_intern\_on\_both\_profiles\_owned\_intern\_only\_rc1\_debug\_rc0\_release\_all\_eight\_new\_cells\_rc0\_clean\_derived\_cells\_zero

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default features on both arms \(bytes, cstr, osstr, path\); neither release adds a feature gate around intern；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API\-reachable Stacked Borrows validity violation on pinned x86\_64 default Stacked Borrows through two independent manifestations of the pre\-fix ordering in intaglio 1\.8\.0 SymbolTable::intern \(contents lookup after intern, and re\-intern of identical contents\), realized on the vulnerable arm in both profiles and absent on the fixed 1\.9\.1 arm in both profiles, plus an in\-family control: legal\_control interns borrowed static contents only, so no buffer moves and it must stay clean on both arms and both profiles, proving the differential is the move\-retag ordering and not a broken harness\. The record does NOT claim whole\-crate UB absence, does NOT claim the defect produces a wrong symbol value \(it is a validity violation, not a value confusion\), does NOT claim the fix adds validation \(1\.9\.1 reorders the operations and stores a raw pointer instead\), and does NOT claim first\-fixed\-release status for 1\.9\.1 since the advisory names 1\.9\.0, which is yanked\.

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-in\-old/src/bin/intern\_lookup\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-063 lru

**身份**：MRG\-CRATES\-LRU\-0001；crate：lru；仓库：[来源](https://github.com/jeromefroe/lru-rs.git)

**版本对**：0\.7\.0 → 0\.7\.1；原修复版本字段：0\.7\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2021\-0130"\]；advisory\_urls=\["[来源](https://github.com/jeromefroe/lru-rs/issues/120)","[来源](https://github.com/jeromefroe/lru-rs/pull/121)","[来源](https://rustsec.org/advisories/RUSTSEC-2021-0130)"\]；fix\_pr=[来源](https://github.com/jeromefroe/lru-rs/pull/121)

**修复定位**：fix\_pr=[来源](https://github.com/jeromefroe/lru-rs/pull/121)

**快照与分类**：B20260921\-003；生命周期与借用别名

**缺陷摘要**：lru 0\.7\.0中Iter/IterMut生命周期未绑定至自身，弹出缓存条目后已借出的可变值仍可访问造成悬垂引用，0\.7\.1收紧生命周期编译拦截该缺陷

**根因链与修复**：触发：迭代时执行缓存弹出操作，已生成的迭代器生命周期未与缓存实例绑定。错位：弹出操作使侵入式条目失效后，之前借出的可变/共享引用未被生命周期规则拦截。后果：产生已释放分配的悬垂指针读UAF，修复通过收紧迭代器返回值的生命周期绑定在编译期拦截逃逸。

**unsafe与源位置**：unsafe\_locations=\["vendor/lru\-0\.7\.0/src/lib\.rs:703 pub fn iter\<'a\>\(\&'\_ self\) \-\> Iter\<'a, K, V\> decouples the iterator lifetime from \&self","vendor/lru\-0\.7\.0/src/lib\.rs:738 pub fn iter\_mut\<'a\>\(\&'\_ mut self\) \-\> IterMut\<'a, K, V\> decouples the iterator lifetime from \&mut self","vendor/lru\-0\.7\.1/src/lib\.rs:703 pub fn iter\(\&self\) \-\> Iter\<'\_, K, V\> binds the iterator lifetime to \&self","vendor/lru\-0\.7\.1/src/lib\.rs:738 pub fn iter\_mut\(\&mut self\) \-\> IterMut\<'\_, K, V\> binds the iterator lifetime to \&mut self","both releases src/lib\.rs Iter/IterMut store raw pointers to intrusive LruEntry nodes and pop\(\) calls ptr::drop\_in\_place before deallocating the node; the 0\.7\.1 repair changes lifetime binding, not node management"\]；source\_locator\_hints=\[\{"file":"src/lib\.rs","module":"iterators"\}\]

**旧臂结果**：0\.7\.0共享与可变引用逃逸检查均编译rc0；旧臂独立Miri逃逸回归三次rc1，诊断为分配已释放、指针悬垂。

**新臂结果**：0\.7\.1共享逃逸E0502、可变逃逸E0499，各三次编译rc101；修复臂不执行，属编译门。合法迭代和作用域语义控制另行通过。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds x 6 compile\-only cargo check projects = 18 invocations: all nine vulnerable\-release checks exit0; fixed shared\-escape exits101 with exactly one E0502 three times; fixed mutable\-escape exits101 with exactly one E0499 three times; legal iteration exits0 on both releases three times\. Formal scoped Miri: 2 releases x 3 rounds semantic controls = 6 invocations and 30 interpreter test executions, all rc0 with 5 passed each; vulnerable\-only escape regression x 3 rounds all rc1 with 'alloc\.\.\. has been freed, so this pointer is dangling' after pop\.

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=\-Zmiri\-disable\-stacked\-borrows for scoped interpreter controls only; strict Tree Borrows and default Stacked Borrows are incompatible with lru's raw\-pointer intrusive list on ordinary safe paths, and this deviation is recorded in miri\-runs/miri\-summary\.json and miri\-probes/model\-probe\-summary\.json\. Strict provenance remains enabled and leak detection remains at Miri default; no permissive\-provenance or ignore\-leaks flag is used\.

**技术证据边界**：仅覆盖lru 0\.7\.0/0\.7\.1版本迭代器生命周期编译差分、作用域Miri语义控制及漏洞版UAF回归，普通安全路径因原始指针侵入链表与默认/树借用模型不兼容，非全crate无UB验证

**复现harness**：batch\-20261110\-160/cases/MRG\-CRATES\-LRU\-0001/harness/compile\_iter\_shared\_escape\_vulnerable/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=否

**本条缺失项**：无

### A\-064 nano\_arena

**身份**：MRG\-CRATES\-NANOARENA\-0001；crate：nano\_arena；仓库：[来源](https://github.com/bennetthardwick/nano-arena)

**版本对**：0\.5\.1 → 0\.5\.2；原修复版本字段：0\.5\.2

**来源线索**：未记录

**修复定位**：fix\_commit=6b83f9d0708337a9f8b709c1624a8587021ceba2；fix\_commits=\["6b83f9d0708337a9f8b709c1624a8587021ceba2"\]

**快照与分类**：B20260922\-013；生命周期与借用别名

**缺陷摘要**：nano\_arena 0\.5\.1的split\_at多次调用Borrow::borrow，允许非幂等安全Borrow返回不同索引生成同一元素双可变引用，0\.5\.2修复该问题

**根因链与修复**：Arena拆分逻辑针对同一逻辑索引两次调用Borrow::borrow；若安全Borrow实现非幂等返回不同索引，会生成指向同一元素的两个可变引用；触发可变别名UB，0\.5\.2重构修复该重复调用问题

**unsafe与源位置**：未记录

**旧臂结果**：nano\_arena 0\.5\.1在release配置下，tree borrows模式3/3触发目标别名UB，stacked borrows模式1/1触发UB，debug模式tree borrows下1/1触发UB

**新臂结果**：nano\_arena 0\.5\.2相同触发场景在所有配置下均通过，release tree borrows下普通语义3/3全部通过

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；repetition\_scope=same default Miri seed; not multi\-seed coverage

**环境与profile**：main\_miri\_flags=\-Zmiri\-tree\-borrows；primary\_profile=release；toolchain=\{"channel":"nightly\-2026\-01\-15","target":"x86\_64\-unknown\-linux\-gnu","rustc":"rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)","cargo":"cargo 1\.94\.0\-nightly \(6d1bd93c4 2026\-01\-10\)","miri":"miri 0\.1\.0 \(86a49fd71f 2026\-01\-14\)"\}

**技术证据边界**：One repeated\-Borrow mutable\-aliasing root, including nested old split surface; no extra root, no first affected version or whole\-crate safety claim\.

**复现harness**：cases/MRG\-CRATES\-NANOARENA\-0001/harness\-nano\_arena\-0\.5\.1/tests/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：advisory与PR线索、unsafe与源位置、repair input是否已入包

### A\-065 nanorand

**身份**：MRG\-CRATES\-NANORAND\-0001；crate：nanorand；仓库：[来源](https://github.com/Absolucy/nanorand-rs)

**版本对**：0\.6\.0 → 0\.6\.1；原修复版本字段：0\.6\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2021\-0114","CVE\-2021\-45705","GHSA\-p6gj\-gpc8\-f8xw","GHSA\-r57r\-j98g\-587f"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2021-0114)","[来源](https://github.com/Absolucy/nanorand-rs/issues/28)","[来源](https://crates.io/api/v1/crates/nanorand)"\]；fix\_pr=[来源](https://github.com/Absolucy/nanorand-rs/issues/28)

**修复定位**：fix\_pr=[来源](https://github.com/Absolucy/nanorand-rs/issues/28)

**快照与分类**：B20261125\-248；生命周期与借用别名

**缺陷摘要**：nanorand 0\.6\.0的tls\_rand为调用方返回多个TlsWyRand句柄，基于同一线程局部UnsafeCell制造别名\&mut引用触发UB，0\.6\.1移除Deref实现改用RefCell修复

**根因链与修复**：nanorand 0\.6\.0将线程局部随机生成器包装为Rc\<UnsafeCell\<WyRand\>\>，每次tls\_rand返回克隆的Rc句柄。错误的SAFETY注释仅以Send/Sync不存在作为安全依据，未限制单线程内句柄数量，通过Deref/DerefMut直接从共享UnsafeCell创建别名\&和\&mut引用。该行为导致安全代码中出现多个同时存活的可变引用，触发别名未定义行为，0\.6\.1删除Deref相关实现改用RefCell进行运行时借用检查，修复别名问题。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/tls\.rs","function":"impl DerefMut for TlsWyRand::deref\_mut","sink":"unsafe \{ \&mut *\(*self\.0\)\.get\(\) \} \(:29 in 0\.6\.0\) \- one of two places that turn the shared cell into a reference\. The SAFETY comment above it \(:26\-27\) argues only from Send/Sync absence and thread\-locality, which bounds the thread count but not the handle count\. Deleted in 0\.6\.1\."\},\{"file":"src/tls\.rs","function":"impl Deref for TlsWyRand::deref","sink":"unsafe \{ \&\*self\.0\.get\(\) \} \(:21 in 0\.6\.0\) under the same SAFETY comment \(:18\-19\)\. This is the shared\-reference half of the defect: a \&WyRand obtained here stays live while another handle takes \&mut to the identical object\. Deleted in 0\.6\.1\."\},\{"file":"src/tls\.rs","function":"thread\_local\!\.WYRAND and pub fn tls\_rng","sink":"static WYRAND: Rc\<UnsafeCell\<WyRand\>\> = Rc::new\(UnsafeCell::new\(WyRand::new\(\)\)\) \(:8\-10\) and WYRAND\.with\(\|tls\| TlsWyRand\(tls\.clone\(\)\)\) \(:50\) \- the Rc clone is what makes the cell reachable from arbitrarily many handles in one scope\. 0\.6\.1 keeps the same thread\_local shape but swaps the cell to Rc\<RefCell\<WyRand\>\> \(:4\-6\)\."\}\]

**旧臂结果**：nanorand 0\.6\.0版本下6个测试单元格运行时触发UB，rc1退出，涉及SharedReadWrite、SharedReadOnly类违规，对应违规位置为不同文件的重借用代码行，指向失效的早期重标签操作

**新臂结果**：0\.6\.1相同六主单元E0614/编译rc1；修复臂不执行，属编译门。两臂合法控制合计12clean，完整矩阵24格；不推测控制含捕获panic。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：24格二次复现，逐格kind、rc、span及clean计数器一致：旧六UB、新六编译门、两臂12clean；不是新臂12clean，更不推测六控制为捕获panic。

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=0\.1\.0 \(adcb3d3b4c 2025\-07\-31\) on rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default features only, identical on both arms: std, tls, wyrand, pcg64, chacha\. tls itself resolves to \[std, wyrand\]\. getrandom \(features rdrand, js\) and zeroize \(features zeroize\_derive\) are declared optional on both arms and are never enabled, so no entropy backend is compiled in and no rely on OS randomness is needed under Miri\.；seed=Miri default \(no explicit \-Zmiri\-seed\); one deterministic configuration per cell

**技术证据边界**：safe\-API\-reachable aliased\-mutable\-reference UB on pinned x86\_64 under default Stacked Borrows, realized on the vulnerable 0\.6\.0 arm in both debug and release, plus a compile gate on the fixed 0\.6\.1 arm for the same byte\-identical programs\. It is not a claim that 0\.6\.1 is sound, not a claim that the aliasing pattern is impossible elsewhere in the crate, not a performance measurement, and not a run of any upstream test suite\.

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-nr\-old/src/bin/defect\_mut\_mut\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-066 ouroboros

**身份**：MRG\-CRATES\-OUROBOROS\-0001；crate：ouroboros；仓库：[来源](https://github.com/someguynamedjosh/ouroboros)

**版本对**：0\.15\.0 → 0\.16\.0；原修复版本字段：0\.16\.0

**来源线索**：advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2023-0042)"\]

**修复定位**：未记录

**快照与分类**：B20260921\-006；生命周期与借用别名

**缺陷摘要**：ouroboros 0\.15\.0过程宏擦除自引用生命周期为'static，Drop执行时已被保护的引用仍未失效，触发Miri栈借用UB，0\.16\.0修复后无未定义行为

**根因链与修复**：触发：构造自引用结构体并读取数据后执行drop；错位：擦除后的'static引用在drop阶段仍处于强保护状态；后果：释放所有者内存时触发UB；修复：将所有者存入MaybeUninit，仅在访问器内创建引用，drop边界无受保护引用

**unsafe与源位置**：原始文本定位：src/boxed\.rs:72、src/bin/spike\.rs

**旧臂结果**：0\.15\.0版本默认Stacked Borrows Miri下自引用结构体丢弃操作，8/8触发受强保护的共享只读内存释放UB

**新臂结果**：0\.16\.0版本相同场景下8/8无UB，4/4两端点合法常规所有权控制运行正常

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）

**环境与profile**：工具链为nightly\-2026\-01\-15，未记录其他具体版本信息，Miri参数为空，未启用\-tree\-borrows和\-ignore\-leaks，profile相关信息未单独记载，运行环境为未共享用户网络隔离环境，通过cargo miri run \-\-offline执行，无C编译链接流程，所有生产源码经校验和核验与官方获取存档完全一致

**技术证据边界**：24 default Stacked Borrows Miri runs with empty MIRIFLAGS under unshare user/net isolation via cargo miri run \-\-offline; there is no compile\-rejection arm because both endpoints compile and the difference is runtime soundness\. Counts: 8 old 0\.15\.0 self\-referential\-drop SB UB, 8 new 0\.16\.0 zero\-UB spike runs, and 8 clean legal ordinary\-ownership controls \(4 per endpoint\)\. The authoritative build environment is /tmp/b230\-work \(the workspace reaper prunes output/runtime source trees\); its harness probes probe\-ob15/src/bin/spike\.rs and legal\.rs and probe\-ob16 counterparts are byte\-identical across endpoints, carry \#\!\[forbid\(unsafe\_code\)\] and contain zero real unsafe items, and depend on the pristine sources via path = \.\./sources/ouroboros\-\<ver\> with no git/registry rewrite\. Each endpoint closure is pure Rust \(0\.15\.0: aliasable, ouroboros\_macro, stable\_deref\_trait plus inflections/once\_cell/proc\-macro\-error/syn/quote/unicode build deps; 0\.16\.0 adds static\_assertions\); there is no \-sys/cc/libloading package, no links attribute, no build\.rs in either ouroboros crate and no extern ABI block or \#\[link\] \(the 0\.16\.0 no\_std pub extern crate alloc; is a crate path import, not a foreign ABI\); the five registry build\.rs files only emit cfg/version probes with no C compile or link\. The same\-generation pin \(ouroboros\_macro 0\.15\.0 vs 0\.16\.0\) is applied only in the external Cargo\.lock, never in production source\. Every ouroboros production file used by the harness is byte\-identical \(4 files on 0\.15\.0, 7 on 0\.16\.0\) to the checksum\-verified fresh acquisition archive\. Receipts: b230\-preparation\.json, b230\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B230\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：未记录

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=未记录

**本条缺失项**：修复定位、复现harness、api\_contract\_change、repair input是否已入包

### A\-067 rand

**身份**：MRG\-CRATES\-RAND\-0001；crate：rand；仓库：[来源](https://github.com/rust-random/rand)

**版本对**：0\.9\.2 → 0\.9\.3；原修复版本字段：0\.9\.3

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0097","GHSA\-cq8v\-f236\-94qc"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0097)","[来源](https://github.com/rust-random/rand/pull/1763)"\]；fix\_pr=[来源](https://github.com/rust-random/rand/pull/1763)

**修复定位**：fix\_pr=[来源](https://github.com/rust-random/rand/pull/1763)

**快照与分类**：B20261125\-248；生命周期与借用别名

**缺陷摘要**：rand 0\.9\.2在自定义log回调调用rand::rng\(\)时创建ThreadRng生成器的别名\&mut，安全代码可触发UB，0\.9\.3移除日志回调通道避免该问题，未修改thread\.rs中的unsafe代码

**根因链与修复**：rand 0\.9\.2的ReseedingCore::reseed\_and\_generate在生成器持有\&mut引用时调用trace\!日志宏。自定义log回调重入调用rand::rng\(\)获取第二个别名\&mut，违反Stacked Borrows别名规则触发UB。0\.9\.3删除回调入口，将重种子失败路径改为panic，阻断重入路径

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/rngs/thread\.rs","function":"ThreadRng::next\_u32","sink":"let rng = unsafe \{ \&mut \*self\.rng\.get\(\) \}; \(:173 col 28 in 0\.9\.2, byte\-identical in 0\.9\.3\); the \&mut is handed out on the SAFETY premise that no other reference to the same generator exists while the call is live, which a re\-entrant log callback violates\. This is the exact site Miri reports in all six defect cells"\},\{"file":"src/rngs/thread\.rs","function":"ThreadRng::next\_u64 / ThreadRng::fill\_bytes","sink":"same construct at :181 and :189, delegating to rng\.next\_u64\(\) \(:182\) and rng\.fill\_bytes\(dest\) \(:190\), which are the backtrace frames Miri prints for the other two entry points"\},\{"file":"src/rngs/reseeding\.rs","function":"ReseedingCore::reseed\_and\_generate","sink":"trace\!\(\\"Reseeding RNG \(periodic reseed\)\\"\) \(and warn\!\(\\"Reseeding RNG failed: \{\}\\", e\) on failure\) invoked through the opt\-in log feature from inside the generator \(:214\-224 in 0\.9\.2\); both calls are removed in 0\.9\.3 and the failure path becomes panic\!"\},\{"file":"src/lib\.rs","function":"trace\! / debug\! / info\! / warn\! / error\! forwarding macros","sink":"five macro\_rules\! definitions that expand to log::\<level\>\! under \#\[cfg\(feature = \\"log\\"\)\]; deleted in 0\.9\.3, which is what makes the callback channel unreachable rather than merely rarer"\}\]

**旧臂结果**：rand 0\.9\.2共14个测试单元中6个在thread\.rs:173:28触发解释器未定义行为，退出码为rc1，其余8个测试单元退出码为rc0无异常，无编译门、无panic

**新臂结果**：rand 0\.9\.3全部14个测试单元均正常运行完成，退出码均为rc0，无未定义行为、无编译门、无panic，日志功能变为空操作

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=28（保持原口径，非统一每臂重复次数）；原回执：28\_cell\_matrix\_reproduced\_in\_a\_second\_log\_directory\_with\_per\_cell\_rc\_equality\_per\_cell\_diagnostic\_family\_equality\_and\_per\_cell\_counter\_equality\_twenty\_two\_clean\_cells\_rc0\_six\_vulnerable\_arm\_defect\_cells\_rc1\_interpreter\_UB\_all\_at\_thread\_rs\_173\_28\_none\_compile\_gate\_none\_panic\_derived\_cells\_zero

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=0\.1\.0 \(adcb3d3b4c 2025\-07\-31\) on rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=std, std\_rng, os\_rng, thread\_rng, log on both arms; default\-features = false\. The log feature is what the advisory requires, and on 0\.9\.3 it is an empty feature, so the harness keeps using the same feature list on both arms and the comparison is like for like\.；seed=Miri default \(no explicit \-Zmiri\-seed\); one deterministic configuration per cell

**技术证据边界**：六旧主格别名UB，新14格无UB；thread\.rs字节未变，0\.9\.3删除logger回调通道，不代表底层别名算法根治。未来若重引入生成器内回调仍可能再现；log feature空操作、失败reseed改panic是行为变化。

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-rnd\-old/src/bin/defect\_next\_u64\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-068 ref\-swap

**身份**：MRG\-CRATES\-REFSWAP\-0001；crate：ref\-swap；仓库：[来源](https://github.com/Nitrokey/ref-swap)

**版本对**：0\.1\.2 → 0\.1\.4；原修复版本字段：0\.1\.4

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0528"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0528)","[来源](https://github.com/Nitrokey/ref-swap/releases/tag/v0.1.3)"\]

**修复定位**：fix\_commit=a6735a54d9eb5cb552a791c7e59679d831af027d

**快照与分类**：B20261125\-248；生命周期与借用别名

**缺陷摘要**：ref\-swap 0\.1\.2存在两个安全API可达的UB路径：空指针解引用和协变生命周期标记导致的悬垂引用，0\.1\.4通过返回Option和改为不变标记将两个程序转为编译错误。

**根因链与修复**：使用ref\-swap 0\.1\.2提供的安全API构造持有None的OptionRefSwap并调用into\_inner，或对RefSwap\<'static, T\>通过协变生命周期标记缩窄为短生命周期类型后存入局部栈引用，前者直接解引用空指针后者生成悬垂引用，触发Miri检测出的UB。修复后into\_inner返回Option且生命周期标记改为不变的PhantomData\<UnsafeCell\<\&'a T\>\>，两个违规程序直接被编译拒绝。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"OptionRefSwap::into\_inner","sink":"Returns unsafe \{ \&*res \} \(:314\) from a signature that promises \&'a T \(:312\) without ever testing res for null, so a None value yields a reference to a null pointer","vulnerable\_line":314\},\{"file":"src/lib\.rs","function":"RefSwap::load","sink":"Returns unsafe \{ \&*res \} \(:177\) as \&'a T; because the marker at :60 is covariant, the 'a in the type need not be the lifetime of the stored pointer after a narrowed store, so the loaded reference can already be dangling","vulnerable\_line":177\},\{"file":"src/lib\.rs","function":"RefSwap / OptionRefSwap struct definition","sink":"phantom: PhantomData\<\&'a T\> \(:60 and :196\) is covariant in 'a, which is what allows the RefSwap\<'static, T\> \-\> RefSwap\<'short, T\> coercion the harness's shrink\(\) helper performs","vulnerable\_line":60\}\]

**旧臂结果**：ref\-swap 0\.1\.2版本两个测试用例均触发UB：into\_inner分支空指针解引用UB，covariance分支释放后使用悬垂指针UB，两者均返回rc1，合法控制分支返回rc0

**新臂结果**：ref\-swap 0\.1\.4版本两个原UB用例均触发编译门：into\_inner分支报E0308类型不匹配编译错误，covariance分支报生命周期不满足编译错误，两者均返回rc1，合法控制分支返回rc0；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=12（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\_1\_2\_into\_inner\_rc1\_interpreter\_UB\_null\_pointer\_on\_both\_profiles\_vulnerable\_0\_1\_2\_covariance\_rc1\_interpreter\_UB\_dangling\_alloc272\_on\_both\_profiles\_fixed\_0\_1\_4\_into\_inner\_rc1\_compile\_gate\_E0308\_on\_both\_profiles\_fixed\_0\_1\_4\_covariance\_rc1\_compile\_gate\_lifetime\_rejection\_on\_both\_profiles\_legal\_control\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=no non\-default feature is enabled on the path that reaches either defect; the four harness packages differ only in the ref\-swap path dependency version \(0\.1\.2 vs 0\.1\.4\) and the bin \(legal\_control vs into\_inner vs covariance\), with old/new bin sources byte\-identical within each arm；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：实际比较0\.1\.2→0\.1\.4，0\.1\.3在指定工具链有E0658设置问题，未作为可执行修复臂；真正主门为E0308与生命周期拒绝，不能混为setup问题或运行通过。

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-rsw\-ub\-old/src/bin/into\_inner\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-069 salsa

**身份**：MRG\-CRATES\-SALSA\-RUST\-0001；crate：salsa；仓库：[来源](https://github.com/salsa-rs/salsa)

**版本对**：0\.28\.4 → 0\.28\.5（修复验证端点，不推断首个修复发布）；原修复版本字段：未记录

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0308","GHSA\-xc3w\-55vh\-cw3w"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0308.html)","[来源](https://github.com/salsa-rs/salsa/pull/1329)","[来源](https://crates.io/crates/salsa)"\]

**修复定位**：fix\_commit=c10e4ade12f6196bbda2a3bc76191eb4e176f25a

**快照与分类**：B20261018\-093；生命周期与借用别名

**缺陷摘要**：Salsa可重用interned slot在新修订中被重验证重用，陈旧ID仍持有tracked\-function memo的共享引用，release版debug\_assert跳过校验导致安全API触发use\-after\-free UB

**根因链与修复**：release构建下安全API调用者仍持有\&String引用时，重用的interned slot忽略当前修订校验将关联memo box丢弃，触发use\-after\-free悬垂引用。修复后通过新增前置panic捕获非法重用场景，保留原有锁不改变并发行为。

**unsafe与源位置**：root\_location\_old=src/interned\.rs:943 release\-skipped data\(\) debug\_assert and src/interned\.rs:1277\-1284 Slot::memos ignoring current\_revision; observed UB in library/core/src/cmp\.rs Eq comparison through \&String\.；old\_diagnostic=Undefined Behavior: constructing invalid value of type \&std::string::String: encountered a dangling reference \(use\-after\-free\)\.

**旧臂结果**：检测到悬垂引用（使用后释放）构造非法String引用，触发未定义行为，退出码1

**新臂结果**：最小修复版本与发布版本Miri均退出码0，分别捕获预期的陈旧槽panic与上游assert\_validated panic，锁状态未变更

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：未记录

**环境与profile**：toolchain=nightly\-2026\-09\-09；rustc=1\.100\.0\-nightly \(4aa1fbcf4 2026\-09\-08\)；miri=0\.1\.0；profile=release；MIRIFLAGS=\-Zmiri\-disable\-isolation \-Zmiri\-seed=0

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：修复版本字段、重复与对照、复现harness、api\_contract\_change

### A\-070 self\_cell

**身份**：MRG\-CRATES\-SELFCELL\-0001；crate：self\_cell；仓库：[来源](https://github.com/Voultapher/self_cell)

**版本对**：1\.0\.1 → 1\.0\.2；原修复版本字段：1\.0\.2

**来源线索**：alias\_ids=\["GHSA\-48m6\-wm5p\-rr6h"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2023-0070.html)","[来源](https://github.com/Voultapher/self_cell/issues/49)"\]；source\_prs=\["[来源](https://github.com/Voultapher/self_cell/issues/49)"\]

**修复定位**：source\_prs=\["[来源](https://github.com/Voultapher/self_cell/issues/49)"\]；fix\_issue\_evidence=cases/MRG\-CRATES\-SELFCELL\-0001/evidence/upstream\-issue\.json

**快照与分类**：B20260921\-005；生命周期与借用别名

**缺陷摘要**：self\_cell 1\.0\.1存在协变断言缺陷，误将不变依赖类型标记为协变，允许安全代码安装短生命周期引用，引用所指对象释放后仍可访问触发释放后使用未定义行为，1\.0\.2通过修改断言在编译期拦截该问题

**根因链与修复**：触发：1\.0\.1版本的self\_cell宏生成按值协变断言函数，误将本为不变量的依赖类型接受为协变。错位：该缺陷允许安全的borrow\_dependent操作将引用生命周期过度缩短，指向局部栈上String的短生命周期引用被存入长生命周期的trait对象中。后果：局部String被drop后，仍可通过该引用访问，触发默认Stacked Borrows Miri报告的悬垂引用释放后使用未定义行为；修复后将断言改为引用形式，相同PoC在编译期就被拦截，不再生成可执行文件

**unsafe与源位置**：unsafe\_locations=\["cases/extract\-1\.0\.1/self\_cell\-1\.0\.1/src/lib\.rs self\_cell\! macro emits by\-value fn \_assert\_covariance\<'x:'y,'y\>\(x: D\<'x\>\) \-\> D\<'y\> that fails to reject invariant dependents","cases/extract\-1\.0\.1/self\_cell\-1\.0\.1/src/lib\.rs generated borrow\_dependent under \#\[covariant\] returns a reference with an over\-shorten\-able lifetime for invariant D","cases/extract\-1\.0\.2/self\_cell\-1\.0\.2/src/lib\.rs \_assert\_covariance rewritten to \&'y D\<'x\> \-\> \&'y D\<'y\>, rejecting the invariant dependent in \_covariant\_access at compile time","cases/extract\-1\.0\.2/self\_cell\-1\.0\.2/src/unsafe\_self\_cell\.rs NonNull::transmute replaced by typed NonNull::cast \(equivalent refactor\)"\]；source\_locator\_hints=\[\{"file":"self\_cell/src/lib\.rs"\},\{"file":"self\_cell/src/unsafe\_self\_cell\.rs"\}\]

**旧臂结果**：self\_cell 1\.0\.1的issue\#49 PoC在默认空MIRIFLAGS的Stacked Borrows Miri下运行至rc1，触发使用后释放的悬空引用未定义行为，安全协变控制与非协变契约控制运行均为rc0无UB无泄漏

**新臂结果**：self\_cell 1\.0\.2版本相同字节的PoC在编译阶段以rc101被拒绝，报生命周期无法满足要求，未生成可执行二进制，无运行时动作，正常合规路径编译运行均为rc0无UB；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds\. Default Stacked Borrows Miri \(empty MIRIFLAGS\), 5 harnesses x 3 = 15 Miri invocations: the 1\.0\.1 issue\-\#49 PoC 3/3 compiles and runs under cargo\-miri to rc1 with 'error: Undefined Behavior: dangling reference \(use\-after\-free\)' after the local String is dropped; the safe\-covariant control \(6\) and the not\_covariant contract control \(6\) are rc0 with no UB and no leak on both releases\. Compile\-only 6 projects x 3 = 18 builds: 1\.0\.1 PoC and all controls rc0 \(Finished, no hard error\), while the 1\.0\.2 byte\-identical PoC is 3/3 rejected with rc101 'lifetime may not live long enough' inside \_covariant\_access and emits no Running line / no binary, so there is nothing to execute under Miri or natively on the fixed side\.

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=empty MIRIFLAGS = toolchain default Stacked Borrows; no tree\-borrows/disable\-stacked\-borrows/recursive\-validation/permissive\-provenance/ignore\-leaks/seed/preemption flag in formal runs；rustflags=未记录

**技术证据边界**：source\-supported discovery candidate; not evidence that the whole crate is unsound or that these are the first affected/fixed releases

**复现harness**：batch\-20261112\-168/runtime/vuln\-cov\-1\.0\.1/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=否

**本条缺失项**：无

### A\-071 smallbox

**身份**：MRG\-CRATES\-SMALLBOX\-0001；crate：smallbox；仓库：[来源](https://github.com/andylokandy/smallbox)

**版本对**：0\.8\.4 → 0\.8\.5；原修复版本字段：0\.8\.5

**来源线索**：来源=\["[来源](https://github.com/andylokandy/smallbox/issues/35)","[来源](https://patch-diff.githubusercontent.com/raw/andylokandy/smallbox/pull/36.patch)"\]

**修复定位**：fix\_commits=\["cb01a50f8545fcdf45e80edd947dc7d7b16c7f8a","50bae7de073976c235bf5162cd422a351086db30","d4ceefb231dbd4896d7c37ec541e36c63e30c6fc"\]

**快照与分类**：B20260923\-021；生命周期与借用别名

**缺陷摘要**：SmallBox 0\.8\.4的内联存储未包含内部可变值必需的UnsafeCell，无法合法支持Cell等类型通过共享引用修改，触发别名UB，升级到0\.8\.5修复该问题。

**根因链与修复**：触发：使用SmallBox存储Cell等内部可变类型，通过共享引用派生路径执行修改。错位：底层存储仅用plain MaybeUninit\<Space\>，未包裹必需的UnsafeCell。后果：违反Rust别名规则产生未定义行为。修复：在存储中补全UnsafeCell使内部可变性符合契约。

**unsafe与源位置**：implementation\_locus=smallbox 0\.8\.4 src/smallbox\.rs SmallBox\.space and inline new\_copy/resize/downcast paths

**旧臂结果**：0\.8\.4开启nightly特性的内联存储缺失UnsafeCell，TB/SB出现别名UB。矩阵101次含23别名UB、12无provenance、65通过、1oracle错误，不全归此根。

**新臂结果**：storage\-only修复与0\.8\.5在适用配置下目标别名路径和修正语义通过；default旧/storage\-only先有no\-provenance混淆，sptr\-only不能修复存储别名，不作default\-only隔离成功声明。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；计数回执：\{"logical\_executions":101,"distinct\_combinations":77,"outcomes":\{"miri\_ub":35,"pass":65,"failure":1\},"profile\_counts":\{"dev":51,"release":50\},"feature\_counts":\{"nightly":71,"default":30\}\}；repetitions\_scope=old/rootfix/new trigger under nightly feature, both TB/SB and dev/release; same default seed; auxiliary programs and ablations generally once

**环境与profile**：工具链为pinned nightly\-2026\-01\-15 x86\_64 Linux，开启nightly feature，同时启用TB、SB模式，覆盖dev、release profile，执行全套件Miri测试，生成脱机锁文件

**技术证据边界**：Semantic\_v2, normal/heap controls and unchanged published\-new native default/nightly suites pass on applicable fixed endpoints\.

**复现harness**：batch\-evidence/B20260924\-028/isolated/harnesses/smallbox\-old/src/bin/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-072 zerocopy

**身份**：MRG\-CRATES\-ZEROCOPY\-0001；crate：zerocopy；仓库：[来源](https://github.com/google/zerocopy)

**版本对**：0\.7\.30 → 0\.7\.31；原修复版本字段：0\.7\.31

**来源线索**：alias\_ids=\["RUSTSEC\-2023\-0074"\]；advisory\_urls=\["[来源](https://github.com/google/zerocopy/issues/716)","[来源](https://rustsec.org/advisories/RUSTSEC-2023-0074)"\]；fix\_pr=[来源](https://github.com/google/zerocopy/pull/721)

**修复定位**：fix\_commit=456364511612584c1f56edf1efd0cb1b6f24145f；fix\_pr=[来源](https://github.com/google/zerocopy/pull/721)

**快照与分类**：B20260921\-003；生命周期与借用别名

**缺陷摘要**：zerocopy 0\.7\.30中Ref系列转换方法未维持守卫生命周期，导致返回引用存活时守卫可被提前丢弃，触发借用别名未定义行为，0\.7\.31版本通过编译期const断言修复该问题

**根因链与修复**：触发：调用Ref\<B,T\>::into\_ref等方法获取引用时守卫被提前丢弃。错位：返回的引用仍处于活跃状态，对应的守卫生命周期提前结束。后果：违反Stacked Borrows别名规则触发未定义行为；修复：新增编译期const断言，在编译阶段拦截该违规使用场景

**unsafe与源位置**：unsafe\_locations=\["vendor/zerocopy\-0\.7\.30/src/lib\.rs Ref::into\_ref/into\_mut/into\_slice/into\_mut\_slice return \&'a/\_mut 'a unbound from consumed guard B","vendor/zerocopy\-0\.7\.31/src/lib\.rs ByteSlice::INTO\_REF\_INTO\_MUT\_ARE\_SOUND const: true for \&\[u8\]/\&mut \[u8\], const panic\! for core::cell::Ref and RefMut","vendor/zerocopy\-0\.7\.31/src/lib\.rs all four into methods call assert\!\(B::INTO\_REF\_INTO\_MUT\_ARE\_SOUND\) before deref\_helper/deref\_mut\_helper","vendor/zerocopy\-0\.7\.31/src/post\_monomorphization\_compile\_fail\_tests\.rs \#\!\[cfg\(not\(miri\)\)\] compile\_fail doctests encoding the same boundary"\]；source\_locator\_hints=\[\{"file":"src/lib\.rs","functions":"Ref guard conversions"\}\]

**旧臂结果**：0\.7\.30逃逸程序编译rc0；默认Stacked Borrows下旧臂Miri三次均rc1，报SharedReadOnly借用栈UB。disable\-stacked\-borrows仅作负控制时程序可运行rc0，不属于正式结果。

**新臂结果**：0\.7\.31相同逃逸程序编译rc101，E0080 const\-eval panic；修复臂不执行，属编译门。普通合法控制在两端点正常编译与运行。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds x 4 compile\-only cargo build projects = 12 invocations: vulnerable escape rc0 three times; fixed escape rc101 with exactly one error\[E0080\] const\-eval panic three times; legal controls rc0 on both releases three times each\. Formal default\-Stacked\-Borrows Miri: 2 releases x 3 rounds legal semantic controls = 6 invocations all rc0; vulnerable\-only escape regression x 3 rounds all rc1 with SharedReadOnly borrow\-stack Undefined Behavior\. Strict Tree Borrows also rejects the escape \(reborrow forbidden/Disabled\) and accepts legal; disable\-stacked\-borrows is a negative control \(escape runs to completion, output 0\)\.

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=empty MIRIFLAGS = toolchain default Stacked Borrows; no tree\-borrows/disable\-stacked\-borrows/permissive\-provenance/ignore\-leaks flag in formal runs; TB and nosb are probes only\.；rustflags=\-\-cap\-lints=warn to neutralize 2023\-\>2025 dependency lint denies; E0080 and all hard errors unaffected

**技术证据边界**：仅针对zerocopy 0\.7\.30/0\.7\.31的core::cell::Ref/RefMut守卫生命周期编译时差声验证，技术A候选证据，非全局去污染最终集，未覆盖其他版本与跨crate联动场景

**复现harness**：batch\-20261110\-161/cases/MRG\-CRATES\-ZEROCOPY\-0001/harness/compile\_escape\_vulnerable/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=否

**本条缺失项**：无

---

## 并发与线程安全

Send/Sync边界、内存序和共享负载；编译型证据不冒充已执行数据竞争。

### A\-073 abox

**身份**：MRG\-CRATES\-ABOX\-0001；crate：abox；仓库：[来源](https://github.com/SonicFrog/abox)

**版本对**：0\.4\.0 → 0\.4\.1；原修复版本字段：0\.4\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0121","CVE\-2020\-36441","GHSA\-r626\-fc64\-3q28"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0121)","[来源](https://github.com/SonicFrog/abox/issues/1)"\]

**修复定位**：fix\_commit=b8061c850537799a54ab39e2d631868a97a72be1

**快照与分类**：B20261125\-248；并发与线程安全

**缺陷摘要**：abox 0\.4\.0的AtomicBox未给Send/Sync impl添加T:Send/T:Sync约束，允许\!Sync类型跨线程共享引发数据竞争，0\.4\.1补上约束后相同程序被E0277编译拒绝。

**根因链与修复**：abox 0\.4\.0中AtomicBox的unsafe Send/Sync实现未要求泛型参数T满足Send/Sync，导致\!Sync的Cell等类型可通过安全代码跨线程传递。两个线程无需同步即可并发访问同一非原子Cell对象，触发数据竞争未定义行为。修复版0\.4\.1补上T的Send/Sync约束，直接在编译阶段拦截该非法场景，彻底消除运行时UB。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"unsafe impl\<T: Sized\> Sync for AtomicBox\<T\> and unsafe impl\<T: Sized\> Send for AtomicBox\<T\>","sink":"Neither impl requires T: Sync / T: Send, so AtomicBox\<T\> claims thread safety for payloads that do not have it; safe code can then move a \!Send/\!Sync payload to another thread and reach it concurrently","vulnerable\_line":92\},\{"file":"src/lib\.rs","function":"AtomicBox::get / take \(Arc::from\_raw over the stored pointer\)","sink":"Hands out Arc\<T\> clones of a payload that may be \!Sync; two threads calling get\(\) then touch the same allocation with non\-atomic operations, which is the data race Miri flags","vulnerable\_line":57\}\]

**旧臂结果**：版本0\.4\.0，双配置文件运行时触发Miri未定义行为，检测到主线程非原子写入与匿名1号线程非原子读取之间的数据竞争，返回rc1。单线程合法控制场景无竞争，双配置文件均返回rc0。

**新臂结果**：版本0\.4\.1，双配置文件下程序直接被编译器拦截，报E0277编译错误，Cell无法跨线程安全共享，无任何运行时执行与未定义行为，返回rc1。单线程合法控制场景无竞争，双配置文件均返回rc0。；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\_4\_0\_cell\_race\_rc1\_interpreter\_UB\_data\_race\_on\_both\_profiles\_fixed\_0\_4\_1\_rc1\_compile\_error\_E0277\_on\_both\_profiles\_with\_no\_execution\_legal\_control\_single\_threaded\_replace\_with\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=abox declares no \[features\] section on either version; the four harness packages differ only in the abox path dependency version \(0\.4\.0 vs 0\.4\.1\) and the bin \(legal\_control vs cell\_race\), with old/new bin sources byte\-identical within each arm；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API\-reachable data race on pinned x86\_64 default Stacked Borrows, realized on the vulnerable arm in both profiles through a \!Sync payload and blocked at compile time on the fixed arm by the added T: Send / T: Sync bounds, plus a single\-threaded control that never exercises the flawed impls; the record does not claim whole\-crate UB absence and does not prove first\-fixed\-release status for any version other than 0\.4\.1

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-abx\-ub\-old/src/bin/cell\_race\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-074 atom

**身份**：MRG\-CRATES\-ATOM\-0001；crate：atom；仓库：[来源](https://github.com/slide-rs/atom)

**版本对**：0\.3\.5 → 0\.3\.6；原修复版本字段：0\.3\.6

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0044","CVE\-2020\-35897","GHSA\-9cg2\-2j2h\-59v9"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0044)","[来源](https://github.com/slide-rs/atom/issues/13)"\]

**修复定位**：fix\_commit=478ab0a574f9bf6986fe31162ac0c4ed97c075fe

**快照与分类**：B20261125\-248；并发与线程安全

**缺陷摘要**：atom 0\.3\.5的unsafe Send、Sync实现未绑定P: Send约束，允许非Send负载跨线程传递或共享引用，触发安全代码可达的数据竞争，0\.3\.6补充对应Send约束修复该问题

**根因链与修复**：atom 0\.3\.5为Atom\<P\>声明unsafe Send和Sync impl时仅要求P: IntoRawPtr \+ FromRawPtr，未添加P: Send约束。该错误实现允许非Send负载的Atom跨线程边界移动或共享\&Atom，触发两处独立的安全代码可达数据竞争。0\.3\.6为两处自动trait impl补充\+Send约束，从编译层面阻断违规跨线程行为

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"Atom\<P\>: Send impl","sink":"unsafe impl\<P\> Send for Atom\<P\> \(:154\) on 0\.3\.5 asserts Send with only P: IntoRawPtr \+ FromRawPtr, so an Atom holding a \!Send payload is Send; 0\.3\.6 \(:140\) adds \+ Send"\},\{"file":"src/lib\.rs","function":"Atom\<P\>: Sync impl","sink":"unsafe impl\<P\> Sync for Atom\<P\> \(:159\) on 0\.3\.5 asserts Sync with the same unbounded predicate, so \&Atom is shareable across threads; 0\.3\.6 \(:145\) adds \+ Send \(not \+ Sync\)"\}\]

**旧臂结果**：vulnerable版本0\.3\.5两个表现场景两种profile下均出现rc1解释器UB，触发Rc引用计数、Cell存储上的数据竞争，合法控制单元均rc0输出7

**新臂结果**：fixed版本0\.3\.6所有对应测试路径均被编译门E0277拦截，无解释器运行，无UB可达，合法控制单元保持rc0输出7；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=12（保持原口径，非统一每臂重复次数）；原回执：12\_cell\_matrix\_reproduced\_in\_a\_second\_log\_directory\_with\_per\_cell\_signature\_equality\_ctrl\_rc0\_clean\_on\_both\_arms\_ub\_old\_rc1\_interpreter\_ub\_on\_both\_profiles\_ub\_new\_rc1\_E0277\_on\_both\_profiles\_derived\_send\_move\_ub\_old\_rc1\_data\_race\_both\_profiles\_and\_E0277\_both\_profiles\_on\_0\_3\_6\_derived\_get\_only\_rc1\_UB\_on\_both\_versions\_both\_profiles\_derived\_dup\_only\_rc0\_clean\_on\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default\-features = false on both arms \(atom has no features at all\); the four matrix packages and the three derived sets differ only in the atom path\-dependency version and the bin, with old/new bin sources byte\-identical within each arm；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：缺P:Send的两类主见证由新编译门阻断；旁证AtomSetOnce::get在两版本均UB，为继承弱点，不纳入当前修复。0\.4\.0比0\.3\.6早发布，不将0\.3\.6说成首个发布修复。

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-atom\-ub\-old/src/bin/atom\_take\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-075 conquer\-once

**身份**：MRG\-CRATES\-CONQUERONCE\-0001；crate：conquer\-once；仓库：[来源](https://github.com/oliver-giersch/conquer-once.git)

**版本对**：0\.3\.1 → 0\.3\.2；原修复版本字段：0\.3\.2

**来源线索**：来源=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0101.html)","[来源](https://github.com/oliver-giersch/conquer-once/issues/3)"\]

**修复定位**：fix\_commits=\["06db899114401235392321af8225b55e2290e1f6","268301a714934dd067ba33f59f22c5f003aa20f3","8af426dd5c9c0e1bdc909c73a9bedce340abf152"\]

**快照与分类**：B20261001\-036；并发与线程安全

**缺陷摘要**：conquer\-once 0\.3\.1的OnceCell Sync实现缺失T: Send约束，允许非Send值跨线程转移，升级到0\.3\.2补充Send\+Sync绑定后修复该并发soundness问题

**根因链与修复**：触发：v0\.3\.1的OnceCell Sync实现仅绑定T: Sync未要求T: Send。错位：跨线程初始化安装的owned T可被cell所有者后续在原线程消费或析构。后果：非Send值非法跨线程转移引发数据竞争等UB，修复后Sync约束改为T: Send\+Sync阻断该漏洞

**unsafe与源位置**：unsafe\_locations=\["vendor/conquer\-once\-0\.3\.1/src/cell\.rs:65 implements Sync for OnceCell\<T, B\> with T: Sync only","vendor/conquer\-once\-0\.3\.2/src/cell\.rs:65 implements Sync for OnceCell\<T, B\> with T: Send \+ Sync","vendor/conquer\-once\-0\.3\.1/src/cell\.rs:281 safe try\_init\_once accepts \&self and installs an owned T","vendor/conquer\-once\-0\.3\.1/src/cell\.rs:110 safe into\_inner consumes the initialized owned T"\]；implementation\_locus=\["OnceCell Sync impl","OnceCell::try\_init\_once","OnceCell::into\_inner"\]；target\_files=\["src/cell\.rs"\]

**旧臂结果**：vulnerable版本0\.3\.1编译trait暴露安全API跨线程证人均exit0无编译错误，scoped spin Miri语义控制24次执行全部exit0

**新臂结果**：fixed版本0\.3\.2编译trait暴露场景exit101报2个E0277，安全API跨线程证人场景exit101报1个E0277，scoped spin Miri语义控制24次执行全部exit0；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds trait\-exposure compile\-only: 0\.3\.1 exit0 and 0\.3\.2 exit101 with 2 E0277 each; 3 rounds safe\-API cross\-thread compile\-only witness: 0\.3\.1 exit0 and 0\.3\.2 exit101 with 1 E0277 each; 2 releases x 3 rounds scoped spin Miri semantic controls, 24 interpreter test executions, all exit0

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=\-Zmiri\-tree\-borrows for scoped spin::OnceCell ordinary i32 semantic controls only

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：batch\-20261109\-157/cases/MRG\-CRATES\-CONQUERONCE\-0001/harness/sync\_vulnerable\_compile\_positive/src/lib\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-076 conqueue

**身份**：MRG\-CRATES\-CONQUEUE\-0001；crate：conqueue；仓库：[来源](https://github.com/longshorej/conqueue)

**版本对**：0\.3\.0 → 0\.4\.0；原修复版本字段：0\.4\.0

**来源线索**：来源=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0117.html)","[来源](https://github.com/longshorej/conqueue/issues/9)"\]

**修复定位**：fix\_commits=\["1e462c32e7933821ddb26dc49fd4ffa5aeca97b8"\]

**快照与分类**：B20261001\-036；并发与线程安全

**缺陷摘要**：并发队列的QueueSender、QueueReceiver的Send与Sync实现遗漏T: Send约束，旧版本可跨线程发送非Send元素触发数据竞争，修复后为端点三 trait 实现补充该约束

**根因链与修复**：遗漏T: Send约束的Send/Sync impl被实例化，使得持有T元素的队列节点被跨线程安全转移，触发跨线程数据竞争。修复后为三个端点trait impl统一添加T: Send约束，杜绝非法跨线程所有权转移场景。

**unsafe与源位置**：implementation\_locus=\["QueueSender Send/Sync","QueueReceiver Send","QueueSender::push","QueueReceiver::pop"\]；target\_files=\["src/lib\.rs"\]

**旧臂结果**：0\.3\.0版本3个安全Rc证人在TB/SB日志中复现运行时数据竞争，B045三文件旧TB重建成功复现数据竞争，历史首个receiver\-Send SB进程字段保留为空

**新臂结果**：0\.4\.0版本端点明确拒绝负例，9个合法控制全部通过，无Miri运行通过结果，负例为编译拒绝而非运行时通过；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）；计数回执：\{"new\_B045\_runtime\_checks":1,"inherited\_B044\_compile\_binary\_outcomes":12,"native\_negative\_runs":0,"legal\_semantics\_passes":9\}；repetitions\_scope=One execution per B044 matrix cell; B045 neutral old TB is a separate fresh reconstruction, not a seed sweep\. No negative native executions\. B044 SB receiver\-Send raw logs retained without invented process metadata\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；profile=dev；old\_UB\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：One queue endpoint trait\-bound root, three safe runtime witnesses\. Fixed negative tests are compile\-reject obligations, not Miri pass\. Nine legal\-control runtime passes cover three endpoints TB/SB/native; fresh three\-file old TB validates rebuild and live isolation\. Linux x86\_64 nightly\-2026\-01\-15 dev profile\.

**复现harness**：batch\-evidence/B20261003\-045/repair\-input\-staging/MRG\-CRATES\-CONQUEUE\-0001/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-077 fragile

**身份**：MRG\-CRATES\-FRAGILE\-0001；crate：fragile；仓库：[来源](https://github.com/mitsuhiko/fragile)

**版本对**：2\.0\.0 → 2\.0\.1；原修复版本字段：2\.0\.1

**来源线索**：fix\_pr=[来源](https://github.com/mitsuhiko/fragile/pull/37)；source\_prs=\["[来源](https://github.com/mitsuhiko/fragile/pull/37)"\]

**修复定位**：fix\_commit=5ea7e3e5e352c10249d47c96960b5c2988967a8d；fix\_commits=\["5ea7e3e5e352c10249d47c96960b5c2988967a8d","2e937bed67e706442f3729c038f7ef1078cb4edb","dc423b38127d6d88b2521f3452e4bb039d365bda","1c066f55f962a52e46483c8a8caec3a9f53949cb"\]；fix\_pr=[来源](https://github.com/mitsuhiko/fragile/pull/37)；source\_prs=\["[来源](https://github.com/mitsuhiko/fragile/pull/37)"\]

**快照与分类**：B20260922\-010；并发与线程安全

**缺陷摘要**：跨线程Sticky drop因try\_remove省略线程身份校验，误删其他线程同索引的slab对象，引发提前析构与悬空引用UAF问题

**根因链与修复**：触发：跨线程执行Sticky drop操作→错位：try\_remove未校验线程身份直接按索引移除元素→后果：其他线程的slab对象被提前销毁产生悬空引用UAF，修复后加入线程身份校验，同触发用例在Miri Tree Borrows模式下3/3通过

**unsafe与源位置**：原始定位状态：locally\_validated\_cross\_thread\_slab\_slot\_removal\_use\_after\_free；精确行号未记录

**旧臂结果**：fragile 2\.0\.0版本触发UAF悬垂引用UB，3次测试全部触发Miri告警，根因为跨线程本地注册表的粘滞 slab 索引冲突

**新臂结果**：fragile 2\.0\.1版本相同触发场景下3次测试全部通过，包含上游回归用例在内的20项官方测试全部通过，仅应用根修复补丁的版本也可全部通过触发用例

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：default\-seed repeats only; auxiliary default SB and debug TB show same direction

**环境与profile**：toolchain=nightly\-2026\-01\-15；target=x86\_64\-unknown\-linux\-gnu；profile=release；MIRIFLAGS=\-Zmiri\-tree\-borrows；features=\["slab"\]；miri\_profile\_note=Miri ignores opt\-level; release controls assertions/overflow settings, not optimized machine\-code testing

**技术证据边界**：Sticky slab index collision across thread\-local registries permits cross\-thread removal of another value; no whole\-crate safety claim\. Old official code tests 19/19, fixed 20/20 including upstream regression; doctests 3/3 each\. Root\-cause commit applies cleanly to published 2\.0\.0; the complete four\-commit PR mbox has disclosed PR\-base context drift at non\-root formatting commit 3\. Auxiliary root\-cause\-patch\-only Miri also passes 3/3, isolating the fix from adjacent 2\.0\.1 changes\.

**复现harness**：cases/MRG\-CRATES\-FRAGILE\-0001/harness\-fragile\-2\.0\.0/tests/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=未记录

**本条缺失项**：api\_contract\_change、repair input是否已入包

### A\-078 futures\-util

**身份**：MRG\-CRATES\-FUTURESUTIL\-0001；crate：futures\-util；仓库：[来源](https://github.com/rust-lang/futures-rs)

**版本对**：0\.3\.6 → 0\.3\.7；原修复版本字段：0\.3\.7

**来源线索**：source\_prs=\["[来源](https://github.com/rust-lang/futures-rs/pull/2240)"\]

**修复定位**：fix\_commit=392a889f02c17edf0df4a9c08c134896b0453872；fix\_commits=\["392a889f02c17edf0df4a9c08c134896b0453872"\]；source\_prs=\["[来源](https://github.com/rust-lang/futures-rs/pull/2240)"\]

**快照与分类**：B20260922\-009；并发与线程安全

**缺陷摘要**：MappedMutexGuard仅为泛型T约束Send/Sync却解引用到U，允许非线程安全的U跨线程，引发数据竞争，修复后在编译阶段通过E0277阻止非法跨线程行为。

**根因链与修复**：触发：MappedMutexGuard的Send/Sync实现仅约束T具备对应auto trait，未覆盖实际解引用目标U；错位：非线程安全类型如Rc可通过合法安全API包装进守卫；后果：该守卫可跨线程发送，触发数据竞争，修复为在Send/Sync实现中同时追加U的对应auto trait约束。

**unsafe与源位置**：unsafe\_locations=\["vendor/futures\-util\-0\.3\.6/src/lock/mutex\.rs:314 implements Send for MappedMutexGuard\<'\_, T, U\> with T: Send only and no U bound","vendor/futures\-util\-0\.3\.6/src/lock/mutex\.rs:315 implements Sync for MappedMutexGuard\<'\_, T, U\> with T: Sync only and no U bound","vendor/futures\-util\-0\.3\.7/src/lock/mutex\.rs:314 implements Send for MappedMutexGuard\<'\_, T, U\> with T: Send and U: Send","vendor/futures\-util\-0\.3\.7/src/lock/mutex\.rs:315 implements Sync for MappedMutexGuard\<'\_, T, U\> with T: Sync and U: Sync","both releases src/lock/mutex\.rs safe MutexGuard::map / MappedMutexGuard::map produce a guard dereferencing to the projected U"\]

**旧臂结果**：0\.3\.6 trait暴露与safe\-API跨线程见证各三次编译rc0；本条主证据为类型级编译差分，不宣称执行了原生数据竞争。

**新臂结果**：0\.3\.7 trait暴露每次两个E0277、跨线程见证每次一个E0277，各三次编译rc101；修复臂不执行，属编译门。普通值Miri控制两端点合计30个测试执行rc0。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds auto\-trait\-exposure compile\-only: 0\.3\.6 exit0 and 0\.3\.7 exit101 with 2 E0277 each; 3 rounds safe\-API cross\-thread compile\-only witness: 0\.3\.6 exit0 and 0\.3\.7 exit101 with 1 E0277 each; 2 releases x 3 rounds scoped tree\-borrows Miri semantic controls, 30 interpreter test executions, all exit0

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=\-Zmiri\-tree\-borrows for scoped ordinary Send\+Sync i32/struct Mutex/MappedMutexGuard semantic controls only

**技术证据边界**：One source\-supported root cause, not a claim of whole\-crate safety or first affected/fixed version\.

**复现harness**：batch\-20261109\-158/cases/MRG\-CRATES\-FUTURESUTIL\-0001/harness/autotrait\_vulnerable\_compile\_positive/src/lib\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=否

**本条缺失项**：无

### A\-079 hashconsing

**身份**：MRG\-CRATES\-HASHCONSING\-0001；crate：hashconsing；仓库：[来源](https://github.com/AdrienChampion/hashconsing)

**版本对**：1\.0\.1 → 1\.1\.0；原修复版本字段：1\.1\.0

**来源线索**：来源=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0107.html)","[来源](https://github.com/AdrienChampion/hashconsing/issues/1)"\]

**修复定位**：fix\_commits=\["4b2903c9f91e0d81732174def757ac23a218e07a"\]

**快照与分类**：B20261001\-036；并发与线程安全

**缺陷摘要**：HConsed\<T\>手动实现无限制Send/Sync，暴露内部Arc\<T\>导致可触发数据竞争UB，修复删除这两个unsafe impl交由Arc自动管控自动trait，修复后负例编译被拒绝

**根因链与修复**：HConsed\<T\>声明不受限的Send/Sync实现，存储的Arc\<T\>语义约束被绕过。安全构造和Deref将内部类型T对外暴露。跨线程访问可触发数据竞争UB，修复删除自定义unsafe impl让Arc接管自动trait管控即可消除风险

**unsafe与源位置**：implementation\_locus=\["HConsed Send/Sync impls","HashConsign::mk"\]；target\_files=\["src/lib\.rs"\]

**旧臂结果**：1\.0\.1版本安全Send/Sync竞争证人在TB/SB下复现UB，独立三文件旧TB重建成功复现数据竞争

**新臂结果**：1\.1\.0版本根修复后相同负向触发器明确被编译拒绝，9个合法语义在TB/SB/原生3端点全部通过，非Miri运行通过；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）；计数回执：\{"new\_B042\_valid\_runtime\_checks":12,"inherited\_B041\_runtime\_checks\_reaudited\_not\_rerun":2,"inherited\_B041\_compile\_binary\_outcomes":6,"native\_negative\_runs":0,"legal\_semantics\_passes":9\}；repetitions\_scope=One execution per completed matrix cell\. Neutral old TB probe is a separate fresh reconstruction, not an independent\-seed sweep\. No native negative execution\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；profile=dev；old\_UB\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：One HConsed Arc auto\-trait root, two safe runtime witnesses\. Fixed negative tests are compile\-reject obligations, not Miri pass\. Nine legal\-control runtime passes cover three endpoints under TB/SB/native\. Pinned Linux x86\_64 nightly\-2026\-01\-15 dev profile\.

**复现harness**：batch\-evidence/B20261003\-042/repair\-input\-staging/MRG\-CRATES\-HASHCONSING\-0001/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-080 late\-static

**身份**：MRG\-CRATES\-LATESTATIC\-0001；crate：late\-static；仓库：[来源](https://github.com/richard-w/late-static)

**版本对**：0\.3\.0 → 0\.4\.0；原修复版本字段：0\.4\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0102","CVE\-2020\-36209","GHSA\-wr55\-mf5c\-hhwm"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0102)","[来源](https://github.com/Richard-W/late-static/issues/1)","[来源](https://github.com/richard-w/late-static)","[来源](https://crates.io/api/v1/crates/late-static/0.3.0/download)","[来源](https://crates.io/api/v1/crates/late-static/0.4.0/download)"\]；fix\_pr=[来源](https://github.com/Richard-W/late-static/issues/1)

**修复定位**：fix\_commit=ec4f9823e1fe44b1f2f59ea93d96d39b7754ce36；fix\_pr=[来源](https://github.com/Richard-W/late-static/issues/1)

**快照与分类**：B20261125\-248；并发与线程安全

**缺陷摘要**：late\-static 0\.3\.0错误将Sync impl绑定到T: Send，允许Send但非Sync的内部可变负载跨线程边界共享，触发数据竞争，修复后收紧绑定为T: Sync，违规程序无法编译

**根因链与修复**：late\-static 0\.3\.0错误定义unsafe impl\<T: Send\> Sync for LateStatic\<T\>，将非Sync的内部可变类型标记为可跨线程共享。两个线程通过共享引用同时访问内部UnsafeCell负载，无同步防护触发数据竞争。修复将Sync impl约束改为T: Sync，违规程序被trait系统静态拒绝

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"unsafe impl\<T: Send\> core::marker::Sync for LateStatic\<T\>","sink":":30 in 0\.3\.0\. This is the defect itself: the Sync bound is T: Send, so a Cell\<u32\> payload \(Send, not Sync\) satisfies it and \&LateStatic\<Cell\<u32\>\> becomes shareable across threads\. Rewritten to unsafe impl\<T: Sync\> core::marker::Sync for LateStatic\<T\> \{\} in 0\.4\.0, the only bound that moved\."\},\{"file":"src/lib\.rs","function":"impl\<T\> core::ops::Deref for LateStatic\<T\>::deref","sink":"unsafe \{ \&*some\_option \} over \&*self\.val\.get\(\) \(:72\-84\)\. Handing out \&T from \&self is only sound if nothing else may hold \&mut T concurrently; the derived Sync is exactly what removes that guarantee\. Unchanged in 0\.4\.0\."\},\{"file":"src/lib\.rs","function":"impl\<T\> core::ops::DerefMut for LateStatic\<T\>::deref\_mut","sink":"unsafe \{ \&mut *some\_option \} over \&mut *self\.val\.get\(\) \(:86\-96\)\. The write half of the same pair: with a wrongly\-derived Sync, one thread takes \&mut T here while another holds \&T from the Deref above, which is the data race Miri reports\. Unchanged in 0\.4\.0\."\},\{"file":"src/lib\.rs","function":"pub unsafe fn assign / clear / has\_value","sink":"let option: \&mut Option\<T\> = \&mut *instance\.val\.get\(\); then *option = Some\(val\) \(:47 and :52 in assign\), the same pattern writing *option = None in clear \(:61 and :62\), and let option: \&Option\<T\> = \&*instance\.val\.get\(\); then option\.is\_some\(\) in has\_value \(:67 and :68\) \-\- all pub unsafe fn on both arms, so the payload can only be installed by an unsafe caller\. 0\.4\.0 adds a /// \# Safety section to each and one \#\[allow\(clippy::no\_effect\)\]; the bodies and the unsafe\-expression count are identical\."\},\{"file":"src/lib\.rs","function":"unsafe impl\<T: Send\> core::marker::Send for LateStatic\<T\>","sink":":29, unchanged across the pair and correct as written: moving the whole value to another thread needs only T: Send, since the old thread can no longer reach it\. The move\-control bin is clean on both arms for exactly this reason, which is what separates the unchanged Send impl from the changed Sync impl\."\}\]

**旧臂结果**：0\.3\.0三个共享静态主见证双profile六次数据竞争UB/rc1；错误Sync impl在crate src/lib\.rs:30，core/cell\.rs只是冲突访问回溯。

**新臂结果**：0\.4\.0相同六单元E0277/编译rc1；修复臂不执行，属编译门。其余16clean单元为两臂合计。存在已声明unsafe负载安装，不宣称完全零unsafe入口。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=28（保持原口径，非统一每臂重复次数）；原回执：28\_cell\_matrix\_reproduced\_in\_a\_second\_log\_directory\_with\_per\_cell\_kind\_equality\_per\_cell\_rc\_equality\_per\_cell\_span\_equality\_for\_the\_three\_defect\_bins\_and\_per\_cell\_counter\_line\_equality\_for\_the\_four\_clean\_bins

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=0\.1\.0 \(adcb3d3b4c 2025\-07\-31\) on rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default features only, and there is nothing to switch: neither manifest declares a \[features\] section, so the crate has no optional dependency and no feature gate on either arm\. Crate\-level attributes are \#\!\[deny\(warnings\)\] and \#\!\[cfg\_attr\(not\(test\), no\_std\)\] on both arms\.；seed=Miri default \(no explicit \-Zmiri\-seed\); one deterministic configuration per cell；unsafe\_entry\_basis=AUTH\-1 \(2026\-11\-23 authorization \#1\)\. This round cannot be \#\!\[forbid\(unsafe\_code\)\]: the crate has no safe way to install a payload, because LateStatic::assign is pub unsafe fn on both arms and every other entry point panics until a value exists\. Each of the seven bins therefore carries exactly one unsafe expression, the single unsafe \{ LateStatic::assign\(x, v\) \} call in a pre\-thread install helper; the generator audits that it is the only unsafe expression and that it is exactly that call, and the receipt re\-checks it per bin per arm\. Nothing else in any bin is unsafe, and the arm difference lives entirely in the crate\.

**技术证据边界**：只检验Sync错绑T:Send；未变的Send impl为正确move控制。负载安装含已声明unsafe入口，不宣称全程forbid unsafe；assign/clear/has\_value unsafe函数在两臂仍在，不由本次主差分证明其全部安全。

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-ls\-old/src/bin/defect\_shared\_cell\_ww\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-081 lock\_api

**身份**：MRG\-CRATES\-LOCKAPI\-0001；crate：lock\_api；仓库：[来源](https://github.com/Amanieu/parking_lot)

**版本对**：0\.4\.1 → 0\.4\.2；原修复版本字段：0\.4\.2

**来源线索**：来源=\["[来源](https://github.com/Amanieu/parking_lot/pull/262)","[来源](https://rustsec.org/advisories/RUSTSEC-2020-0070)","[来源](https://github.com/Amanieu/parking_lot/pull/262.patch)"\]

**修复定位**：fix\_commit=4c00d6212aa5fa56d16cc8a1774ad908d10522bd；fix\_commits=\["4c00d6212aa5fa56d16cc8a1774ad908d10522bd"\]

**快照与分类**：B20260924\-025；并发与线程安全

**缺陷摘要**：parking\_lot 0\.4\.1在send\_guard特性下，MappedMutexGuard未约束T: Send就实现Send，允许跨线程移动非Send独占数据，引发Rc引用计数数据竞争，修复后触发编译拒绝

**根因链与修复**：触发：构造带非Send T的MappedMutexGuard并跨线程移动；错位：未正确绑定T: Send约束的Send impl允许非Send数据跨线程传递；后果：产生Rc引用计数数据竞争UB；修复：为MappedMutexGuard的Send impl追加T: Send约束

**unsafe与源位置**：implementation\_locus=\["lock\_api::MappedMutexGuard Send impl","lock\_api::MutexGuard::map"\]；target\_files=\["src/mutex\.rs"\]

**旧臂结果**：旧版0\.4\.1在TB、SB检查模式下复现Rc引用计数数据竞争UB，三文件全新TB重建独立复现该UB

**新臂结果**：新版0\.4\.2在编译阶段以E0277错误拒绝非法实现，非运行时通过，6项编译检查、18项合法语义校验全部通过，parking\_lot 0\.11\.0的send\_guard后端配置验证完成；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）；计数回执：\{"old\_runtime\_UB\_primary\_checks":2,"neutral\_three\_file\_old\_TB\_UB\_checks":1,"compile\_checks":6,"legal\_semantics\_passes":18,"native\_negative\_runs":0\}；repetitions\_scope=One successful recorded run per selected matrix cell; separate fresh neutral TB rebuild\. Failed/timed\-out history is preserved, not added to successful repetitions\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustflags=未记录；profile=dev；old\_UB\_models=\["Tree Borrows","Stacked Borrows"\]；target=x86\_64\-unknown\-linux\-gnu；default\_features=是；backend=\{"crate":"parking\_lot","version":"0\.11\.0","features":\["send\_guard"\]\}

**技术证据边界**：One MappedMutexGuard Send\-bound root, published parking\_lot 0\.11\.0 send\_guard backend\.

**复现harness**：batch\-evidence/B20261004\-050/batch/repair\-input\-staging\-v1/MRG\-CRATES\-LOCKAPI\-0001/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-082 metrics\-util

**身份**：MRG\-CRATES\-METRICSUTIL\-0001；crate：metrics\-util；仓库：[来源](https://github.com/metrics-rs/metrics)

**版本对**：0\.6\.2 → 0\.7\.0；原修复版本字段：0\.7\.0

**来源线索**：来源=\["[来源](https://github.com/metrics-rs/metrics/issues/190)","[来源](https://rustsec.org/advisories/RUSTSEC-2021-0113.html)","[来源](https://patch-diff.githubusercontent.com/raw/metrics-rs/metrics/pull/191.patch)"\]

**修复定位**：fix\_commit=8e6daabbc6fb14972a9db5fc94f06801b2d41c2e；fix\_commits=\["8e6daabbc6fb14972a9db5fc94f06801b2d41c2e"\]

**快照与分类**：B20260926\-031；并发与线程安全

**缺陷摘要**：metrics\-util 0\.6\.2中AtomicBucket的私有Block\<T\>无条件实现Send和Sync，允许非Sync元素跨线程暴露，0\.7\.0为其添加对应T约束修复该并发安全漏洞

**根因链与修复**：旧版本私有Block\<T\>未加约束就实现unsafe Send和Sync，触发类型系统将非Send/Sync元素误判为可跨线程传输的错位。该错位导致AtomicBucket的data\_with接口暴露非Sync元素到多线程场景。通过为Block的Send绑定T:Send、Sync绑定T:Sync即可完成修复

**unsafe与源位置**：unsafe\_locations=\["vendor/metrics\-util\-0\.6\.2/src/bucket\.rs:99 implements Send for Block\<T\> with no T bound","vendor/metrics\-util\-0\.6\.2/src/bucket\.rs:100 implements Sync for Block\<T\> with no T bound","vendor/metrics\-util\-0\.7\.0/src/bucket\.rs:101 implements Send for Block\<T\> with T: Send","vendor/metrics\-util\-0\.7\.0/src/bucket\.rs:102 implements Sync for Block\<T\> with T: Sync","both releases src/bucket\.rs public AtomicBucket\<T\> holds only tail: Atomic\<Block\<T\>\> and has no manual auto\-trait impl, so its Send/Sync are decided entirely by the Block impls"\]；implementation\_locus=\["unsafe impl Send for Block\<T\>","unsafe impl Sync for Block\<T\>","AtomicBucket::data\_with"\]；target\_files=\["src/bucket\.rs"\]

**旧臂结果**：metrics\-util 0\.6\.2 auto\-trait暴露编译执行3轮均exit0，安全API跨线程编译见证执行3轮均exit0，3轮限定语义Miri解释器执行全部exit0

**新臂结果**：metrics\-util 0\.7\.0对应auto\-trait编译执行3轮均exit101并触发3次E0277，安全API跨线程编译执行3轮均exit101并触发3次E0277，3轮限定语义Miri解释器执行全部exit0；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds auto\-trait\-exposure compile\-only: 0\.6\.2 exit0 and 0\.7\.0 exit101 with 3 E0277 each; 3 rounds safe\-API cross\-thread compile\-only witness: 0\.6\.2 exit0 and 0\.7\.0 exit101 with 3 E0277 each; 2 releases x 3 rounds scoped Miri semantic controls \(borrow tracking disabled, permissive provenance, exit\-leak reporting off\), 30 interpreter test executions, all exit0

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=\-Zmiri\-disable\-stacked\-borrows \-Zmiri\-permissive\-provenance \-Zmiri\-ignore\-leaks for scoped ordinary zero\-valid AtomicBucket semantic controls; crossbeam\-epoch 0\.9\.21 is incompatible on this toolchain with Tree Borrows, strict provenance, and Stacked Borrows under permissive provenance, so borrow tracking is disabled and permissive\-provenance permits its thread\-local int\-to\-pointer cast, while ignore\-leaks only silences its EBR exit\-time leak reports; all non\-aliasing interpreter UB checks remain enabled\. The B158 \-Zmiri\-tree\-borrows caliber cannot be reproduced here and the deviation is recorded explicitly in miri\-semantic\-summary\.json

**技术证据边界**：Source/release/patch evidence only; text patch execution is not Rust compilation or a runtime test\.

**复现harness**：batch\-20261109\-159/cases/MRG\-CRATES\-METRICSUTIL\-0001/harness/autotrait\_vulnerable\_compile\_positive/src/lib\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-083 reffers

**身份**：MRG\-CRATES\-REFFERS\-0001；crate：reffers；仓库：[来源](https://github.com/diwic/reffers-rs)

**版本对**：0\.6\.0 → 0\.6\.1；原修复版本字段：0\.6\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0094","CVE\-2020\-36203","GHSA\-39xg\-8p43\-h76x"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0094)","[来源](https://github.com/diwic/reffers-rs/issues/7)","[来源](https://github.com/diwic/reffers-rs/commit/6dd7ca0d50f2464df708975cdafcfaeeb6d41c66)"\]

**修复定位**：fix\_commit=[来源](https://github.com/diwic/reffers-rs/commit/6dd7ca0d50f2464df708975cdafcfaeeb6d41c66)

**快照与分类**：B20261125\-248；并发与线程安全

**缺陷摘要**：reffers 0\.6\.0的ARefs、ARefss无条件实现Send/Sync，但对应map/try\_map构造函数未为泛型V添加线程安全约束，导致安全代码可跨线程移动\!Send/\!Sync对象触发数据竞争。

**根因链与修复**：reffers 0\.6\.0中ARefs、ARefss的无条件Send/Sync impl未在对应map/try\_map构造函数处为泛型V补充合法线程安全边界，错位后允许安全代码将\!Send或\!Sync对象存入编译器认定为线程安全的包装类型中跨线程移动，最终触发不同线程间对内部对象的非原子读写数据竞争。修复在构造函数签名处为对应泛型V补全Send/Sync约束，拒绝非法调用。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/aref\.rs","function":"ARefss / ARefs auto\-trait impls","sink":"unsafe impl\<'a, U: ?Sized\> Send for ARefs\<'a, U\> \(:196\), unsafe impl\<'a, U: ?Sized\> Send for ARefss\<'a, U\> \(:206\) and unsafe impl\<'a, U: ?Sized\> Sync for ARefss\<'a, U\> \(:208\) are unconditional in both releases; 0\.6\.1 changes none of them"\},\{"file":"src/aref\.rs","function":"ARefs::map / ARefs::try\_map / ARefss::map / ARefss::try\_map","sink":"0\.6\.0 declares pub fn map\<V: ?Sized, \.\.\.\> \(:566\) and pub fn try\_map\<E, V: ?Sized, \.\.\.\> \(:578\) on ARefss and the same unbounded form on ARefs \(:518/:530\) and ARef \(:469/:484\); 0\.6\.1 adds V: ?Sized \+ Send to the ARefs pair and V: ?Sized \+ Send \+ Sync to the ARefss pair"\}\]

**旧臂结果**：0\.6\.0三个主见证双profile合计六UB/rc1；合法control与ref\_owner两类共八clean为两臂合计。

**新臂结果**：0\.6\.1原六主单元E0277/编译rc1；修复臂不执行，属编译门。完整矩阵20格为旧六UB、新六门控、八控制。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=20（保持原口径，非统一每臂重复次数）；原回执：20\_cell\_matrix\_reproduced\_in\_a\_second\_log\_directory\_with\_per\_cell\_rc\_equality\_and\_per\_cell\_diagnostic\_family\_equality\_legal\_control\_rc0\_all\_four\_on\_both\_arms\_and\_both\_profiles\_ref\_owner\_rc0\_all\_four\_ub\_old\_sync\_leak\_and\_rc\_smuggle\_and\_try\_map\_leak\_rc1\_data\_race\_on\_both\_profiles\_all\_six\_new\_defect\_cells\_rc1\_compile\_gate\_E0277\_derived\_cells\_zero

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default features on both arms; reffers declares no optional features and no build script\.；seed=Miri default \(no explicit \-Zmiri\-seed\); one deterministic configuration per cell

**技术证据边界**：三主表现来自构造函数V缺Send/Sync约束；auto\-trait impl在两release都未改，修复改变map/try\_map构造约束。0\.5\.1及更早受影响但mem::uninitialized阻断当前Miri可观测；不声称0\.6\.0唯一受影响或修复附带回归测试。

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-rfs\-old/src/bin/sync\_leak\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-084 spin

**身份**：MRG\-CRATES\-SPIN\-0001；crate：spin；仓库：[来源](https://codeberg.org/zesterer/spin)

**版本对**：0\.5\.1 → 0\.5\.2；原修复版本字段：0\.5\.2

**来源线索**：source\_prs=\["[来源](https://github.com/mvdnes/spin-rs/pull/66)"\]

**修复定位**：fix\_commits=\["0df01c9d0c5d42166dc49e903002f53978ef10e5","6d1c1e335998339263f651f33d34220c4bebc5c6","2aab6e058ae16f9caa3aff2a6bf2602926eb60a7","3cf5453294e7f24fbb7299681e00f5f0c5a7fbd8","ba0220287e8801d6ecff0de2199b39d2e6996989","4bda3d9e3837e90008de3a26fb0d8182fc5227ec","33b18f40fef77b22d52b5a623136a68c4f9a6073"\]；source\_prs=\["[来源](https://github.com/mvdnes/spin-rs/pull/66)"\]

**快照与分类**：B20260922\-009；并发与线程安全

**缺陷摘要**：spin 0\.5\.1的RwLock因使用Relaxed内存序读写锁状态，缺失同步屏障导致多线程并发访问受保护数据时出现确定性数据竞争，升级至0\.5\.2改用folly RWSpinLock的Acquire/Release原子协议后问题修复

**根因链与修复**：触发：spin 0\.5\.1的RwLock::write/read以Ordering::Relaxed读写锁字与读者计数，仅通过单一位完成CAS更新；错位：缺失同步屏障无法为受保护的非原子数据建立happen\-before关系；后果：多线程并发持有RwLock读写访问触发数据竞争UB；修复：改用三协议位的folly RWSpinLock，读写操作分别使用Acquire/Release内存序，建立正确同步关系

**unsafe与源位置**：未记录

**旧臂结果**：spin 0\.5\.1在默认Stacked Borrows Miri环境下5/5触发多线程读写锁数据竞争UB

**新臂结果**：spin 0\.5\.2相同工作负载下5/5运行正常无数据竞争，全部返回rc0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=5（保持原口径，非统一每臂重复次数）

**环境与profile**：空MIRIFLAGS，Stacked Borrows默认模式，单线程合法控制，无外部依赖，运行于用户/网络隔离离线构建环境，未启用特殊禁用检查配置

**技术证据边界**：16 default Stacked Borrows Miri runs with empty MIRIFLAGS under unshare user/net isolation and offline builds \(spin has zero external dependencies, so no registry/vendor closure exists\) against checksum\-verified published archives: 0\.5\.1 multi\-thread race x5 \(all Miri data\-race Undefined Behavior\), 0\.5\.2 identical race x5 \(all clean rc0\), plus single\-threaded legal control x3 on each endpoint \(all clean rc0\)\. Runtime differential: 0\.5\.1 Relaxed lock observation lets guarded access overlap across threads and Miri reports a data race on the protected u64; 0\.5\.2 folly design with Acquire/Release orders restores mutual exclusion and the same workload is race\-free\. Receipts: b214\-preparation\.json, b214\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B214\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261119\-214/runtime/probe\-051/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：unsafe与源位置、repair input是否已入包

### A\-085 thread\_local

**身份**：MRG\-CRATES\-THREADLOCAL\-0001；crate：thread\_local；仓库：[来源](https://github.com/Amanieu/thread_local-rs)

**版本对**：1\.1\.3 → 1\.1\.4；原修复版本字段：1\.1\.4

**来源线索**：来源=\["[来源](https://github.com/Amanieu/thread_local-rs/issues/33)","[来源](https://github.com/Amanieu/thread_local-rs/pull/34)","[来源](https://rustsec.org/advisories/RUSTSEC-2022-0006.html)","[来源](https://github.com/Amanieu/thread_local-rs/pull/34.patch)"\]

**修复定位**：fix\_commit=3d69afaab242fc1dd3a0658eb363b2df5e02fcd6；fix\_commits=\["3d69afaab242fc1dd3a0658eb363b2df5e02fcd6","ebf8b45fa2b427ede21b75d263a8c99150526dd1"\]

**快照与分类**：B20260924\-025；并发与线程安全

**缺陷摘要**：并发共享迭代器用Relaxed序读取桶指针，未与插入端Release存储同步，可能发布未初始化内容的桶指针，触发明确数据竞争UB

**根因链与修复**：迭代器路径以Relaxed序加载插入端用Release序存储的桶指针，未形成必需的同步关系，导致迭代器可能获取指向未初始化内容的桶指针，随后直接解引用触发数据竞争UB，修复替换为Acquire序建立正确同步

**unsafe与源位置**：implementation\_locus=\["thread\_local::RawIter::next","thread\_local::ThreadLocal::insert"\]；target\_files=\["src/lib\.rs"\]

**旧臂结果**：thread\_local 1\.1\.3版本下shared iter/get\_or在TB/SB的seed0/seed1共4个检测点直接触发数据竞争UB，独立三份文件旧版本TB重构建可复现该直接UB

**新臂结果**：thread\_local 1\.1\.4根修复版本所有对应Miri运行正常完成，共8次运行正常退出0，编译检查通过，语义校验全量合规

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）；计数回执：\{"old\_runtime\_UB\_primary\_checks":4,"neutral\_three\_file\_old\_TB\_UB\_checks":1,"fixed\_runtime\_passes":8,"compile\_checks":3,"fresh\_compile\_checks":1,"legal\_semantics\_passes":18,"native\_legal\_passes":6,"native\_negative\_runs":0,"matrix\_runtime\_slots":30,"miri\_validation\_and\_alias\_checks\_disabled":false\}；repetitions\_scope=One recorded run per TB/SB seed0/seed1 matrix cell plus a separate fresh neutral TB seed0 rebuild; not a universal schedule proof\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustflags=未记录；profile=dev；old\_UB\_models=\["Tree Borrows","Stacked Borrows"\]；tested\_seeds=\[0,1\]；preemption\_rate=0\.1；target=x86\_64\-unknown\-linux\-gnu；default\_features=是；miri\_validation\_and\_alias\_checks\_disabled=否；data\_race\_or\_weak\_memory\_disabled=否

**技术证据边界**：One RawIter bucket\-pointer publication\-order root\. Finite tested schedules, not complete weak\-memory or generic thread\-safety proof\.

**复现harness**：batch\-evidence/B20261005\-054/repair\-input\-staging\-v1/MRG\-CRATES\-THREADLOCAL\-0001/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-086 ticketed\_lock

**身份**：MRG\-CRATES\-TICKETEDLOCK\-0001；crate：ticketed\_lock；仓库：[来源](https://github.com/kvark/ticketed_lock)

**版本对**：0\.2\.0 → 0\.3\.0；原修复版本字段：0\.3\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0119","CVE\-2020\-36439","GHSA\-77m6\-x95j\-75r5","GHSA\-gq4h\-f254\-7cw9"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0119)","[来源](https://github.com/kvark/ticketed_lock/issues/7)"\]

**修复定位**：fix\_commit=249888d3f57aca36448aac158be7101ba401380b

**快照与分类**：B20261125\-248；并发与线程安全

**缺陷摘要**：ticketed\_lock 0\.2\.0四个unsafe impl未绑定T: Send/Sync约束，安全代码可跨线程移动锁或票据，触发Rc\<Cell\<u32\>\>数据竞争，0\.3\.0补上约束后对应程序编译被拦截

**根因链与修复**：ticketed\_lock 0\.2\.0为ReadTicket、WriteTicket、TicketedLock添加的四个unsafe Send/Sync impl均未绑定T: Send/Sync界限，允许非Send类型跨线程转移。合法安全代码将带Rc\<Cell\<u32\>\>的票据或锁移动到其他线程后，两个线程非原子操作同一份Cell或Rc引用计数。最终触发Miri诊断的数据竞争UB，0\.3\.0补上约束后相关程序被编译器拦截。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"WriteTicket\<T\>: Send impl","sink":"unsafe impl\<T\> Send for WriteTicket\<T\> \{\} \(:115\) asserts Send with no bound, so a ticket carrying Rc\<Cell\<u32\>\> may be moved to another thread and cloned there concurrently with the original thread","vulnerable\_line":115\},\{"file":"src/lib\.rs","function":"TicketedLock\<T\>: Send and Sync impls","sink":"unsafe impl\<T\> Send for TicketedLock\<T\> \{\} \(:158\) and unsafe impl\<T\> Sync for TicketedLock\<T\> \{\} \(:159\) assert both auto traits with no bound, so the lock itself may cross a thread boundary and hand its payload to a second thread while the first still holds a clone","vulnerable\_line":158\},\{"file":"src/lib\.rs","function":"ReadTicket\<T\>: Send impl","sink":"unsafe impl\<T\> Send for ReadTicket\<T\> \{\} \(:53\) is unbounded in the same way and is bounded by the same fix \(:58\); it is source\-inspected here, not independently runtime\-exercised, so no runtime result of its own is claimed","vulnerable\_line":53\}\]

**旧臂结果**：0\.2\.0版本两个测试用例均触发解释器未定义行为：send\_ticket用例为Rc引用计数非原子读写数据竞争，lock\_send用例为Cell跨线程非原子突变数据竞争，两个用例在debug、release双profile下均返回rc1；合法控制用例运行返回rc0

**新臂结果**：0\.3\.0版本两个测试用例均触发编译门：send\_ticket用例报E0614编译错误，lock\_send用例报两次E0277编译错误，双profile下均返回rc1；合法控制用例运行返回rc0；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=12（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\_2\_0\_send\_ticket\_rc1\_interpreter\_UB\_data\_race\_on\_Rc\_refcount\_both\_profiles\_vulnerable\_0\_2\_0\_lock\_send\_rc1\_interpreter\_UB\_data\_race\_between\_the\_two\_Cell\_mutations\_both\_profiles\_fixed\_0\_3\_0\_send\_ticket\_rc1\_compile\_gate\_E0614\_both\_profiles\_fixed\_0\_3\_0\_lock\_send\_rc1\_compile\_gate\_E0277\_twice\_both\_profiles\_legal\_control\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default\-features = false on both arms, so no optional feature is enabled on the path that reaches either defect; the four harness packages differ only in the ticketed\_lock path dependency version \(0\.2\.0 vs 0\.3\.0\) and the bin \(legal\_control vs send\_ticket vs lock\_send\), with old/new bin sources byte\-identical within each arm；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API\-reachable data races on pinned x86\_64 default Stacked Borrows via two independent manifestations of the missing T: Send bound, realized on the vulnerable arm in both profiles and both bins, and rejected on the fixed arm in both profiles and both bins, plus a single\-threaded control that isolates the pipeline from both defects and four derived runs outside the cell count that pin the bound directly; the record does not claim whole\-crate UB absence, does not runtime\-exercise the ReadTicket/Sync pair, and does not prove first\-fixed\-release status for any version other than 0\.3\.0

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-tl\-ub\-old/src/bin/send\_ticket\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-087 tokio

**身份**：MRG\-CRATES\-TOKIO\-0002；crate：tokio；仓库：[来源](https://github.com/tokio-rs/tokio)

**版本对**：1\.44\.1 → 1\.44\.2；原修复版本字段：1\.44\.2

**来源线索**：alias\_ids=\["RUSTSEC\-2025\-0023"\]；advisory\_urls=\["[来源](https://github.com/tokio-rs/tokio/pull/7232)","[来源](https://rustsec.org/advisories/RUSTSEC-2025-0023)"\]；fix\_pr=[来源](https://github.com/tokio-rs/tokio/pull/7232)

**修复定位**：fix\_pr=[来源](https://github.com/tokio-rs/tokio/pull/7232)

**快照与分类**：B20260921\-003；并发与线程安全

**缺陷摘要**：tokio 1\.44\.1的broadcast Receiver对Send\+\!Sync的T执行并行clone时，共享非Sync状态无足够同步引发数据竞争，1\.44\.2通过将槽的RwLock替换为Mutex序列化clone调用修复问题

**根因链与修复**：并行克隆两个Receiver时，tokio 1\.44\.1的槽结构使用RwLock\<Slot\<T\>\>保护UnsafeCell中的值，未对非Sync T的并发克隆操作做同步。该错位导致两个线程同时对同一非Sync值执行非原子读写，触发Miri检测到的数据竞争未定义行为。修复后将槽的RwLock替换为Mutex，让克隆调用通过互斥锁序列化，消除并发访问冲突。

**unsafe与源位置**：unsafe\_locations=\["vendor/tokio\-1\.44\.1/src/sync/broadcast\.rs Slot\.val stored in UnsafeCell\<Option\<T\>\> behind RwLock\<Slot\<T\>\>","vendor/tokio\-1\.44\.1/src/sync/broadcast\.rs RecvGuard built from an RwLock read guard with clone\_value at broadcast\.rs:1709 calling T::clone concurrently on a non\-Sync value","vendor/tokio\-1\.44\.2/src/sync/broadcast\.rs slot changed to Mutex\<Slot\<T\>\> and RecvGuard holds a MutexGuard","vendor/tokio\-1\.44\.2/src/sync/broadcast\.rs Slot\.val is plain Option\<T\> and clone uses synchronized val\.clone\(\)"\]；source\_locator\_hints=\[\{"file":"tokio/src/sync/broadcast\.rs"\}\]

**旧臂结果**：tokio 1\.44\.1并行Send\+\!Sync克隆场景下触发非原子数据竞争未定义行为，3轮Miri检测均返回rc1，存在位于tokio::sync::broadcast::RecvGuard::clone\_value内的UB

**新臂结果**：tokio 1\.44\.2通过将槽的RwLock替换为Mutex序列化克隆调用，相同并行场景下3轮Miri检测均返回rc0，无未定义行为与内存泄漏诊断

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3 rounds x 4 harness projects\. Compile\-only cargo build: 12/12 invocations rc0 with warnings only and zero hard errors on both releases\. Formal default\-Stacked\-Borrows Miri with empty MIRIFLAGS: 6 serial semantic\-control invocations \(single thread, two Receivers\) all rc0; vulnerable 1\.44\.1 parallel Send\+\!Sync clone 3/3 rc1 with a non\-atomic data\-race Undefined Behavior in RecvGuard::clone\_value; fixed 1\.44\.2 same parallel harness 3/3 rc0 with no Undefined Behavior or leak diagnostic because Mutex guards serialize the clone calls\.

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miriflags=empty MIRIFLAGS = toolchain default Stacked Borrows; data\-race detector and weak\-memory emulation retained; no tree\-borrows/disable\-stacked\-borrows/permissive\-provenance/ignore\-leaks/seed/preemption flag in formal runs；rustflags=未记录

**技术证据边界**：仅针对tokio同步broadcast通道的跨Receiver守卫克隆Send\+\!Sync值场景的运行时健全性差分验证，不覆盖其他功能场景，证据为技术A候选未进入全局去污染最终集合

**复现harness**：batch\-20261110\-163/cases/MRG\-CRATES\-TOKIO\-0002/harness/race\_notsync\_v1441/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=否

**本条缺失项**：无

---

## 析构与panic安全

所有权与状态提交在析构、忘记迭代器和panic展开窗口中的一致性。

### A\-088 aligned\_box

**身份**：MRG\-CRATES\-ALIGNEDBOX\-0001；crate：aligned\_box；仓库：[来源](https://github.com/michaellass/aligned_box.git)

**版本对**：0\.3\.0 → 0\.3\.1；原修复版本字段：0\.3\.1

**来源线索**：advisory\_id=RUSTSEC\-2026\-0282；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0282.html)"\]

**修复定位**：fix\_commit=a9bce30644a995522e2ace9e40415112f05536de；fix\_commits=\["4749180fed4b737b2972644af848fdd9ad859516","a9bce30644a995522e2ace9e40415112f05536de"\]

**快照与分类**：B20261025\-104；析构与panic安全

**缺陷摘要**：AlignedBox\<\[T\]\>的realloc\_with\_default在缩容重分配时，元素析构发生panic会触发二次释放，修复后对应版本通过PoC与后panic恢复语义验证

**根因链与修复**：触发：缩容重分配过程中丢弃尾部元素时遇到元素析构panic。错位：panic展开时容器仍持有旧分配的所有权，未将新分配的Box提交回容器。后果：容器析构时重建旧Box所有权，对已部分释放的内存执行二次释放。修复：通过修复确保panic路径下旧分配不会被重复析构释放

**unsafe与源位置**：implementation\_locus=aligned\_box/src/lib\.rs:274\-296, function aligned\_box::AlignedBox\<\[T\]\>::realloc\_with\_default, shrink tail element destruction loop prior to new Box commit to self\.container

**旧臂结果**：0\.3\.0在TB/SB、种子0/1/2的目标PoC共六次UAF。

**新臂结果**：发布0\.3\.1与PR6有界ShrinkGuard回移植的PoC合计12次通过，正常语义18次、panic后恢复语义12次通过；计数不是仅发布新臂独占。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：toolchain=nightly\-2026\-09\-09；target=x86\_64\-unknown\-linux\-gnu；profile=release \(Miri interprets MIR\)；models=\["tree\_borrows","stacked\_borrows"\]；seeds=\[0,1,2\]；lint\_compatibility=\-A dangerous\_implicit\_autorefs applied uniformly to compile pre\-2024 published sources without rewriting production code; no Miri validity, borrow, leak, or isolation check disabled

**技术证据边界**：Safe aligned\_box 0\.3\.0 realloc\_with\_default shrink drops tail elements; a user Drop panic leaves self\.container owning partially destroyed elements, then dropping the container produces a target Miri use\-after\-free\. Published 0\.3\.1 and old plus a bounded PR6 ShrinkGuard backport pass the identical PoC and post\-panic recovery semantics\.

**复现harness**：evaluator\-v3/old/tests/b104\_poc\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=否

**本条缺失项**：无

### A\-089 array\-init\-cursor

**身份**：MRG\-CRATES\-ARRAYINITCURSOR\-0001；crate：array\-init\-cursor；仓库：[来源](https://github.com/planus-org/planus)

**版本对**：0\.2\.0 → 0\.2\.1；原修复版本字段：0\.2\.1

**来源线索**：advisory\_id=RUSTSEC\-2025\-0019；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2025-0019.html)"\]；fix\_pr=[来源](https://github.com/planus-org/planus/pull/294)

**修复定位**：fix\_commit=fc0304909df148fc8849d15fc1d5419ece4fdeb0；fix\_pr=[来源](https://github.com/planus-org/planus/pull/294)

**快照与分类**：B20260923\-019；析构与panic安全

**缺陷摘要**：array\-init\-cursor 0\.2\.0的Cursor对实现Drop的类型不健全，write\_impl执行时转移值所有权到MaybeUninit后再丢弃原始本地值，触发非Copy值的二次析构double\-drop问题

**根因链与修复**：触发：调用Cursor的write\_impl写入非Copy且带Drop实现的数组类型值；错位：通过ptr::read将值所有权转移至MaybeUninit存储后，仍显式丢弃原始本地变量；后果：同一值的析构函数被运行两次，产生double\-drop未定义行为；修复：调整write\_impl逻辑不再丢弃已转移所有权的原始本地值，消除二次析构

**unsafe与源位置**：implementation\_locus=array\-init\-cursor crate, write\_impl function in crates/array\-init\-cursor/src/lib\.rs

**旧臂结果**：array\-init\-cursor 0\.2\.0在Tree Borrows和Stacked Borrows双模型下各3/3触发悬垂box使用后释放UB

**新臂结果**：array\-init\-cursor 0\.2\.1单块修复版本在双模型下各3/3全部通过，相同触发场景无UB

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；repetition\_scope=Same PoC three times for each endpoint and borrow model; default Miri seed only, not multi\-seed coverage\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；target=x86\_64\-unknown\-linux\-gnu；profile=debug；RUSTFLAGS=\-A dangerous\_implicit\_autorefs \-A invalid\_reference\_casting；features=default; no third\-party dependencies

**技术证据边界**：One ownership\-transfer root in write\_impl; destructor\-count assertion is semantic evidence, while dangling\-box UB comes from Miri\. Client assumes initialization only after the documented finish postcondition\.

**复现harness**：cases/MRG\-CRATES\-ARRAYINITCURSOR\-0001/validation/isolated/harnesses/array\-init\-cursor\-old/src/bin/trigger\_drop\_ownership\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=是

**本条缺失项**：无

### A\-090 arrow2

**身份**：MRG\-CRATES\-ARROW2\-0001；crate：arrow2；仓库：[来源](https://github.com/jorgecarleitao/arrow2)

**版本对**：0\.9\.1 → 0\.9\.2；原修复版本字段：0\.9\.2

**来源线索**：来源=\["[来源](https://github.com/jorgecarleitao/arrow2/issues/880)","[来源](https://github.com/jorgecarleitao/arrow2/pull/882)","[来源](https://github.com/jorgecarleitao/arrow2/pull/882.patch)"\]

**修复定位**：fix\_commit=5f8e17b1c144e49d244e4e15b985ffa498c4edef；fix\_commits=\["5f8e17b1c144e49d244e4e15b985ffa498c4edef"\]

**快照与分类**：B20260924\-024；析构与panic安全

**缺陷摘要**：arrow2 0\.9\.1派生的Clone为FFI\_ArrowArray生成安全实现，字节复制含所有权的指针与释放回调，克隆后两次析构触发重复释放悬垂指针UB，0\.9\.2移除Clone派生以编译拒绝该操作

**根因链与修复**：首先通过export\_array\_to\_c将存活的FFI\_ArrowArray写入零初始化槽，其private\_data为Box into\_raw得到的裸指针，release绑定C释放回调。调用自动派生的safe clone后生成两个指向同一所有权资源的实例。第一个实例析构时释放对应内存，克隆的实例析构时对已释放的悬垂指针重复调用释放回调触发UB，修复为移除Clone派生使clone调用编译失败。

**unsafe与源位置**：implementation\_locus=\["src/ffi/ffi\.rs::Ffi\_ArrowArray::clone \(derive\)","src/ffi/ffi\.rs::Drop for Ffi\_ArrowArray","src/ffi/mod\.rs::export\_array\_to\_c"\]；target\_files=\["src/ffi/ffi\.rs","src/ffi/mod\.rs"\]

**旧臂结果**：0\.9\.1版本下8次运行均触发FFI Clone重复释放Stacked BorrowsUB，无编译阻断

**新臂结果**：0\.9\.2版本3次运行均触发E0599编译拒绝，移除Clone方法后合法单导出单释放控制路径运行干净；原负例修复臂不执行，属编译门。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）

**环境与profile**：空MIRIFLAGS，启用默认Stacked Borrows，未启用树借用、未忽略泄漏，unshare用户/网络隔离离线执行，无sys/cc等外部依赖包，无自定义构建脚本

**技术证据边界**：19 cargo\-miri invocations with empty MIRIFLAGS under unshare user/net isolation via cargo miri run \-\-offline: 16 reach runtime Miri and 3 stop at compile rejection\. Counts: 8 old 0\.9\.1 FFI Clone double\-free Stacked Borrows UB, 3 new 0\.9\.2 E0599 compile rejections \(Clone removed\), and 8 clean legal single\-export/single\-drop controls \(4 per endpoint\)\. The reaper\-safe authoritative harness snapshot is checkpoint\-v1/b234\-harness: probe\-a291/probe\-a292 each hold Cargo\.toml, Cargo\.lock and src/bin/ffi\_clone\.rs \+ ffi\_single\.rs \(the two bins are byte\-identical across endpoints\) and depend on the pristine sources via path = \.\./sources/arrow2\-\<ver\> with default\-features = false and no git/registry rewrite\. This is an authorized unsafe\-entry harness \(gate expansion \#1\): forbid\(unsafe\_code\) is intentionally absent and each bin contains exactly two unsafe \{\} blocks wrapping only the public export\_array\_to\_c and MaybeUninit zeroed/assume\_init calls; there is no hand\-rolled pointer arithmetic and the output slot is zeroed per the Arrow C Data Interface contract\. Each endpoint closure is pure Rust \(arrow2 plus 11 third\-party crates: autocfg, bytemuck, bytemuck\_derive, chrono, hash\_hasher, num\-traits, proc\-macro2, quote, simdutf8, syn, unicode\-ident\) with no \-sys/cc/libloading package, no links attribute and no arrow2 build\.rs; the extern "C" items are Arrow C\-interface callback type declarations with no \#\[link\] and the double\-free body executes entirely Rust\-side, so native candidate execution is 0\. All 575 production files per endpoint are byte\-identical to the checksum\-verified fresh acquisition archive\. Receipts: b234\-preparation\.json, b234\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B234\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：未记录

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：复现harness、api\_contract\_change

### A\-091 byte\_struct

**身份**：MRG\-CRATES\-BYTESTRUCT\-0001；crate：byte\_struct；仓库：[来源](https://github.com/wwylele/byte-struct-rs)

**版本对**：0\.6\.0 → 0\.6\.1；原修复版本字段：0\.6\.1

**来源线索**：来源=\["[来源](https://github.com/wwylele/byte-struct-rs/issues/1)"\]

**修复定位**：fix\_commit=a535678377de12bc6bc22620c5f59bcc1369f76f；fix\_commits=\["a535678377de12bc6bc22620c5f59bcc1369f76f"\]

**快照与分类**：B20260923\-022；析构与panic安全

**缺陷摘要**：byte\_struct 0\.6\.0的byte\_struct\_array\!宏用mem::uninitialized创建数组再逐槽写入，元素读取panic时未初始化槽进入drop触发UB，0\.6\.1改用Vec收集后转数组修复该问题。

**根因链与修复**：反序列化宏通过mem::uninitialized创建未初始化数组，循环逐槽执行ptr::write写入元素；若某元素读取触发panic，未写入的槽持未初始化数据进入drop语义引发UB。修复改用\(0\.\.N\)\.map\(\)\.collect::\<Vec\<\_\>\>\(\)\.try\_into\(\)，panic unwind时仅Vec持有已初始化元素，无未初始化值泄漏。

**unsafe与源位置**：implementation\_locus=byte\_struct 0\.6\.0 src/lib\.rs byte\_struct\_array\! read\_bytes\_default\_le and read\_bytes\_default\_be

**旧臂结果**：byte\_struct 0\.6\.0的array\!阅读器使用std::mem::uninitialized配合顺序ptr::write构造返回数组，6次安全公开API反向用例运行中全部触发未初始化值相关未定义行为

**新臂结果**：byte\_struct 0\.6\.1将上述实现替换为Vec收集加TryInto模式，相同畸形输入触发catch\_unwind可观测的安全panic，返回码0且无未定义行为，6次反向用例运行全部符合预期

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）

**环境与profile**：默认Stacked Borrows Miri，MIRIFLAGS为空，采用非共享用户/网络隔离，离线锁定构建，通过校验和 gated crates\.io下载8个vendored闭包依赖项，使用校验和验证的已发布归档

**技术证据边界**：24 default Stacked Borrows Miri runs with empty MIRIFLAGS \(four harness binaries x two endpoints x three repetitions\) under unshare user/net isolation and offline locked builds with checksum\-verified published archives and an eight\-crate vendored closure acquired through checksum\-gated crates\.io downloads in a separate non\-execution phase\. Runtime differential: 0\.6\.0 byte\_struct\_array\! readers construct the return array with std::mem::uninitialized plus sequential ptr::write, and Miri reports invalid uninitialized\-value Undefined Behavior in 6/6 safe public\-API negative runs\. 0\.6\.1 replaces the pattern with Vec collect plus TryInto; the same malformed input triggers a catch\_unwind\-observed safe panic with rc0 and no UB in 6/6 runs\. Scalar u16 round\-trip legal controls are clean rc0 on both endpoints in 12/12 runs\. Receipts: b204\-preparation\.json, b204\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B204\-gate\-lift\-confirmation\-receipt\.json, archive\-equivalence\.json\.

**复现harness**：batch\-20261119\-204/runtime/harness\-0\.6\.0/src/bin/negative\_le\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-092 circular\-buffer

**身份**：MRG\-CRATES\-CIRCULARBUFFER\-0001；crate：circular\-buffer；仓库：[来源](https://github.com/andreacorbellini/rust-circular-buffer)

**版本对**：2\.0\.0 → 2\.0\.1；原修复版本字段：2\.0\.1

**来源线索**：advisory\_id=RUSTSEC\-2026\-0256；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0256.html)"\]

**修复定位**：原始修复来源：[来源](https://github.com/andreacorbellini/rust-circular-buffer/compare/v2.0.0...v2.0.1.diff)；包内补丁：\["official/v2\.0\.0\-v2\.0\.1\.diff", "review/b096\-minimum\-fix\-metadata\-before\-drop\-v1\.diff"\]

**快照与分类**：B20260923\-017；析构与panic安全

**缺陷摘要**：circular\_buffer库2\.0\.0的clear、truncate、extend等方法在提交start/size元数据前丢弃元素，panic unwind后已丢弃元素仍处于存活状态引发不健全

**根因链与修复**：触发：调用受影响方法时元素丢弃过程发生panic；错位：丢弃操作在更新缓冲区start/size元数据前执行；后果：unwind路径下已丢弃元素仍被标记为合法存活，后续操作可重复访问；修复：调整执行顺序，先提交元数据再执行元素丢弃

**unsafe与源位置**：implementation\_locus=circular\-buffer 2\.0\.0 src/lib\.rs: existing unsafe drop\_range helper and truncate\_back/truncate\_front callers; clear aliases truncate\_back\(0\), extend\_from\_slice routes eviction through truncate\_front/clear\. B096 corrects earlier wording: drop\_range already existed in 2\.0\.0\.

**旧臂结果**：2\.0\.0默认release Miri为八个真实UB条目及一个生命周期通过；原生终止现象只是辅助描述，不冒充Miri UB证据。

**新臂结果**：最小修复与发布2\.0\.1各九项Miri、九项原生测试通过；12个上游命令通过。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）

**环境与profile**：默认release模式Miri运行，原生abort模式支持验证

**技术证据边界**：One existing root C\-to\-technical\-A promotion\. Old default release Miri 8 UB \+ 1 lifecycle pass; minimum\-fix and published 2\.0\.1 9/9 Miri \+ 9/9 native pass; 12 upstream commands pass\. Native aborts support only\. V1 shared\-target attribution excluded\.

**复现harness**：endpoints/old\-published\-2\.0\.0\-evaluator\-v1/tests/miragent\_b096/miragent\_b096\_clear\_contiguous\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-093 containers

**身份**：MRG\-CRATES\-CONTAINERS\-0001；crate：containers；仓库：[来源](https://github.com/strake/containers.rs)

**版本对**：0\.9\.10 → 0\.9\.11；原修复版本字段：0\.9\.11

**来源线索**：来源=\["[来源](https://rustsec.org/advisories/RUSTSEC-2021-0010.html)","[来源](https://github.com/strake/containers.rs/issues/2)"\]

**修复定位**：fix\_commit=7389a24d84ee7ff1d60dc87270882897679c4afa；fix\_commits=\["7389a24d84ee7ff1d60dc87270882897679c4afa"\]

**快照与分类**：B20260923\-023；析构与panic安全

**缺陷摘要**：containers 0\.9\.10的util::mutate在用户闭包panic时发生已有值替换双重drop，经Miri验证为UB，0\.9\.11用AbortOnDrop防护unwind后终止进程，消除UB

**根因链与修复**：触发：在util::mutate中通过ptr::read移出所有者值，若用户闭包发生panic；错位：原槽位仍将自身视为该值的所有者，未撤销析构调度；后果：同一堆分配被先后两次drop触发UB，修复用abort\_on\_unwind包裹闭包，panic时直接终止进程避免双重drop

**unsafe与源位置**：implementation\_locus=\["src/util/mod\.rs::mutate","src/util/mod\.rs::mutate2","src/collections/b\_tree\.rs::BTree::insert\_with"\]；target\_files=\["src/util/mod\.rs"\]

**旧臂结果**：containers 0\.9\.10的客户端util变更触发双重释放UAF，5次反向用例运行全部出现未定义行为且返回码1

**新臂结果**：containers 0\.9\.11触发已定义的AbortOnDrop中止行为，无未定义行为，5次反向用例运行全部返回码1，合法良性对照用例两端点各3次运行全部干净返回码0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=5（保持原口径，非统一每臂重复次数）

**环境与profile**：默认Stacked Borrows Miri，MIRIFLAGS为空，非共享用户/网络隔离，cargo miri run \-\-offline，工具链为nightly\-2025\-08\-01，应用最小工具链兼容补丁，无FFI操作

**技术证据边界**：16 default Stacked Borrows Miri runs with empty MIRIFLAGS under unshare user/net isolation and cargo miri run \-\-offline against checksum\-verified published archives \(the 10 external pure\-Rust dependency packages, identical on both endpoints, are pinned in Cargo\.lock after an online fetch; build\.rs only sets RUSTC\_BOOTSTRAP, no FFI\)\. A minimal toolchain\-portability patch \(drop removed feature\(const\_fn\), gate collections out under the probe feature, register the additive probe\) lets this 2020 no\_std crate compile on nightly\-2025\-08\-01; the defect\-bearing util/mod\.rs is byte\-identical to the archive on both versions\. Distribution: 0\.9\.10 negative x5 all double\-drop use\-after\-free Undefined Behavior rc1; 0\.9\.11 negative x5 all defined abort \(AbortOnDrop\), no UB, rc1; legal benign control x3 per endpoint all clean rc0\. Receipts: b219\-preparation\.json, b219\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B219\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261121\-219/runtime/b219\-harness/probe\-c0910/src/bin/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-094 futures\-util

**身份**：MRG\-CRATES\-FUTURESUTIL\-0002；crate：futures\-util；仓库：[来源](https://github.com/rust-lang/futures-rs)

**版本对**：0\.3\.30 → 0\.3\.31；原修复版本字段：0\.3\.31

**来源线索**：来源=\["[来源](https://github.com/rust-lang/futures-rs/issues/2863)","[来源](https://github.com/rust-lang/futures-rs/pull/2886)","[来源](https://patch-diff.githubusercontent.com/raw/rust-lang/futures-rs/pull/2886.patch)"\]

**修复定位**：fix\_commit=8b678f40fedd9e4c6c925a6d4a7ebce8adb3c4a1；fix\_commits=\["8b678f40fedd9e4c6c925a6d4a7ebce8adb3c4a1","f7464a40a1d798ce6ef29d5a5b32892247689737"\]

**快照与分类**：B20260924\-024；析构与panic安全

**缺陷摘要**：futures\-util 0\.3\.30的FuturesUnordered在释放任务时，若future析构panic会跳过forget调用，导致已被就绪队列持有原始指针的任务被释放，触发use\-after\-free UB，0\.3\.31通过ManuallyDrop和 unwind泄漏防护修复

**根因链与修复**：release\_task执行时先将任务标记入队再丢弃future，若future析构触发panic，unwind跳过mem::forget所有权转移步骤，导致任务Arc强引用归零，就绪MPSC队列持有的原始指针指向已释放的任务，后续就绪队列析构时执行指针算术触发悬空指针UB；修复后先用ManuallyDrop持有Arc再丢弃future，unwind时泄漏队列内存避免UB

**unsafe与源位置**：implementation\_locus=\["src/stream/futures\_unordered/mod\.rs::FuturesUnordered::release\_task","src/stream/futures\_unordered/mod\.rs::Drop for FuturesUnordered","src/stream/futures\_unordered/ready\_to\_run\_queue\.rs"\]；target\_files=\["src/stream/futures\_unordered/mod\.rs","src/stream/futures\_unordered/ready\_to\_run\_queue\.rs"\]

**旧臂结果**：0\.3\.30版本下8次运行均触发futures\_unordered panic unwind就绪队列释放后使用UB，生成悬空任务指针

**新臂结果**：0\.3\.31版本下8次运行无UB，捕获预期panic并保留队列泄漏提示，4次每端点的合法控制路径全部干净，未启用忽略泄漏配置

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）

**环境与profile**：空MIRIFLAGS，启用默认Stacked Borrows，unshare用户/网络隔离离线执行，纯Rust闭包无外部编译依赖包，通过锁定对应版本futures\-task规避E0310编译问题

**技术证据边界**：24 default Stacked Borrows Miri runs with empty MIRIFLAGS under unshare user/net isolation via cargo miri run \-\-offline; there is no compile\-rejection arm because both endpoints compile and the difference is runtime soundness\. Counts: 8 old\-endpoint use\-after\-free UB, 8 new\-endpoint zero\-UB runs that still panic and report the intentional queue memory leak \(proving ignore\-leaks stayed off\), and 8 clean legal controls \(4 per endpoint\)\. Each endpoint closure is pure Rust with 5 external registry packages \(futures\-core, futures\-task pinned to the matching 0\.3\.30/0\.3\.31 generation, slab, pin\-project\-lite, pin\-utils\), no \-sys/cc/ring/cmake package, no build\.rs and zero foreign\-function/ABI errors\. The same\-generation pin is required because the resolver\-default futures\-task 0\.3\.34 adds a W: 'static bound to waker\_ref that fails the 0\.3\.30 Task\<Fut\> with E0310; this is handled only in the external lockfile, never in production source\. Every futures\-util production file used by the harness is byte\-identical to the checksum\-verified fresh archive, and the two external harness sources are byte\-identical across probes with forbid\(unsafe\_code\) and zero real unsafe items\. Receipts: b228\-preparation\.json, b228\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B228\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261122\-228/runtime/b228\-harness/probe\-fu330/src/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-095 hashbrown

**身份**：MRG\-CRATES\-HASHBROWN\-0002；crate：hashbrown；仓库：[来源](https://github.com/rust-lang/hashbrown)

**版本对**：0\.16\.1 → 0\.17\.0；原修复版本字段：0\.17\.0

**来源线索**：fix\_pr=[来源](https://github.com/rust-lang/hashbrown/pull/710)；source\_prs=\["[来源](https://github.com/rust-lang/hashbrown/pull/710)"\]

**修复定位**：fix\_commit=6cb0eb5c55140e110ca30da1138ca763f6cebc47；fix\_commits=\["6cb0eb5c55140e110ca30da1138ca763f6cebc47"\]；fix\_pr=[来源](https://github.com/rust-lang/hashbrown/pull/710)；source\_prs=\["[来源](https://github.com/rust-lang/hashbrown/pull/710)"\]

**快照与分类**：B20260921\-005；析构与panic安全

**缺陷摘要**：hashbrown 0\.16\.1中带unwind守卫的原地rehash在BuildHasher触发panic后，非Drop值的DELETED槽清理与items计数未同步完成，恢复的迭代器读取堆分配边界外内存触发OOB。

**根因链与修复**：原地rehash触发panic时，旧版本的unwind守卫仅在drop函数存在时才执行DELETED槽清理与items计数递减，非Drop值场景下哈希表控制位与逻辑长度不一致。后续从panic中恢复的迭代器依据不一致的状态推进，最终读取到堆分配的边界之外。修复后无条件遍历所有DELETED槽，按需执行drop、统一递减items计数再重新计算剩余可迭代槽位。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/control/group/generic\.rs","function":"Group::load\_aligned","line":84,"sink":"ptr::read\(ptr\.cast\(\)\) performs an 8\-byte read at/beyond the 4360\-byte allocation"\},\{"file":"src/raw/mod\.rs","function":"RawIterRange::next\_impl","line":3666,"role":"recovered HashMap iterator advances using inconsistent post\-unwind table state"\},\{"file":"src/raw/mod\.rs","rehash\_guard":"cleanup guard gated DELETED slot/items repair on Some\(drop\), leaving non\-Drop values unrepaired"\}\]

**旧臂结果**：检测到旧版本0\.16\.1存在Tree Borrows下的内存访问越界UB，重复3次可复现，Stacked Borrows下单次对比也确认旧版本存在UB，3个语义测试用例在两个版本均运行通过

**新臂结果**：新版本0\.17\.0下对应UB已消除，Tree Borrows与Stacked Borrows检查均未检出该越界异常

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：tree\_borrows\_oldUB\_fixed0\_repeated3; semantic\_3\_pass\_both\_releases; stacked\_borrows\_oldUB\_fixed0\_single\_comparison

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustc=rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；miri=miri 0\.1\.0 \(86a49fd71f 2026\-01\-14\)；cargo=cargo 1\.94\.0\-nightly \(6d1bd93c4 2026\-01\-10\)；host=x86\_64\-unknown\-linux\-gnu；seed=Miri default seed; three repeats establish repeatability, not multi\-seed coverage

**技术证据边界**：safe\-API trigger on pinned x86\_64 profile only; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：cases/MRG\-CRATES\-HASHBROWN\-0002/harness\-hashbrown\-0\.16\.1/tests/regression\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=未记录

**本条缺失项**：api\_contract\_change、repair input是否已入包

### A\-096 heapless

**身份**：MRG\-CRATES\-HEAPLESS\-0001；crate：heapless；仓库：[来源](https://github.com/rust-embedded/heapless)

**版本对**：0\.9\.2 → 0\.9\.3；原修复版本字段：0\.9\.3

**来源线索**：来源=\["[来源](https://github.com/rust-embedded/heapless/issues/646)"\]

**修复定位**：fix\_commit=e458255075e81b3bfdd41f72bc1eb085573c4af5；fix\_commits=\["e458255075e81b3bfdd41f72bc1eb085573c4af5"\]

**快照与分类**：B20260923\-021；析构与panic安全

**缺陷摘要**：VecDeque的clear方法在元素drop过程遇用户Drop panic时未提交前后端及满占用元数据，导致后续析构重访问已销毁槽引发二次释放与释放后使用

**根因链与修复**：Deque::clear调用drop\_contents时用户Drop可panic，若front/back/full占用状态未在展开路径保持已提交，后续析构会重访已毁槽；修复保证即使Drop展开也保持正确占用状态，不将修复描述为等待所有析构成功后再更新。

**unsafe与源位置**：implementation\_locus=heapless 0\.9\.2 src/deque\.rs DequeInner::clear and Drop/drop\_contents, using OwnedVecStorage\<\[MaybeUninit\<T\>;N\]\>; non\-target pool assembly is not in the tested path\.

**旧臂结果**：0\.9\.2默认release Miri五个UAF条目、一个生命周期通过。

**新臂结果**：最小修复及发布0\.9\.3各六项Miri与六项原生测试通过；不将通过等同于没有预期panic。三个全库Miri尝试仍不支持；文档初始超时扩展重跑通过。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）

**环境与profile**：默认release模式Miri检查，其余原始flags、工具链、profile未记录

**技术证据边界**：Target\-root technical A\. Old default release Miri: five real use\-after\-free reports and one normal lifecycle pass\. Minimum fix and published 0\.9\.3: six Miri and six native passes each\. Native upstream library/integration/doc and Deque\-scoped Miri pass\. Three full\-library Miri attempts remain unsupported; two initial doc timeouts retained, extended reruns pass\.

**复现harness**：endpoints/old/tests/b097\_contiguous\_first\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-097 http

**身份**：MRG\-CRATES\-HTTP\-0001；crate：http；仓库：[来源](https://github.com/hyperium/http)

**版本对**：0\.1\.19 → 0\.1\.20；原修复版本字段：0\.1\.20

**来源线索**：来源=\["[来源](https://github.com/hyperium/http/issues/354)","[来源](https://rustsec.org/advisories/RUSTSEC-2019-0034.html)","[来源](https://patch-diff.githubusercontent.com/raw/hyperium/http/pull/357.patch)"\]

**修复定位**：fix\_commit=125e90964b1976aaab706fb1674c9e70c2eb6660；fix\_commits=\["125e90964b1976aaab706fb1674c9e70c2eb6660"\]

**快照与分类**：B20260926\-031；析构与panic安全

**缺陷摘要**：http crate HeaderMap的drain方法在迭代器被遗忘时，条目长度重置逻辑被跳过，已移出所有权的元素会被HeaderMap重复销毁，触发所有权违规UB。

**根因链与修复**：HeaderMap::drain清空索引但未修改entries\.len，Drain迭代器仅在Drop中重置该长度。若通过forget跳过Drain的析构流程，HeaderMap后续销毁时会重复释放已移出所有权的条目。修复方案将条目长度重置逻辑移至drain创建阶段，迭代器持有独立长度指针，Drop负责消耗剩余条目。

**unsafe与源位置**：implementation\_locus=\["HeaderMap::drain","Drain::next","Drain::drop"\]；target\_files=\["src/header/map\.rs"\]

**旧臂结果**：0\.1\.19版本在12个完整矩阵单元中全部触发目标所有权未定义行为，运行无通过记录

**新臂结果**：根修复后的版本12个完整矩阵单元均无所有权未定义行为，全部12次运行通过

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；计数回执：\{"complete\_stage\_counts":\{"basic\_native\_build":6,"basic\_native\_runtime":18,"basic\_miri\_runtime":36,"semantic\_harness\_build":6,"upstream\_verbatim\_native":12,"upstream\_verbatim\_miri":6,"generic\_adapted\_semantic\_runtime":72,"target\_repetition\_runtime":24,"early\_drop\_build":6,"early\_drop\_runtime":18\},"primary\_target\_matrix":\{"old":\{"complete\_cells":12,"expected\_ownership\_ub":12,"passes":0\},"rootfix":\{"complete\_cells":12,"expected\_ownership\_ub":0,"passes":12\},"new":\{"complete\_cells":12,"expected\_ownership\_ub":0,"passes":12\}\},"strict\_default\_leak\_checks":true\}；repetitions\_scope=Three complete Miri target cells per endpoint/model/profile; no independent\-seed claim\. One separate three\-input TB/release reconstruction, excluded from the 36\-cell primary matrix\. Interrupted attempts excluded from success/failure\.

**环境与profile**：toolchain=nightly\-2026\-01\-15；models=\["tree\-borrows","stacked\-borrows"\]；profiles=\["dev","release"\]；target=x86\_64\-unknown\-linux\-gnu

**技术证据边界**：One HeaderMap drain\-forget ownership root; pristine 0\.1\.19, selected twelve\-hunk PR357 map\.rs group, pristine 0\.1\.20\. Identical safe API trigger, strict default leak checks and evaluator\-only semantic regressions under pinned x86\_64 Linux nightly\.

**复现harness**：batch\-evidence/B20260929\-035/isolated/harnesses/http\-old/src/bin/drain\_forget\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-098 imbl\-sized\-chunks

**身份**：MRG\-CRATES\-IMBLSIZEDCHUNKS\-0001；crate：imbl\-sized\-chunks；仓库：[来源](https://github.com/jneem/imbl-sized-chunks)

**版本对**：0\.1\.3 → 0\.2\.0；原修复版本字段：0\.2\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0292"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0292)"\]；fix\_pr=[来源](https://github.com/jneem/imbl-sized-chunks/pull/14)

**修复定位**：fix\_pr=[来源](https://github.com/jneem/imbl-sized-chunks/pull/14)

**快照与分类**：B20261125\-248；析构与panic安全

**缺陷摘要**：imsc 0\.1\.3版本中Chunk的清除、移除方法在元素Drop panic时未先提交元数据，触发重复释放/释放后使用UB，0\.2\.0通过DropGuard包装切片先提交元数据修复该问题

**根因链与修复**：漏洞触发：元素的Drop执行过程中发生panic，错位：移除方法在执行ptr::drop\_in\_place前未先提交左/右边界或InlineArray长度元数据，后果：集合析构函数后续遍历过期的元数据范围，对已释放槽重复执行drop\_in\_place触发UB。修复逻辑：0\.2\.0用DropGuard包装切片，所有元素释放前先提交元数据。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/sized\_chunk/mod\.rs","function":"Chunk::drop","sink":"ptr::drop\_in\_place\(self\.as\_mut\_slice\(\)\) over stale left/right range","vulnerable\_line":101\},\{"file":"src/sized\_chunk/mod\.rs","function":"Chunk::clear","sink":"ptr::drop\_in\_place\(self\.as\_mut\_slice\(\)\) before left/right reset","vulnerable\_line":683\}\]

**旧臂结果**：触发未定义行为：已释放指针悬垂，double\-free后uaf，进程退出码1

**新臂结果**：无对应未定义行为，进程退出码0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=2（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_exit\_1\_fixed\_exit\_0

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；features=crate default features; harness path\-dependency, no extra features enabled；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API panic\-unwind trigger on pinned x86\_64 default Stacked Borrows only; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-imsc\-old/src/bin/double\_free\_clear\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-099 lru

**身份**：MRG\-CRATES\-LRU\-0003；crate：lru；仓库：[来源](https://github.com/jeromefroe/lru-rs.git)

**版本对**：0\.18\.1 → 0\.18\.2；原修复版本字段：0\.18\.2

**来源线索**：advisory\_urls=\["[来源](https://github.com/jeromefroe/lru-rs/issues/235)","[来源](https://github.com/jeromefroe/lru-rs/pull/238)"\]；fix\_pr=[来源](https://github.com/jeromefroe/lru-rs/pull/238)

**修复定位**：fix\_commit=2776ded569ee89a99c515bca8194f65639182c96；fix\_pr=[来源](https://github.com/jeromefroe/lru-rs/pull/238)

**快照与分类**：B20260921\-003；析构与panic安全

**缺陷摘要**：lru 0\.18\.1版本中pop时key的drop发生panic，节点未从侵入式列表分离，后续迭代访问已释放的悬挂节点触发使用后释放

**根因链与修复**：触发：调用pop弹出缓存条目时，用户自定义key的析构函数发生panic。错位：侵入式列表节点的分离操作未在panic前完成，节点仍处于链表结构中。后果\+修复：后续迭代访问链表时触碰已释放的悬挂节点触发UB，修复调整执行顺序确保节点先分离再执行key析构

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"LruCache::detach","line":1734,"sink":"\(*\(*node\)\.next\)\.prev = \(\*node\)\.prev"\}\]；source\_locator\_hints=\[\{"file":"src/lib\.rs","regression":"test\_pop\_panicking\_key\_drop\_keeps\_list\_consistent"\}\]

**旧臂结果**：lru 0\.18\.1在Tree Borrows检查下3轮重复均触发已释放内存的悬空指针算术未定义行为，Stacked Borrows单次对比也触发对应UB

**新臂结果**：lru 0\.18\.2在Tree Borrows及Stacked Borrows检查下对应问题均修复，所有测试执行返回0退出码

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：tree\_borrows\_oldUB\_fixed0\_repeated3; stacked\_borrows\_oldUB\_fixed0\_single\_comparison

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustc=1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；miri=rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；cargo=1\.94\.0\-nightly \(6d1bd93c4 2026\-01\-10\)；host=x86\_64\-unknown\-linux\-gnu；seed=Miri default seed; repetitions are not multi\-seed coverage

**技术证据边界**：given safe\-API PoC and pinned primary profile; not whole\-crate UB absence

**复现harness**：cases/MRG\-CRATES\-LRU\-0003/harness\-lru\-0\.18\.1/tests/regression\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-100 once\_cell

**身份**：MRG\-CRATES\-ONCECELL\-0001；crate：once\_cell；仓库：[来源](https://github.com/matklad/once_cell)

**版本对**：1\.0\.0 → 1\.0\.1；原修复版本字段：1\.0\.1

**来源线索**：advisory\_id=RUSTSEC\-2019\-0017；advisory\_aliases=\["CVE\-2019\-16141","GHSA\-7j44\-fv4x\-79g9"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2019-0017.html)"\]

**修复定位**：原始修复来源：[来源](https://github.com/matklad/once_cell/pull/47)

**快照与分类**：B20261007\-069；析构与panic安全

**缺陷摘要**：Lazy初始化器发生panic后已消耗FnOnce，后续安全force调用直接进入unreachable\_unchecked代码块，触发Miri检出的执行非法代码违规

**根因链与修复**：原root\_cause\_summary：未记录；原ub\_category\.mechanism：FnOnce is taken from Option before invocation; initializer panic leaves retryable cell with consumed initializer None; retry reaches unreachable\_unchecked\.；修复概述：对应根修复及发布端点通过；详细修复顺序未记录。

**unsafe与源位置**：target\_files=\["src/lib\.rs"\]

**旧臂结果**：旧版本存在6个预期未定义行为观测

**新臂结果**：修复版本根修复通过TB与SB校验，原生合法修复运行5次全部合法

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：计数回执：\{"B068\_target\_Miri\_runs":44,"B068\_native\_legal\_fixed\_runs":5,"B068\_fresh\_entry\_Miri\_runs":6,"B068\_direct\_full\_check\_passes":3,"native\_negative\_runs":0,"Miri\_checks\_disabled":false\}

**环境与profile**：rustflags=未记录；profile=release；Miri\_checks\_disabled=否

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：cases/MRG\-CRATES\-ONCECELL\-0001/evidence/neutral\-trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change、原root\_cause\_summary

### A\-101 ordered\-float

**身份**：MRG\-CRATES\-ORDEREDFLOAT\-0001；crate：ordered\-float；仓库：[来源](https://github.com/reem/rust-ordered-float)

**版本对**：1\.1\.0 → 1\.1\.1；原修复版本字段：1\.1\.1

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0082","CVE\-2020\-35923","GHSA\-566x\-hhrf\-qf8m"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0082)","[来源](https://github.com/reem/rust-ordered-float/pull/71)","[来源](https://github.com/reem/rust-ordered-float)","[来源](https://crates.io/api/v1/crates/ordered-float/1.1.0/download)","[来源](https://crates.io/api/v1/crates/ordered-float/1.1.1/download)"\]；fix\_pr=[来源](https://github.com/reem/rust-ordered-float/pull/71)

**修复定位**：fix\_commit=ebbbb4711e9d20954136bedc4f4a74e89bb455ae；fix\_pr=[来源](https://github.com/reem/rust-ordered-float/pull/71)

**快照与分类**：B20261125\-248；析构与panic安全

**缺陷摘要**：ordered\-float 1\.1\.0的赋值运算符执行顺序错误，panic被捕获后遗留非法NaN值的NotNan实例，后续安全Ord::cmp调用触发未定义行为，1\.1\.1版本调整运算顺序修复该缺陷

**根因链与修复**：攻击者触发赋值运算符计算出NaN，先将非法NaN写入NotNan内部字段后才执行断言触发panic，被catch\_unwind捕获后遗留违反类型契约的实例。后续安全调用Ord::cmp时触发内部unreachable\_unchecked，产生未定义行为。修复版本将运算移至写入前，通过按值操作提前校验，panic不会遗留非法值。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"impl\<T: Float\> Ord for NotNan\<T\>::cmp","sink":":278 in both arms, byte\-identical: None =\> unsafe \{ unreachable\_unchecked\(\) \}\. This is the site that turns a NaN inside a NotNan into UB; the fix leaves it untouched because the fix addresses the invariant holder, not the consumer\. It is reachable from safe code, which is exactly what the advisory means by \\"undefined behavior in safe code\\"\."\},\{"file":"src/lib\.rs","function":"impl\<T: Float \+ AddAssign\> AddAssign\<T\> for NotNan\<T\>::add\_assign","sink":"self\.0 \+= other; assert\!\(\!self\.0\.is\_nan\(\), \\"Addition resulted in NaN\\"\); at :359\-360 in 1\.1\.0 \-\- the defect itself: the write precedes the check\. Rewritten to *self = *self \+ other; at :359 in 1\.1\.1\."\},\{"file":"src/lib\.rs","function":"impl\<T: Float \+ SubAssign\> SubAssign\<T\> for NotNan\<T\>::sub\_assign","sink":"self\.0 \-= other; assert\!\(\!self\.0\.is\_nan\(\), \\"Subtraction resulted in NaN\\"\); at :407\-408 in 1\.1\.0, reached in the harness with inf \- inf so the NaN is produced inside the operator\. Rewritten to *self = *self \- other; at :406 in 1\.1\.1\."\},\{"file":"src/lib\.rs","function":"impl\<T: Float \+ MulAssign\> MulAssign\<T\> for NotNan\<T\>::mul\_assign","sink":"self\.0 *= other; assert\!\(\!self\.0\.is\_nan\(\), \\"Multiplication resulted in NaN\\"\); at :442\-443 in 1\.1\.0\. Rewritten to *self = *self * other; at :440 in 1\.1\.1\."\},\{"file":"src/lib\.rs","function":"impl\<T: Float \+ DivAssign\> DivAssign\<T\> for NotNan\<T\>::div\_assign and impl\<T: Float \+ RemAssign\> RemAssign\<T\> for NotNan\<T\>::rem\_assign","sink":"the same write\-then\-assert shape at :489\-490 \(div\) and :524\-525 \(rem\) in 1\.1\.0\. They are rewritten identically \(*self = *self / other; at :486, *self = *self % other; at :520\) but are not exercised by a bin: the three bins cover add, mul and sub, and the remaining two are verified by source diff plus the upstream regression test, which asserts all five\."\},\{"file":"src/lib\.rs","function":"pub unsafe fn NotNan\<T\>::unchecked\_new","sink":":257 on both arms, unchanged: pub unsafe fn unchecked\_new\(val: T\) \-\> Self still lets an unsafe caller construct a NotNan from a NaN\. It is deliberately not used by any harness bin \(the receipt checks that no bin mentions it\), because the round is about safe\-code reachability and every defect path here goes through new\(\), an operator and cmp\(\)\."\}\]

**旧臂结果**：v1\.1\.0存在6个单元返回rc1，捕获运算符panic后进入unreachable\_unchecked，触发未定义行为，写入NaN后才执行断言

**新臂结果**：v1\.1\.1对应12个单元全部返回rc0，panic发生在checked构造器内，操作数保留原有有效值，无未定义行为

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：正式24格：六旧UB、12新clean、六旧clean；第二日志目录复现其中20格，四state\_probe格在第二遍新增，不能宣称24格全部独立复现。没有额外多种子或上游全套运行。

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=0\.1\.0 \(adcb3d3b4c 2025\-07\-31\) on rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default features only on both arms: \[features\] default = \["std"\], std = \["num\-traits/std"\], so the std gate is active and serde stays off\. Crate\-level attributes are \#\!\[no\_std\], \#\!\[cfg\_attr\(test, deny\(warnings\)\)\] and \#\!\[deny\(missing\_docs\)\] on both arms; the only deny\(warnings\) guard is test\-scoped, so no RUSTFLAGS is required for a non\-test build\.；seed=Miri default \(no explicit \-Zmiri\-seed\); one deterministic configuration per cell；unsafe\_entry\_basis=NO\-UNSAFE\-ENTRY\. Unlike r33 there is no authorization to record: every defect path in this round is reached through safe public API only \(NotNan::new, the assignment operator, and cmp\), so each of the six bins carries a real \#\!\[forbid\(unsafe\_code\)\] and the generator refuses to emit any bin whose program lines contain the token unsafe\. The receipt re\-checks both properties per bin per arm\.

**技术证据边界**：UB reachable from entirely safe code with no unsafe entry at all, on pinned x86\_64 under default Stacked Borrows, realized on the vulnerable 1\.1\.0 arm in both debug and release, while the same byte\-identical programs are clean on the fixed 1\.1\.1 arm because the write no longer happens\. It is not a claim that 1\.1\.1 is sound, not a claim that no other invariant\-preserving operator is missing, not a performance measurement, and not a run of any upstream test suite \(the upstream regression test is cited as evidence of intent, not executed here\)\.

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-of\-old/src/bin/defect\_assign\_add\_nan\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-102 qwutils

**身份**：MRG\-CRATES\-QWUTILS\-0001；crate：qwutils；仓库：[来源](https://github.com/qwertz19281/rust_utils)

**版本对**：0\.3\.0 → 0\.3\.1；原修复版本字段：0\.3\.1

**来源线索**：来源=\["[来源](https://github.com/qwertz19281/rust_utils/issues/3)"\]

**修复定位**：fix\_commit=20cb73d39f1ccb9386e45edfc644413edbade0bc；fix\_commits=\["20cb73d39f1ccb9386e45edfc644413edbade0bc"\]

**快照与分类**：B20260923\-021；析构与panic安全

**缺陷摘要**：qwutils 0\.3\.0的VecExt::insert\_slice\_clone在Clone操作触发panic时，Vec会保留重复的已初始化元素所有权，展开过程引发二次释放UB，0\.3\.1版本修复该问题规避UB

**根因链与修复**：触发：调用insert\_slice\_clone执行易失败的元素Clone操作中途触发panic。错位：panic发生时已拷贝的重复元素仍归Vec持有，未移交所有权。后果：unwind流程执行析构会将这些元素销毁两次，引发double\-drop UB。修复通过调整操作顺序避免该重复所有权残留问题。

**unsafe与源位置**：implementation\_locus=qwutils 0\.3\.0 src/imp/vec\.rs VecExt::insert\_slice\_clone

**旧臂结果**：0\.3\.0的重复所有权在Clone panic后触发双重析构UB；全矩阵101次中28UB、64通过、9泄漏仅失败为合计。

**新臂结果**：最小set\_len\(0\)修复及0\.3\.1在统一ignore\-leaks主panic配置下无目标UB；严格fixed panic保留leak\-only。不是泄漏自由或强异常保证。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；计数回执：\{"logical\_executions":101,"distinct\_combinations":68,"outcomes":\{"miri\_ub":28,"pass":64,"leak\_only":9\},"profile\_counts":\{"release":51,"dev":50\}\}；repetitions\_scope=Main panic trigger old/rootfix/new x TB/SB x dev/release x3 same\-default\-seed, uniformly ignore\-leaks\. Auxiliary programs generally once\. Earlier strict exploratory runs retained separately\.

**环境与profile**：primary\_configuration=\{"default\_features":true,"features":\[\],"profile":"release","miri\_flags":"\-Zmiri\-tree\-borrows \-Zmiri\-ignore\-leaks"\}

**技术证据边界**：统一ignore\-leaks主panic运行用于判定目标双重析构UB；严格新臂panic为leak\-only，正常插入与Rc所有权预算控制保留严格泄漏检查。不是泄漏自由、强异常保证、全crate或全局最小性证明。

**复现harness**：batch\-evidence/B20260924\-029/isolated/harnesses/qwutils\-old/src/bin/panic\_trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-103 ringbuf

**身份**：MRG\-CRATES\-RINGBUF\-0001；crate：ringbuf；仓库：[来源](https://github.com/agerasev/ringbuf.git)

**版本对**：0\.5\.1 → 0\.5\.2；原修复版本字段：0\.5\.2

**来源线索**：advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0293.html)"\]；fix\_pr=[来源](https://github.com/agerasev/ringbuf/pull/60)

**修复定位**：fix\_commit=5e762b1554cc82e25278da780c157a3a4dbca9f2；fix\_commits=\["5e762b1554cc82e25278da780c157a3a4dbca9f2"\]；fix\_pr=[来源](https://github.com/agerasev/ringbuf/pull/60)

**快照与分类**：B20261020\-095；析构与panic安全

**缺陷摘要**：Consumer::skip和clear在推进读索引前销毁元素，若Drop发生panic，旧索引会指向已销毁条目，后续析构将重复释放元素引发double\-drop与use\-after\-free

**根因链与修复**：触发：调用Consumer::skip或clear时先逐个销毁元素。错位：未提前提交读索引前移，若元素Drop触发panic，旧读索引仍指向已销毁的条目。后果：后续执行teardown时再次销毁这些条目，引发重复释放，产生use\-after\-free；修复调整执行顺序，保证读索引提交在元素销毁操作之前，杜绝重复释放

**unsafe与源位置**：root\_location\_old=src/traits/consumer\.rs:218\-241; skip drops at 222 before advance\_read\_index at 225, clear drops at 237 before advance\_read\_index at 240\.；old\_diagnostic=Undefined Behavior: constructing invalid value of type \&mut \[u8\]: encountered a dangling reference \(use\-after\-free\)

**旧臂结果**：ringbuf 0\.5\.1版本存在UAF，触发无效可变引用悬挂使用，原生执行返回退出码101，Miri执行返回退出码1，存在double\_free现象，b095\_regression\_lifecycle用例原生与Miri执行均正常

**新臂结果**：ringbuf 0\.5\.2最小修复版本及发布新版本经Miri与原生全量用例验证均无UAF、无double\_free，所有测试用例执行退出码为0，无未定义行为

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）；repetitions\_scope=One selected invocation per endpoint/test/backend; skip and clear share one invariant and are not separate roots or independent repetitions\.

**环境与profile**：使用nightly\-2026\-09\-09 x86\_64工具链，rustc 1\.100\.0\-nightly，Miri 0\.1\.0，MIRIFLAGS设为\-Zmiri\-disable\-isolation \-Zmiri\-seed=0，离线构建，并发任务数为2，关闭终端颜色输出

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：复现harness、api\_contract\_change

### A\-104 rkyv

**身份**：MRG\-CRATES\-RKYV\-0001；crate：rkyv；仓库：[来源](https://github.com/rkyv/rkyv)

**版本对**：0\.8\.15 → 0\.8\.16；原修复版本字段：0\.8\.16

**来源线索**：alias\_ids=\["RUSTSEC\-2026\-0122","GHSA\-vfvv\-c25p\-m7mm"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0122.html)","[来源](https://github.com/advisories/GHSA-vfvv-c25p-m7mm)"\]；source\_prs=\["[来源](https://github.com/rkyv/rkyv/commit/5828cf5c27b664eb4432c4a93d4769e12e5e42fb)"\]

**修复定位**：fix\_commit=5828cf5c27b664eb4432c4a93d4769e12e5e42fb；fix\_commits=\["5828cf5c27b664eb4432c4a93d4769e12e5e42fb"\]；source\_prs=\["[来源](https://github.com/rkyv/rkyv/commit/5828cf5c27b664eb4432c4a93d4769e12e5e42fb)"\]

**快照与分类**：B20261019\-094；析构与panic安全

**缺陷摘要**：InlineVec与SerVec的clear方法在全部元素析构后才重置长度，若元素析构发生unwind会遗留过期长度，后续clear会重复访问已销毁的堆元素引发UAF

**根因链与修复**：调用clear遍历执行元素析构时中途出现析构unwind，长度未及时重置遗留过期值，后续再次调用clear会重新访问已被销毁的堆属元素引发二次释放UAF，修复改为先重置长度再执行元素析构保障panic安全。

**unsafe与源位置**：root\_location\_old=src/util/inline\_vec\.rs:46; matching SerVec::clear invariant in src/util/ser\_vec\.rs；old\_diagnostic=Undefined Behavior: constructing invalid value of type \&mut std::string::String: encountered a dangling reference \(use\-after\-free\)

**旧臂结果**：旧版本rkyv 0\.8\.15触发UAF，Miri检测到悬空引用释放后使用，Miri退出码1，原生对应端点退出码101

**新臂结果**：最小修复版本及发布新版本0\.8\.16均消除UAF，Miri无UAF告警，所有检测端点退出码均为0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=1（保持原口径，非统一每臂重复次数）；repetitions\_scope=One selected invocation per endpoint/test/backend; exploratory runs are not independent roots or repeated\-trial claims\.

**环境与profile**：rustc=rustc 1\.100\.0\-nightly \(4aa1fbcf4 2026\-09\-08\) binary: rustc commit\-hash: 4aa1fbcf467cf38ce58abfa8eb9213a789c5381c commit\-date: 2026\-09\-08 host: x86\_64\-unknown\-linux\-gnu release: 1\.100\.0\-nightly LLVM version: 23\.1\.1；cargo=cargo 1\.100\.0\-nightly \(3c0b53475 2026\-09\-04\)

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：未记录

**保留治理字段**：人工复核状态=pending；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：复现harness、api\_contract\_change

### A\-105 rocket\_http

**身份**：MRG\-CRATES\-ROCKETHTTP\-0001；crate：rocket\_http；仓库：[来源](https://github.com/rwf2/Rocket)

**版本对**：0\.4\.6 → 0\.4\.7；原修复版本字段：0\.4\.7

**来源线索**：来源=\["[来源](https://github.com/SergioBenitez/Rocket/issues/1534)","[来源](https://rustsec.org/advisories/RUSTSEC-2021-0044.html)"\]

**修复定位**：fix\_commit=e325e2fce4d9f9f392761e9fb58b418a48cef8bb；fix\_commits=\["e325e2fce4d9f9f392761e9fb58b418a48cef8bb"\]

**快照与分类**：B20260926\-031；析构与panic安全

**缺陷摘要**：rocket\_http 0\.4\.6的Formatter\<Query\>::with\_prefix在嵌套回调panic时跳过pop清理，遗留指向已释放本地字符串的静态引用，触发use\-after\-free未定义行为，0\.4\.7引入PrefixGuard通过析构保证清理

**根因链与修复**：rocket\_http 0\.4\.6的Formatter\<Query\>::with\_prefix将调用者传入的\&str转换为\&'static str存入前缀集合，仅在回调正常返回后执行pop清理。当嵌套UriDisplay::fmt回调触发panic时， unwind流程跳过pop操作，遗留指向调用者局部字符串的非法静态引用。后续安全包装器的Drop执行write\_raw时遍历该遗留前缀，访问已释放内存触发use\-after\-free，0\.4\.7引入PrefixGuard在析构时执行pop保证unwind场景下也能正确清理

**unsafe与源位置**：implementation\_locus=\["Formatter\<Query\>::with\_prefix","Formatter\<Query\>::write\_named\_value","UriDisplay\<Query\>"\]；target\_files=\["src/uri/formatter\.rs"\]

**旧臂结果**：rocket\_http 0\.4\.6在默认Stacked Borrows Miri环境下5次执行全部检测到悬垂引用释放后使用的未定义行为，均返回rc1

**新臂结果**：rocket\_http 0\.4\.7在相同Miri环境下5次执行全部无未定义行为，均返回rc0，对应PrefixGuard防护逻辑生效

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=5（保持原口径，非统一每臂重复次数）

**环境与profile**：工具链为rustc nightly\-2025\-08\-01，空MIRIFLAGS启用默认Stacked Borrows，隔离环境采用unshare用户/网络隔离且cargo miri run \-\-offline，完成必要的最小可移植性代码适配后运行

**技术证据边界**：16 default Stacked Borrows Miri runs with empty MIRIFLAGS under unshare user/net isolation and cargo miri run \-\-offline against checksum\-verified published archives \(the 43 external dependency packages, identical on both endpoints, are pinned in Cargo\.lock after an online fetch; no \-sys crate, rocket\_http has no build\.rs, and all 16 jobs show zero foreign\-function/ABI errors, so the executed path is FFI\-free\)\. A minimal toolchain\-portability transform \(drop three removed feature gates, modernize the removed crate visibility to pub\(crate\), remove the conflicting RawStr ToString blanket impl\) lets these 2020 crates compile on nightly\-2025\-08\-01; the work tree is proven byte\-equivalent to the archive under that single transform, and the defect\-bearing formatter\.rs changes by only one constructor visibility token while its with\_prefix/write\_raw defect logic is byte\-identical on 0\.4\.6\. Distribution: 0\.4\.6 negative x5 all dangling\-reference use\-after\-free Undefined Behavior rc1 attributed to formatter\.rs; 0\.4\.7 negative x5 all clean rc0 \(PrefixGuard\); legal benign control x3 per endpoint all clean rc0\. Receipts: b220\-preparation\.json, b220\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B220\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261121\-220/runtime/b220\-harness/probe\-c046/src/bin/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

### A\-106 rtrb

**身份**：MRG\-CRATES\-RTRB\-0001；crate：rtrb；仓库：[来源](https://github.com/mgeier/rtrb)

**版本对**：0\.3\.4 → 0\.3\.5；原修复版本字段：0\.3\.5

**来源线索**：来源=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0274.html)","[来源](https://github.com/mgeier/rtrb/issues/185)","[来源](https://github.com/mgeier/rtrb/pull/186.patch)"\]

**修复定位**：fix\_commits=\["9cb679e64b3ffe6cd358795268a28485d585b711","af31057f1dfd5836ecdf6e9db3ced7aad82d4e1a"\]

**快照与分类**：B20261001\-036；析构与panic安全

**缺陷摘要**：该缺陷位于rtrb 0\.3\.4版本的ReadChunk::commit\_unchecked函数，unwind场景下已析构元素被重复访问触发UB，在0\.3\.5版本中通过PanicGuard机制完成修复。

**根因链与修复**：触发：执行ReadChunk::commit\_unchecked过程中发生unwind；错位：函数先执行元素析构操作再推进head/cached\_head指针；后果：unwind后已析构的槽位被标记为存活，触发重复析构类UB；修复：引入PanicGuard在每次析构前递增dropped计数，所有退出路径统一更新head/cached\_head。

**unsafe与源位置**：implementation\_locus=\["ReadChunk::commit\_unchecked","ReadChunk::commit\_all"\]；target\_files=\["src/chunks\.rs"\]

**旧臂结果**：rtrb 0\.3\.4版本存在所有权类目标UB，原生运行触发double free后以退出码134终止，Tree Borrows与Stacked Borrows模型均成功复现该UB

**新臂结果**：rtrb 0\.3\.5修复版本在对应检查下全部运行通过，无UB复现

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：semantic矩阵18作业：15pass、1语义失败、2UB；neutral9作业：6pass、1原生double\-free abort、2UB；27为多端点总量。旧原生rc134辅助支持，另有独立三文件旧TB重建；不把skiplist旧rc0结果混入。

**环境与profile**：toolchain=nightly\-2026\-01\-15；profile=dev；old\_UB\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：One rtrb panic\-safety ownership root\. Pristine crates\.io 0\.3\.4, selected production rootfix, published 0\.3\.5; identical safe program on three endpoints under TB/SB and native; evaluator normal control and panic\-recovery semantic checks; pinned x86\_64 Linux nightly\-2026\-01\-15, dev profile\.

**复现harness**：batch\-evidence/B20261002\-038/repair\-input\-addition/MRG\-CRATES\-RTRB\-0001/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-107 scratchpad

**身份**：MRG\-CRATES\-SCRATCHPAD\-0001；crate：scratchpad；仓库：[来源](https://github.com/okready/scratchpad)

**版本对**：1\.3\.0 → 1\.3\.1；原修复版本字段：1\.3\.1

**来源线索**：advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2021-0030.html)"\]

**修复定位**：fix\_commit=18abedadaa77646cce6f2ca2149c0119a2e4f428；fix\_commits=\["18abedadaa77646cce6f2ca2149c0119a2e4f428"\]

**快照与分类**：B20260922\-015；析构与panic安全

**缺陷摘要**：SliceMoveSource::move\_elements在调用用户闭包前用ptr::read读取值，闭包unwind时临时值与原存储会销毁同一值，引发double\-drop UB

**根因链与修复**：触发：调用move\_elements读取源值后触发用户闭包panic；错位：未提交所有权修改就启动unwind流程；后果：同一值被临时变量与原存储双重销毁，产生double\-drop UB。修复在所有权提交后再调用闭包避免重复drop

**unsafe与源位置**：原始定位状态：published traits\.rs array and boxed move\_elements, executed and source verified；精确行号未记录

**旧臂结果**：旧版本1\.3\.0下数组和boxed panic触发目标双重释放UB，TB、SB隔离环境下各3/3复现

**新臂结果**：1\.3\.1版本及上游仅源码根修复通过验证，无对应UB

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；repetition\_scope=same default Miri seed, no seed sweep

**环境与profile**：main\_miri\_flags=\-Zmiri\-tree\-borrows；primary\_profile=release opt\-level=0 debug=true overflow\-checks=true；toolchain=\{"channel":"nightly\-2026\-01\-15","target":"x86\_64\-unknown\-linux\-gnu","rustc":"rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)","miri":"miri 0\.1\.0 \(86a49fd71f 2026\-01\-14\)"\}

**技术证据边界**：One conservatively grouped delayed source ownership inhibition root across array/boxed entries; nonpanic array validity diagnostic not additionally counted; not a whole\-crate safety or first\-affected release claim\.

**复现harness**：cases/MRG\-CRATES\-SCRATCHPAD\-0001/repair\-neutral\-1\_3\_0/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=是

**本条缺失项**：无

### A\-108 sized\-chunks

**身份**：MRG\-CRATES\-SIZEDCHUNKS\-0001；crate：sized\-chunks；仓库：[来源](https://github.com/bodil/sized-chunks)

**版本对**：0\.6\.2 → 0\.6\.3；原修复版本字段：0\.6\.3

**来源线索**：来源=\["[来源](https://github.com/bodil/sized-chunks/issues/11)","[来源](https://rustsec.org/advisories/RUSTSEC-2020-0041.html)"\]

**修复定位**：fix\_commit=9668113612ebac0cde59ee0bf4877f9942bb410e；fix\_commits=\["9668113612ebac0cde59ee0bf4877f9942bb410e"\]

**快照与分类**：B20260926\-031；析构与panic安全

**缺陷摘要**：sized\-chunks 0\.6\.2版本的Chunk::clone在克隆元素前直接复制源边界值，元素克隆panic时会导致未初始化的MaybeUninit槽被错误析构，产生未定义行为

**根因链与修复**：Chunk::clone先复制源right边界到未写完的输出，Clone panic令Drop遍历未初始化槽。修复将out\.right初始设为self\.left，且每次force\_write成功后才推进out\.right。

**unsafe与源位置**：implementation\_locus=\["Clone for Chunk::clone","Drop for Chunk::drop"\]；target\_files=\["src/sized\_chunk/mod\.rs"\]

**旧臂结果**：0\.6\.2 Chunk::clone在panic时析构未写入槽，Miri目标UB18例；两例未插桩原生旧臂非零不是UB证据。

**新臂结果**：单Clone块根修复与0\.6\.3对应目标路径通过。140正式调用包含18旧UB、2原生旧非零、120通过，不能写成140个新臂无UB。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：140正式调用=120通过\+18目标Miri旧UB\+2未插桩原生旧非零；Miri94、原生46为总量。Miri core60中12目标UB；仅一个独特上游函数共八次执行，不是全套测试。单独交付trigger执行0，字节绑定与矩阵相同；探索/前测/中断另列。

**环境与profile**：toolchain=nightly\-2026\-01\-15；models=\["tree\-borrows","stacked\-borrows"\]；profiles=\["dev","release"\]；target=x86\_64\-unknown\-linux\-gnu；strict\_leak\_checks=是

**技术证据边界**：One Chunk::clone panic\-safety UB root: pristine 0\.6\.2 \-\> exact single Clone hunk \-\> pristine 0\.6\.3\. Safe public API trigger, no\-panic/empty controls, evaluator\-only panic\-position/shifted\-index drop accounting and one upstream test\. Pinned x86\_64 Linux nightly\-2026\-01\-15; native nonzero is descriptive, Miri release is not optimized\-native proof\. Not whole\-crate or full\-suite safety\.

**复现harness**：batch\-evidence/B20260929\-034/isolated/harnesses/sized\-chunks\-old/src/bin/clone\_call\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-109 skiplist

**身份**：MRG\-CRATES\-SKIPLIST\-0001；crate：skiplist；仓库：[来源](https://github.com/JP-Ellis/rust-skiplist)

**版本对**：1\.1\.0 → 1\.1\.1；原修复版本字段：1\.1\.1

**来源线索**：来源=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0300.html)","[来源](https://github.com/JP-Ellis/rust-skiplist/pull/334)","[来源](https://github.com/JP-Ellis/rust-skiplist/pull/334.patch)"\]

**修复定位**：fix\_commits=\["032cd2f0a63d850a7d3712da2bdb48a9fa0cff9d"\]

**快照与分类**：B20261001\-036；析构与panic安全

**缺陷摘要**：SkipList::clear原逻辑先丢弃哨兵链再清理关联元数据，元素Drop触发panic时会残留陈旧的所有者状态，修复后调整操作顺序并通过防护保证panic安全

**根因链与修复**：原实现的SkipList::clear先执行哨兵链表丢弃操作，再清理链接、尾部指针和长度元数据。当元素Drop过程触发panic时，所有者相关元数据仍处于未更新的陈旧状态。修复后先分离链表，更新元数据再执行丢弃，防护可在unwind时重新挂载未丢弃的节点重建链接

**unsafe与源位置**：implementation\_locus=\["SkipList::clear","Node::drop\_chain","DropChain::drop"\]；target\_files=\["src/node\.rs","src/skip\_list/structural\.rs"\]

**旧臂结果**：skiplist 1\.1\.0版本存在所有权类目标UB，原生运行以退出码0终止但出现len=2/back=22的陈旧值语义差异，Tree Borrows与Stacked Borrows模型均成功复现该UB

**新臂结果**：skiplist 1\.1\.1修复版本在对应检查下全部运行通过，无UB复现

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：semantic矩阵18作业：15pass、1原生异常、2UB；neutral9作业：6pass、1语义差异、2UB；27为多端点总量。旧原生rc0但len2/back22陈旧是语义差异，不是运行正确；不把rtrb的rc134当本crate结果。

**环境与profile**：toolchain=nightly\-2026\-01\-15；profile=dev；old\_UB\_models=\["Tree Borrows","Stacked Borrows"\]

**技术证据边界**：One skiplist panic\-safety ownership root\. Pristine crates\.io 1\.1\.0, selected production rootfix, published 1\.1\.1; identical safe program on three endpoints under TB/SB and native; evaluator normal control and panic\-recovery semantic checks; pinned x86\_64 Linux nightly\-2026\-01\-15, dev profile\.

**复现harness**：batch\-evidence/B20261002\-038/repair\-input\-addition/MRG\-CRATES\-SKIPLIST\-0001/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-110 stable\-vec

**身份**：MRG\-CRATES\-STABLEVEC\-0001；crate：stable\-vec；仓库：[来源](https://github.com/LukasKalbertodt/stable-vec)

**版本对**：0\.4\.2 → 0\.4\.3；原修复版本字段：0\.4\.3

**来源线索**：advisory\_id=RUSTSEC\-2026\-0267；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0267.html)"\]

**修复定位**：原始修复来源：[来源](https://github.com/LukasKalbertodt/stable-vec/pull/51)、[来源](https://github.com/LukasKalbertodt/stable-vec/pull/51.diff)；包内补丁：\["cases/MRG\-CRATES\-STABLEVEC\-0001/evidence/candidate\-fix\-1\.patch"\]

**快照与分类**：B20260923\-017；析构与panic安全

**缺陷摘要**：BitVecCore::clear在清除占用元数据与长度前先丢弃元素值，若元素Drop时触发panic，后续容器析构器会重入同一已丢弃槽，引发二次释放UB

**根因链与修复**：触发：调用BitVecCore::clear执行元素丢弃逻辑时未先清空占用标记与长度元数据；错位：元素Drop过程触发panic导致流程中断，未执行元数据清零；后果：后续容器析构器的清理逻辑误将已丢弃槽标记为占用，二次执行丢弃引发双重释放；修复：调整执行顺序，先清空占用元数据与长度再执行元素丢弃

**unsafe与源位置**：implementation\_locus=stable\_vec::BitVecCore::clear \(src/core/bitvec\.rs, prior to 0\.4\.3\)

**旧臂结果**：0\.4\.2旧/直接Core路径检出目标UB，facade仅修复安全客户端仍不能修复直接Core；全矩阵84次包括20次UB、62次通过、2次无UB的panic，不全归旧臂。

**新臂结果**：rootfix、rootsem、发布0\.4\.3的选定Core路径通过；两方法候选元数据校验通过。全矩阵release70/dev14，非每臂分别70/14。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；计数回执：\{"logical\_executions":84,"distinct\_combinations":60,"outcomes":\{"miri\_ub":20,"pass":62,"panic\_without\_miri\_ub":2\},"profile\_counts":\{"release":70,"dev":14\}\}

**环境与profile**：原始flags/工具链未记录，包含SB、TB两种模式，Miri忽略优化等级，原生上游套件未改动，运行dev和release两种profile，未启用额外特殊禁用检查

**技术证据边界**：A technical evidence for the 0\.4\.2 \-\> 0\.4\.3 clear\-family root: published endpoints and archived PR51 core fix, default SB and primary TB dev/release differential, three default\-seed repeats of trigger/forced\-next metadata on old/rootsem/new \(dev in B026, release in B027\), normal and recovery controls, unchanged native default upstream suite 117 unit \+ 33 doc tests\. Each selected method is necessary in the tested two\-method ablation family to cover both facade metadata and direct Core\.

**复现harness**：batch\-evidence/B20260924\-027/isolated/harnesses/stablevec\-old/src/bin/trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：api\_contract\_change

### A\-111 stack\_collections

**身份**：MRG\-CRATES\-STACKCOLLECTIONS\-0001；crate：stack\_collections；仓库：[来源](https://github.com/OverwrittenCode/stack_collections)

**版本对**：0\.3\.2 → 0\.3\.3；原修复版本字段：0\.3\.3

**来源线索**：advisory\_id=RUSTSEC\-2026\-0301；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0301.html)"\]；fix\_pr=[来源](https://github.com/OverwrittenCode/stack_collections/pull/4)

**修复定位**：fix\_pr=[来源](https://github.com/OverwrittenCode/stack_collections/pull/4)

**快照与分类**：B20261007\-073；析构与panic安全

**缺陷摘要**：StackVec::retain在循环结束提交长度前触发unwind，已移除的元素被提前析构，0\.\.len范围内遗留重复或已销毁的槽位，触发重复销毁的未定义行为

**根因链与修复**：StackVec::retain在循环扫描过程中立即析构移除的元素，仅在全部循环完成后才更新self\.len。谓词panic或已移除元素的Drop panic触发unwind时，可见长度字段未更新，遗留非法所有权槽位。根通过BackshiftOnDrop追踪处理状态，unwind时恢复一致长度完成修复。

**unsafe与源位置**：target\_files=\["src/stack\_vec\.rs"\]

**旧臂结果**：stack\_collections 0\.3\.2版本存在明确未定义行为

**新臂结果**：stack\_collections 0\.3\.3版本经最小根修复后通过对应检查

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：未记录

**环境与profile**：工具链为nightly\-2026\-01\-15，目标平台x86\_64\-unknown\-linux\-gnu，release profile，启用默认特性，Miri参数为\-Zmiri\-seed=0 \-Zmiri\-preemption\-rate=0\.1 \-Zmiri\-tree\-borrows，未使用自定义rustflags

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：cases/MRG\-CRATES\-STACKCOLLECTIONS\-0001/evidence/neutral\-trigger\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=是

**本条缺失项**：重复与对照、api\_contract\_change

### A\-112 thin\-vec

**身份**：MRG\-CRATES\-THINVEC\-0001；crate：thin\-vec；仓库：[来源](https://github.com/mozilla/thin-vec)

**版本对**：0\.2\.15 → 0\.2\.16；原修复版本字段：0\.2\.16

**来源线索**：advisory\_urls=\["[来源](https://github.com/mozilla/thin-vec/security/advisories/GHSA-xphw-cqx3-667j)","[来源](https://rustsec.org/advisories/RUSTSEC-2026-0103.html)"\]

**修复定位**：fix\_commit=df64748355222525c344ecd9d2c9f59a662e1678；fix\_commits=\["df64748355222525c344ecd9d2c9f59a662e1678"\]

**快照与分类**：B20260923\-016；析构与panic安全

**缺陷摘要**：ThinVec::clear与IntoIter::drop在未提交长度/迭代器状态时调用析构，元素Drop panic后已销毁元素被再次访问，引发double\-free/use\-after\-free

**根因链与修复**：clear与IntoIter::drop在提交长度/迭代器状态前调用元素析构。Drop panic后已毁元素仍可再次析构，引发double\-free/UAF；修复须让长度/迭代器状态在可能展开的析构前保持已提交，不是析构后才提交。

**unsafe与源位置**：原始定位状态：published ThinVec::clear and IntoIter::drop source locations executed and verified against VCS trees；精确行号未记录

**旧臂结果**：旧版本0\.2\.15下ThinVec::clear和IntoIter::drop均可触发已释放内存访问UB，Tree Borrows和Stacked Borrows环境下各3/3复现

**新臂结果**：0\.2\.16版本及完整源码根修复通过验证，无对应UB，分离单块 ablation 测试显示clear单独修复仅解决自身条目，IntoIter单独修复仅解决自身条目

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；repetition\_scope=same default Miri seed, no seed sweep

**环境与profile**：main\_miri\_flags=\-Zmiri\-tree\-borrows；primary\_profile=release opt\-level=0 debug=true overflow\-checks=true；toolchain=\{"channel":"nightly\-2026\-01\-15","target":"x86\_64\-unknown\-linux\-gnu","rustc":"rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)","miri":"miri 0\.1\.0 \(86a49fd71f 2026\-01\-14\)"\}

**技术证据边界**：clear与IntoIter析构共享状态提交根因，单hunk消融只修复各自入口；保留完整修复与发布端点结果，不宣称whole\-crate安全。

**复现harness**：cases/MRG\-CRATES\-THINVEC\-0001/repair\-neutral\-thinvec\-old/src/main\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=是

**本条缺失项**：无

### A\-113 unicycle

**身份**：MRG\-CRATES\-UNICYCLE\-0001；crate：unicycle；仓库：[来源](https://github.com/udoprog/unicycle)

**版本对**：0\.10\.2 → 0\.10\.3；原修复版本字段：0\.10\.3

**来源线索**：advisory\_id=RUSTSEC\-2026\-0298；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2026-0298.html)"\]

**修复定位**：原始修复来源：[来源](https://github.com/udoprog/unicycle/commit/4f1492a266824f8aa66fd6b27fa6188bf826bdfd)、[来源](https://github.com/udoprog/unicycle/commit/4f1492a266824f8aa66fd6b27fa6188bf826bdfd.patch)；包内补丁：\["cases/MRG\-CRATES\-UNICYCLE\-0001/evidence/candidate\-fix\-1\.patch"\]

**快照与分类**：B20260923\-017；析构与panic安全

**缺陷摘要**：unicycle 0\.10\.2的Storage::clear循环内先释放任务再置向量长度为0，当任务析构panic触发重入clear时访问已释放指针，引发悬垂指针算术未定义行为，0\.10\.3通过Guard先分离向量修复该问题

**根因链与修复**：触发场景为任务析构panic触发Storage::drop重入clear，错位点是原实现先逐个释放任务后才将tasks向量长度置0，向量仍保留已释放的任务分配指针，后果是make\_slot\_vacant在悬垂指针上执行边界内指针算术触发UB，修复通过Guard先调用mem::take分离tasks向量并提前将长度置0，重入路径无法访问已释放分配

**unsafe与源位置**：implementation\_locus=unicycle::task::Storage::clear \(src/task\.rs\), unicycle::Unordered::drop \(src/lib\.rs\)

**旧臂结果**：unicycle 0\.10\.2在默认SB模式下5次触发重入使用后释放UB，触发场景为跨展开重入clear操作后遗留已释放slab任务指针可访问，非法指针运算被Miri捕获，rc1

**新臂结果**：unicycle 0\.10\.3在默认SB模式下5次验证全部干净无UB，修复逻辑为在释放循环前先解除向量关联，重入路径不会触碰已释放内存，rc0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=5（保持原口径，非统一每臂重复次数）

**环境与profile**：使用CARGO\_NET\_OFFLINE=true离线构建，12个纯Rust外部依赖包版本锁定，无build\.rs和FFI，默认空MIRIFLAGS，非共享用户/网络隔离，未记录具体工具链版本

**技术证据边界**：16 default Stacked Borrows Miri runs with empty MIRIFLAGS under unshare user/net isolation and CARGO\_NET\_OFFLINE=true builds against checksum\-verified published archives \(the 12 external pure\-Rust dependency packages, identical on both endpoints, are pinned in Cargo\.lock after an online fetch; no build\.rs, no FFI\): 0\.10\.2 re\-entrant negative x5 \(all Miri re\-entrant use\-after\-free Undefined Behavior, rc1\), 0\.10\.3 identical negative x5 \(all clean rc0\), plus a legal benign control x3 on each endpoint \(all clean rc0\)\. Runtime differential: 0\.10\.2 leaves freed slab task pointers reachable across an unwinding re\-entrant clear and Miri flags the dangling pointer arithmetic; 0\.10\.3 unlinks the vector before the free loop so the re\-entrant path touches no freed allocation\. Receipts: b218\-preparation\.json, b218\-formal\-miri\-matrix\.json, gate\-evaluation\-pass\-scoped\.json, gate\-lift/B218\-gate\-lift\-confirmation\-receipt\.json\.

**复现harness**：batch\-20261119\-215/runtime/b218\-harness/probe\-u\-0102/src/bin/negative\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=否

**本条缺失项**：api\_contract\_change

---

## 分配器与内存布局

分配/释放Layout、对齐、元数据几何及跨元素读的布局契约。

### A\-114 compact\_str

**身份**：MRG\-CRATES\-COMPACTSTR\-0001；crate：compact\_str；仓库：[来源](https://github.com/ParkMyCar/compact_str)

**版本对**：0\.9\.0 → 0\.10\.0；原修复版本字段：0\.10\.0

**来源线索**：issue\_urls=\["[来源](https://github.com/ParkMyCar/compact_str/issues/452)"\]；fix\_pr=[来源](https://github.com/ParkMyCar/compact_str/pull/459)；source\_prs=\["[来源](https://github.com/ParkMyCar/compact_str/pull/459)"\]

**修复定位**：fix\_commit=e8a376a35b22d99e3ebf165975b6c4c3371e90c9；fix\_commits=\["e8a376a35b22d99e3ebf165975b6c4c3371e90c9"\]；fix\_pr=[来源](https://github.com/ParkMyCar/compact_str/pull/459)；source\_prs=\["[来源](https://github.com/ParkMyCar/compact_str/pull/459)"\]

**快照与分类**：B20260921\-004；分配器与内存布局

**缺陷摘要**：compact\-str 0\.9\.0的HeapString重分配逻辑在取max\(new\_capacity, MIN\_HEAP\_SIZE\)作为分配大小后，仅存储较小的new\_capacity，后续释放时使用不匹配Layout触发Miri错误

**根因链与修复**：触发：HeapString执行重分配计算new\_capacity；错位：分配器保留max\(new\_capacity, MIN\_HEAP\_SIZE\)的实际分配大小，但结构体仅存储更小的new\_capacity；后果：后续dealloc调用使用由存储值生成的不匹配Layout，触发释放UB；修复：统一存储使用与实际分配匹配的容量值

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/repr/heap\.rs","function":"inline\_capacity::dealloc","line":401,"sink":"::alloc::alloc::dealloc\(ptr\.as\_ptr\(\), layout\);"\},\{"file":"src/repr/heap\.rs","function":"HeapBuffer::realloc","line":105,"role":"capacity recorded before minimum\-size clamp at line 118"\}\]

**旧臂结果**：检测到旧版本0\.9\.0存在Tree Borrows下的释放布局不匹配UB，重复3次可复现，Stacked Borrows下单次对比也确认旧版本存在UB

**新臂结果**：新版本0\.10\.0下对应释放布局异常已消除，Tree Borrows与Stacked Borrows检查均未检出该类UB

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：tree\_borrows\_oldUB\_fixed0\_repeated3; stacked\_borrows\_oldUB\_fixed0\_single\_comparison; freshly rerun after environment recovery

**环境与profile**：toolchain=nightly\-2026\-01\-15；rustc=1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；miri=rustc 1\.94\.0\-nightly \(86a49fd71 2026\-01\-14\)；cargo=1\.94\.0\-nightly \(6d1bd93c4 2026\-01\-10\)；host=x86\_64\-unknown\-linux\-gnu；seed=Miri default seed; repetitions are not multi\-seed coverage

**技术证据边界**：safe\-API trigger on pinned x86\_64 profile only; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：cases/MRG\-CRATES\-COMPACTSTR\-0001/harness\-compact\_str\-0\.9\.0/tests/regression\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=未记录；repair input是否已入包=未记录

**本条缺失项**：api\_contract\_change、repair input是否已入包

### A\-115 dync

**身份**：MRG\-CRATES\-DYNC\-0001；crate：dync；仓库：[来源](https://github.com/elrnv/dync)

**版本对**：0\.4\.0 → 0\.5\.0；原修复版本字段：0\.5\.0

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0050","CVE\-2020\-35903","GHSA\-qxjq\-v4wf\-ppvh"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0050)","[来源](https://github.com/elrnv/dync/issues/4)"\]

**修复定位**：fix\_commit=60da3abdb03582811571ed32b74912332d26e38c

**快照与分类**：B20261125\-248；分配器与内存布局

**缺陷摘要**：dync 0\.4\.0的VecCopy使用对齐为1的Vec\<MaybeUninit\<u8\>\>作为底层存储，通过安全API直接重解释为对齐大于1的T的引用，构造出无效未对齐值触发Miri UB，0\.5\.0改用感知元素对齐的VecVoid分配，运行结果正常。

**根因链与修复**：VecCopy以对齐1的Vec\<MaybeUninit\<u8\>\>保存元素，类型访问器将地址转为高对齐T的引用，不能保证满足T对齐；已测4096对齐见证触发未对齐引用UB。0\.5\.0用携带ElemInfo对齐信息的VecVoid分配，按T真实对齐分配；不宣称每个align\>1类型每次都必然失败。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/vec\_copy\.rs","function":"VecCopy::get\_ref\_as","sink":"Reinterprets the byte\-backed pointer as *const T \(:522\) and forms \&*ptr\.add\(i\) \(:523\); for any T with align \> 1 the reference address is unaligned, which is UB on construction","vulnerable\_line":523\},\{"file":"src/vec\_copy\.rs","function":"VecCopy::with\_capacity / VecCopy::new","sink":"Allocates the backing store as Vec::with\_capacity\(n \* element\_size\) bytes \(:123\), so the allocation carries alignment 1 instead of align\_of::\<T\>\(\)","vulnerable\_line":123\},\{"file":"src/vec\_copy\.rs","function":"the remaining typed accessors \(get\_as / get\_mut\_as / index\_as and the unchecked variants\)","sink":"The same reinterpretation appears at :498, :506, :514 and :530; all five sites share the single cause above and are not claimed as separate findings","vulnerable\_line":498\}\]

**旧臂结果**：vulnerable版本0\.4\.0双profile触发未对齐引用的解释器UB，返回rc1

**新臂结果**：fixed版本0\.5\.0双profile运行干净，返回rc0，通过对齐感知的VecVoid分配修复缺陷

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\_4\_0\_misaligned\_ref\_rc1\_interpreter\_UB\_unaligned\_reference\_on\_both\_profiles\_fixed\_0\_5\_0\_rc0\_clean\_with\_asserted\_value\_on\_both\_profiles\_legal\_control\_u8\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=neither dync version enables a non\-default feature on the path that reaches the defect; the four harness packages differ only in the dync path dependency version \(0\.4\.0 vs 0\.5\.0\) and the bin \(legal\_control vs misaligned\_ref\), with old/new bin sources byte\-identical within each arm；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API\-reachable unaligned reference on pinned x86\_64 default Stacked Borrows, realized on the vulnerable arm in both profiles through a \#\[repr\(align\(4096\)\)\] element and fixed on the fixed arm in both profiles by the alignment\-aware VecVoid allocation, plus a single\-threaded u8 control that isolates the pipeline from the alignment bug; the record does not claim whole\-crate UB absence and does not prove first\-fixed\-release status for any version other than 0\.5\.0

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-dyc\-ub\-old/src/bin/misaligned\_ref\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-116 linked\_list\_allocator

**身份**：MRG\-CRATES\-LINKEDLISTALLOC\-0001；crate：linked\_list\_allocator；仓库：[来源](https://github.com/rust-osdev/linked-list-allocator)

**版本对**：0\.10\.1 → 0\.10\.2；原修复版本字段：0\.10\.2

**来源线索**：alias\_ids=\["RUSTSEC\-2022\-0063","CVE\-2022\-36086","GHSA\-xg8p\-34w2\-j49j"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2022-0063)","[来源](https://github.com/rust-osdev/linked-list-allocator/commit/013b0758643943e8df5b17bbb495460ff47e8bbf)","[来源](https://github.com/rust-osdev/linked-list-allocator)","[来源](https://crates.io/api/v1/crates/linked_list_allocator/0.10.1/download)","[来源](https://crates.io/api/v1/crates/linked_list_allocator/0.10.2/download)"\]

**修复定位**：fix\_commit=013b0758643943e8df5b17bbb495460ff47e8bbf

**快照与分类**：B20261125\-248；分配器与内存布局

**缺陷摘要**：Hole元数据尺寸/对齐后的几何边界未重检，并在空堆extend时构造空NonNull；修复臂校验或累积不足尺寸的扩展。

**根因链与修复**：触发：0\.10\.1的HoleList::new仅校验Hole最小尺寸，扣除对齐填充后未重校验剩余空间，Heap::extend将小于最小尺寸的请求上取整为16写入完整Hole，空堆场景下直接用空指针构造NonNull。错位：元数据写入边界无防护，空指针NonNull构造无断言拦截。后果：触发三处不同的Miri UB诊断，静默丢弃8字节堆内存，越界写入堆元数据。修复：0\.10\.2新增尺寸校验、空堆断言，新增pending\_extend字段累积不足最小尺寸的扩展请求，移除过小即空的静默分支。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/hole\.rs","function":"HoleList::new","sink":":330\-346 in 0\.10\.1: the only check is assert\_eq\!\(size\_of::\<Hole\>\(\), Self::min\_size\(\)\), then let aligned\_hole\_addr = align\_up\(hole\_addr, align\_of::\<Hole\>\(\)\); and an immediate ptr\.write\(Hole \{ size: hole\_size \- \(\(aligned\_hole\_addr as usize\) \- \(hole\_addr as usize\)\), next: None \}\); at :335\-338\. This is the defect: the padding is subtracted from the recorded size but the remainder is never re\-checked against size\_of::\<Hole\>\(\)\. It is declared pub unsafe fn, so the crate treats the length as the caller's responsibility, but the safe Heap::from\_slice is the caller that hands it an unchecked slice length\."\},\{"file":"src/lib\.rs","function":"Heap::new and Heap::from\_slice","sink":"Heap::new at :117\-125 decides if heap\_size \< HoleList::min\_size\(\) \{ Self::empty\(\) \} at :118\-119, silently discarding the caller memory and producing a heap whose bottom and top are both null; from\_slice at :132\-139 is the SAFE pub fn that forwards a caller slice straight into that constructor\. Advisory bullet 3 names exactly this path as the accidental way to end up extending an empty heap, and the state probe pins it with no UB at all\."\},\{"file":"src/hole\.rs","function":"HoleList::new \(fixed arm\)","sink":":343\-372 in 0\.10\.2: assert\!\(hole\_size \>= size\_of::\<Hole\>\(\)\); at :345:9, then requested\_hole\_size and let aligned\_hole\_size = align\_down\_size\(requested\_hole\_size, align\_of::\<Hole\>\(\)\); at :347\-349, then assert\!\(aligned\_hole\_size \>= size\_of::\<Hole\>\(\)\); at :350:9 before the write, which now uses size: aligned\_hole\_size, and records the truncation in pending\_extend: \(requested\_hole\_size \- aligned\_hole\_size\) as u8,\."\},\{"file":"src/lib\.rs","function":"Heap::extend and HoleList::extend","sink":":206\-212 in 0\.10\.1: let layout = Layout::from\_size\_align\(by, 1\)\.unwrap\(\); then self\.holes\.deallocate\(NonNull::new\_unchecked\(top as \*mut u8\), layout\); at :210 followed by self\.holes\.top = self\.holes\.top\.add\(by\);\. align\_layout inside deallocate raises any size below 16 to 16, so a 1\-byte extension writes a 16\-byte Hole at the old top and, when the heap is empty, wraps a null pointer in NonNull::new\_unchecked\. Replaced in 0\.10\.2 by a one\-line delegation at :260\-262 to HoleList::extend at hole\.rs:456\-492, which asserts \!self\.top\.is\_null\(\) at :457:9, accumulates sub\-minimum requests in pending\_extend, aligns growth down to a Hole multiple and saves the remainder\."\},\{"file":"src/hole\.rs","function":"make\_hole","sink":":433\-442 in 0\.10\.1: let hole\_addr = addr\.cast::\<Hole\>\(\); then a debug\_assert\_eq\!\(addr as usize % align\_of::\<Hole\>\(\), 0, \\"Hole address not aligned\!\\"\) followed by hole\_addr\.write\(Hole \{ size, next: None \}\); at :440:5\. The alignment requirement is a debug\_assert, so it disappears in release builds, and the write extent is whatever size the caller passed after align\_layout rounding\. This is the site that produces the 16\-byte access at the end of the 64\-byte region in bin 2\."\},\{"file":"src/hole\.rs","function":"HoleList::empty \(fixed arm, not\(const\_mut\_refs\) variant\)","sink":":260\-270 in 0\.10\.2: the non\-const body still initialises only first, bottom and top, so the new field is missing and the published artifact does not compile under default\-features = false \(E0063 at :262:9\)\. The const variant at :274\-284 does set pending\_extend: 0\. This is a packaging defect in the fix release, not a memory\-safety one; it is disclosed in build\_environment\.packaging\_note and worked around symmetrically on both arms\."\}\]

**旧臂结果**：0\.10\.1旧臂六次UB/rc1：Hole元数据越界写两种表现与空指针NonNull构造；完整24格中18clean为两臂合计，不属于旧臂18次。

**新臂结果**：0\.10\.2新臂12次rc0，其中六次进程内捕获新增断言panic，其他场景正常。const\_mut\_refs对称启用；不启用时E0063属于打包设置问题，不是主差分编译门。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：24格正式矩阵全部在第二日志目录复现，逐格rc/verdict/span一致；六旧UB、12新rc0、其余六旧控制rc0。新臂六格捕获panic。另保留部分被取代的align1 scratch首轮，不将其计为正式目标证据。

**环境与profile**：rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)，Miri 0\.1\.0；x86\_64；debug/release；空MIRIFLAGS/RUSTFLAGS，默认SB；两臂default\-features=false且显式features=\[const\_mut\_refs\]，无registry闭包。0\.10\.2不启用该feature时HoleList::empty缺pending\_extend，E0063；对称feature是setup规避，不算主UB差分。

**技术证据边界**：前两缺陷bin通过safe Heap::from\_slice可达，第三经声明的unsafe Heap::extend入口；三类诊断只支持选定范围。advisory第四条未对齐扩展仅静态分析。打包E0063不是主编译门；首轮align1 scratch使旧扩展提前debug\_assert，属被正式矩阵取代的探索记录；上游回归测试只引用意图未执行。

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-of\-old/src/bin/defect\_unaligned\_short\_from\_slice\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-117 obstack

**身份**：MRG\-CRATES\-OBSTACK\-0001；crate：obstack；仓库：[来源](https://github.com/petertodd/rust-obstack)

**版本对**：0\.1\.3 → 0\.1\.4；原修复版本字段：0\.1\.4

**来源线索**：alias\_ids=\["RUSTSEC\-2020\-0040","CVE\-2020\-35894","GHSA\-85j6\-f8j6\-q26x"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2020-0040)","[来源](https://github.com/petertodd/rust-obstack/issues/4)"\]

**修复定位**：fix\_commit=2a6c76e073cb2b339938f9f01d36ff758d0145b3

**快照与分类**：B20261125\-248；分配器与内存布局

**缺陷摘要**：obstack 0\.1\.3 分配器对齐填充算术错误，release 下构造出未对齐 256 字节的引用触发 UB，debug 下提前 panic，0\.1\.4 修复公式后双 profile 运行干净

**根因链与修复**：State::alloc 错误使用 start % alignment 计算对齐填充而非正确补数公式，触发位错推进分配指针，使得 push\_copy 以 32 对齐地址强转生成要求 256 对齐的可变引用。debug 构建被 crate 自带 debug\_assert 拦截 panic，release 构建无该检查直接触发生成未对齐引用的 UB。0\.1\.4 替换为正确的补数填充公式后，两个 profile 均可返回 256 对齐地址且运行干净。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/lib\.rs","function":"State::\<A\>::alloc \(0\.1\.3\); push\_copy consumes it","sink":"let padding = start\_ptr as usize % alignment; is the complement of the bytes needed to reach the next alignment boundary; it is then only debug\-asserted to be zero \(line 325\) and used to advance the tip, so push\_copy's \&mut *\(self\.alloc\(\&value\) as *mut T\) \(line 119\) can build an unaligned reference when debug assertions are off","vulnerable\_line":322\}\]

**旧臂结果**：版本0\.1\.3：debug模式下触发crate自带debug\_assert\_eq\!\(padding,0\)断言失败rc101，未生成未对齐引用UB；release模式下触发解释器UB：构造要求256字节对齐但实际仅32字节对齐的引用，返回rc1。合法控制程序在双版本双配置下均rc0。

**新臂结果**：版本0\.1\.4：debug与release模式均使用正确补码计算padding，生成符合256字节对齐要求的地址，程序运行完成rc0，无任何未定义行为。合法控制程序运行结果与旧版完全一致。

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=8（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_0\_1\_3\_unaligned\_ref\_profile\_split\_debug\_rc101\_crate\_debug\_assert\_padding\_zero\_and\_release\_rc1\_interpreter\_unaligned\_reference\_UB\_fixed\_0\_1\_4\_rc0\_debug\_and\_release\_with\_asserted\_256\_aligned\_address\_legal\_control\_push\_copy\_u8\_u16\_u32\_rc0\_both\_versions\_both\_profiles

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=obstack declares no \[features\] on either version; the four harness packages differ only in the obstack path dependency version \(0\.1\.3 vs 0\.1\.4\) and the bin \(legal\_control vs unaligned\_ref\), with old/new bin sources byte\-identical within each arm；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API\-reachable unaligned\-reference exposure on pinned x86\_64 default Stacked Borrows, realized in the vulnerable release cell and blocked in the vulnerable debug cell by the crate's own debug\_assert, plus a sound push\_copy legal control on both versions; the fixed release computes correct padding so the identical safe program is clean on both profiles; not whole\-crate UB absence, not a first\-fixed\-release proof for any version other than 0\.1\.4

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-ob\-ub\-old/src/bin/unaligned\_ref\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：repair input是否已入包

### A\-118 rand\_core

**身份**：MRG\-CRATES\-RANDCORE\-0001；crate：rand\_core；仓库：[来源](https://github.com/rust-lang-nursery/rand)

**版本对**：0\.4\.0 → 0\.4\.2；原修复版本字段：0\.4\.2

**来源线索**：alias\_ids=\["RUSTSEC\-2019\-0035","CVE\-2020\-25576","GHSA\-mmc9\-pwm7\-qj5w"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2019-0035)","[来源](https://github.com/rust-random/rand/blob/master/rand_core/CHANGELOG.md#050---2019-06-06)"\]

**修复定位**：未记录

**快照与分类**：B20261125\-248；分配器与内存布局

**缺陷摘要**：rand\_core 0\.4\.0的fill\_bytes和next\_u64实现未校验字节缓冲区对齐，通过裸指针强转构造未对齐引用或跨元素读取，触发14处Miri UB，0\.4\.2完全删除有问题的快速路径修复问题。

**根因链与修复**：字节窗口对齐未校验就构造整数块引用，next\_u64还从\[u32\]元素引用跨元素转读u64，导致未对齐及SB标签失效。修复删除fill快速路径并以ptr::read\_unaligned处理next\_u64；不把跨元素路径误写为仅初始化问题。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/block\.rs","function":"BlockRng::fill\_bytes","sink":"\&mut *\(dest\[filled\.\.\]\.as\_mut\_ptr\(\) as *mut \<R as BlockRngCore\>::Results\) inside the x86/x86\_64\-only fast path \(:233\-241 in 0\.4\.0\); deleted in 0\.4\.2"\},\{"file":"src/block\.rs","function":"BlockRng64::fill\_bytes","sink":"::core::mem::transmute\(dest\[filled\.\.\]\.as\_mut\_ptr\(\)\) inside the same x86/x86\_64 fast path \(:440\-448 in 0\.4\.0\); deleted in 0\.4\.2\. Same construct, not named in the advisory affected\.functions block, so its cells are disclosed rather than scored"\},\{"file":"src/block\.rs","function":"BlockRng::next\_u64","sink":"unsafe \{ *\(\&results\[index\] as *const u32 as *const u64\) \} \(:186 in 0\.4\.0\); replaced in 0\.4\.2 by ptr::read\_unaligned\(results\[index\.\.index\+2\]\.as\_ptr\(\) as *const u64\)"\}\]

**旧臂结果**：rand\_core 0\.4\.0的14个缺陷单元格触发rc1解释器UB，其中6个next\_u64单元格报告访问时标签不存在于借用栈，8个fill\_bytes单元格报告构造未对齐引用的无效值，其余控制单元格运行正常

**新臂结果**：rand\_core 0\.4\.2的所有单元格均rc0正常运行，无UB、无panic、无编译门，对应相同程序可打印完整完成行

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=40（保持原口径，非统一每臂重复次数）；原回执：40\_cell\_matrix\_reproduced\_in\_a\_second\_log\_directory\_with\_per\_cell\_rc\_equality\_and\_per\_cell\_diagnostic\_family\_equality\_all\_twenty\_0\_4\_2\_cells\_rc0\_clean\_all\_fourteen\_0\_4\_0\_defect\_cells\_rc1\_interpreter\_UB\_eight\_unaligned\_reference\_and\_six\_stacked\_borrows\_tag\_none\_compile\_gate\_none\_panic\_derived\_cells\_zero

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(9b296973b 2025\-07\-25\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；RUSTFLAGS=空字符串；features=default features on both arms \(no\_std\-compatible build, serde1 off\); neither release has a build script\.；seed=Miri default \(no explicit \-Zmiri\-seed\); one deterministic configuration per cell

**技术证据边界**：默认SB完整40格，旧14UB分为八未对齐与六next\_u64标签失效，新20格rc0；BlockRng64两个UB格为同构旁证，不属于advisory计分函数。0\.4\.1不是可用对照；不宣称上游回归测试实际执行。

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-rnc\-old/src/bin/next\_u64\_cross\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：修复定位、repair input是否已入包

---

## 其他不变量与类型契约

Pod与残余泛型槽类型不匹配等主导类型契约问题。

### A\-119 bytemuck

**身份**：MRG\-CRATES\-BYTEMUCK\-0001；crate：bytemuck；仓库：[来源](https://github.com/Lokathor/bytemuck)

**版本对**：1\.6\.3 → 1\.7\.0；原修复版本字段：1\.7\.0

**来源线索**：advisory\_urls=\["[来源](https://github.com/Lokathor/bytemuck/pull/65)","[来源](https://raw.githubusercontent.com/Lokathor/bytemuck/main/changelog.md)"\]；fix\_pr=[来源](https://github.com/Lokathor/bytemuck/pull/65)

**修复定位**：fix\_commit=51fd308a5793af14aea19281944ee869675a2699；fix\_pr=[来源](https://github.com/Lokathor/bytemuck/pull/65)

**快照与分类**：B20260921\-003；其他不变量与类型契约

**缺陷摘要**：bytemuck 1\.6\.3无条件为原始指针、Option\<NonNull\>实现Pod，允许通过安全API非法整数指针转换，1\.7\.0将这些impl默认禁用 gated在非默认特性后修复

**根因链与修复**：触发：旧版bytemuck为指针类型无条件实现Pod，允许安全API下任意整数指针转换。错位：该实现违背Pod trait的类型契约，引入未定义行为风险。修复：新版将相关impl默认关闭，仅启用特定opt\-in特性才可使用，默认编译拒绝非法实现。

**unsafe与源位置**：unsafe\_locations=\["vendor/bytemuck\-1\.6\.3/src/pod\.rs:61 unconditionally implements Pod for *mut T","vendor/bytemuck\-1\.6\.3/src/pod\.rs:62 unconditionally implements Pod for *const T","vendor/bytemuck\-1\.6\.3/src/pod\.rs:63 unconditionally implements Pod for Option\<NonNull\<T\>\>","vendor/bytemuck\-1\.7\.0/src/pod\.rs:61\-66 gates the same three impls behind unsound\_ptr\_pod\_impl"\]；source\_locator\_hints=\[\{"file":"src/lib\.rs","impls":"Pod for pointers"\}\]

**旧臂结果**：bytemuck 1\.6\.3在3轮编译验证中全部编译通过退出码为0，允许非法将指针、NonNull类型标记为Pod类型，存在编译期类型健全性漏洞

**新臂结果**：1\.7\.0默认配置三次编译rc101/E0277；修复臂不执行，属编译门。显式启用unsound\_ptr\_pod\_impl的兼容探针三次编译rc0；普通Pod两端点控制共24个测试执行rc0。

**编译门**：原负例修复臂不执行，属编译门；控制臂结果另列

**重复与对照**：原字段 repetitions=3（保持原口径，非统一每臂重复次数）；原回执：3\_rounds\_compile\_only\_positive\_1\.6\.3\_exit0; 3\_rounds\_fixed\_1\.7\.0\_default\_negative\_E0277\_exit101; 3\_rounds\_fixed\_1\.7\.0\_unsound\_ptr\_pod\_impl\_compatibility\_positive\_exit0; 2\_releases\_x\_3\_rounds\_Miri\_semantic\_controls\_24\_tests\_exit0

**环境与profile**：toolchain=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\), cargo 1\.90\.0\-nightly \(9b296973b 2025\-07\-25\), Miri 0\.1\.0 \(adcb3d3b4c 2025\-07\-31\)；miriflags=\-Zmiri\-tree\-borrows for ordinary Pod semantic controls only

**技术证据边界**：仅限本条已记录见证与配置；不代表整个crate无UB。

**复现harness**：batch\-20261108\-156/cases/MRG\-CRATES\-BYTEMUCK\-0001/harness\-bytemuck\-pointer\-vulnerable\-1\.6\.3/src/lib\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=是；repair input是否已入包=否

**本条缺失项**：无

### A\-120 eyre

**身份**：MRG\-CRATES\-EYRE\-0001；crate：eyre；仓库：[来源](https://github.com/eyre-rs/eyre)

**版本对**：0\.6\.11 → 0\.6\.12；原修复版本字段：0\.6\.12

**来源线索**：alias\_ids=\["RUSTSEC\-2024\-0021","GHSA\-4v52\-7q2x\-v4xj"\]；advisory\_urls=\["[来源](https://rustsec.org/advisories/RUSTSEC-2024-0021)"\]

**修复定位**：未记录

**快照与分类**：B20261125\-248；其他不变量与类型契约

**缺陷摘要**：eyre 0\.6\.11的Report::downcast后context\_drop\_rest函数错误将上下文残留槽转型为不匹配的泛型类型执行析构，触发越界内存访问的未定义行为，升级至0\.6\.12修正槽类型转型逻辑后修复

**根因链与修复**：downcast移出目标值后context\_drop\_rest把剩余ContextError槽转为错误D/E泛型类型，用E的drop glue操作D存储，类型大小不同时访问超出分配。0\.6\.12让各剩余槽转换为真实类型；不需要panic才触发。

**unsafe与源位置**：unsafe\_locations=\[\{"file":"src/error\.rs","function":"context\_drop\_rest","sink":"e\.cast::\<ErrorImpl\<ContextError\<ManuallyDrop\<E\>, E\>\>\>\(\)\.into\_box\(\) on a slot holding D","vulnerable\_line":701\}\]

**旧臂结果**：触发未定义行为：指针所需可解引用字节数超出分配实际剩余大小，执行drop\_in\_place时越界，进程退出码1

**新臂结果**：无对应未定义行为，进程退出码0

**编译门**：无已确认主差分编译门；按运行结果/原回执阅读

**重复与对照**：原字段 repetitions=2（保持原口径，非统一每臂重复次数）；原回执：vulnerable\_exit\_1\_fixed\_exit\_0

**环境与profile**：rustc=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；miri=rustc 1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；cargo=1\.90\.0\-nightly \(adcb3d3b4 2025\-07\-31\)；host=x86\_64\-unknown\-linux\-gnu；MIRIFLAGS=空字符串；features=crate default features; harness path\-dependency, no extra features enabled；seed=Miri default \(no explicit \-Zmiri\-seed\); deterministic single configuration, default Stacked Borrows

**技术证据边界**：safe\-API wrap\_err/downcast trigger on pinned x86\_64 default Stacked Borrows only; not whole\-crate UB absence or first\-fixed\-release proof

**复现harness**：batch\-20261125\-248/checkpoint\-v1/harness/probe\-eyre\-old/src/bin/wrong\_type\_drop\.rs

**保留治理字段**：人工复核状态=deferred；api\_contract\_change=否；repair input是否已入包=未记录

**本条缺失项**：修复定位、repair input是否已入包

---

## 附录：批次序索引

按snapshot\_batch升序，批内按crate与case\_id排序；最后31条在原子清单共用B20261125\-248快照，不推测各条独立验证轮次。

### B20260921\-003（10条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-119|bytemuck|MRG\-CRATES\-BYTEMUCK\-0001|其他不变量与类型契约|
|A\-009|compact\_str|MRG\-CRATES\-COMPACTSTR\-0002|初始化与值有效性|
|A\-015|hashbrown|MRG\-CRATES\-HASHBROWN\-0001|初始化与值有效性|
|A\-063|lru|MRG\-CRATES\-LRU\-0001|生命周期与借用别名|
|A\-099|lru|MRG\-CRATES\-LRU\-0003|析构与panic安全|
|A\-047|slab|MRG\-CRATES\-SLAB\-0001|边界与整数溢出|
|A\-049|smallvec|MRG\-CRATES\-SMALLVEC\-0001|边界与整数溢出|
|A\-025|tokio|MRG\-CRATES\-TOKIO\-0001|初始化与值有效性|
|A\-087|tokio|MRG\-CRATES\-TOKIO\-0002|并发与线程安全|
|A\-072|zerocopy|MRG\-CRATES\-ZEROCOPY\-0001|生命周期与借用别名|

### B20260921\-004（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-114|compact\_str|MRG\-CRATES\-COMPACTSTR\-0001|分配器与内存布局|

### B20260921\-005（3条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-095|hashbrown|MRG\-CRATES\-HASHBROWN\-0002|析构与panic安全|
|A\-070|self\_cell|MRG\-CRATES\-SELFCELL\-0001|生命周期与借用别名|
|A\-022|simd\-json\-derive|MRG\-CRATES\-SIMDJSONDERIVE\-0001|初始化与值有效性|

### B20260921\-006（2条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-030|crossbeam\-epoch|MRG\-CRATES\-CROSSBEAMEPOCH\-0001|边界与整数溢出|
|A\-066|ouroboros|MRG\-CRATES\-OUROBOROS\-0001|生命周期与借用别名|

### B20260921\-007（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-026|bumpalo|MRG\-CRATES\-BUMPALO\-0001|边界与整数溢出|

### B20260921\-008（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-027|bytes|MRG\-CRATES\-BYTES\-0001|边界与整数溢出|

### B20260922\-009（7条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-059|dashmap|MRG\-CRATES\-DASHMAP\-0001|生命周期与借用别名|
|A\-013|flatbuffers|MRG\-CRATES\-FLATBUFFERS\-0001|初始化与值有效性|
|A\-061|futures\-task|MRG\-CRATES\-FUTURESTASK\-0001|生命周期与借用别名|
|A\-078|futures\-util|MRG\-CRATES\-FUTURESUTIL\-0001|并发与线程安全|
|A\-014|generic\-array|MRG\-CRATES\-GENERICARRAY\-0001|初始化与值有效性|
|A\-038|imageproc|MRG\-CRATES\-IMAGEPROC\-0001|边界与整数溢出|
|A\-084|spin|MRG\-CRATES\-SPIN\-0001|并发与线程安全|

### B20260922\-010（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-077|fragile|MRG\-CRATES\-FRAGILE\-0001|并发与线程安全|

### B20260922\-011（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-056|arc\-swap|MRG\-CRATES\-ARCSWAP\-0001|生命周期与借用别名|

### B20260922\-012（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-037|iced\-x86|MRG\-CRATES\-ICEDX86\-0001|边界与整数溢出|

### B20260922\-013（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-064|nano\_arena|MRG\-CRATES\-NANOARENA\-0001|生命周期与借用别名|

### B20260922\-015（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-107|scratchpad|MRG\-CRATES\-SCRATCHPAD\-0001|析构与panic安全|

### B20260923\-016（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-112|thin\-vec|MRG\-CRATES\-THINVEC\-0001|析构与panic安全|

### B20260923\-017（7条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-001|array\-queue|MRG\-CRATES\-ARRAYQUEUE\-0001|初始化与值有效性|
|A\-092|circular\-buffer|MRG\-CRATES\-CIRCULARBUFFER\-0001|析构与panic安全|
|A\-034|fast\-float2|MRG\-CRATES\-FASTFLOAT2\-0001|边界与整数溢出|
|A\-042|lz4\_flex|MRG\-CRATES\-LZ4FLEX\-0001|边界与整数溢出|
|A\-110|stable\-vec|MRG\-CRATES\-STABLEVEC\-0001|析构与panic安全|
|A\-113|unicycle|MRG\-CRATES\-UNICYCLE\-0001|析构与panic安全|
|A\-053|xmas\-elf|MRG\-CRATES\-XMASELF\-0001|边界与整数溢出|

### B20260923\-018（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-024|static\-alloc|MRG\-CRATES\-STATICALLOC\-0001|初始化与值有效性|

### B20260923\-019（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-089|array\-init\-cursor|MRG\-CRATES\-ARRAYINITCURSOR\-0001|析构与panic安全|

### B20260923\-020（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-055|anyhow|MRG\-CRATES\-ANYHOW\-0001|生命周期与借用别名|

### B20260923\-021（5条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-006|cdr|MRG\-CRATES\-CDR\-0001|初始化与值有效性|
|A\-096|heapless|MRG\-CRATES\-HEAPLESS\-0001|析构与panic安全|
|A\-043|ms3d|MRG\-CRATES\-MS3D\-0001|边界与整数溢出|
|A\-102|qwutils|MRG\-CRATES\-QWUTILS\-0001|析构与panic安全|
|A\-071|smallbox|MRG\-CRATES\-SMALLBOX\-0001|生命周期与借用别名|

### B20260923\-022（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-091|byte\_struct|MRG\-CRATES\-BYTESTRUCT\-0001|析构与panic安全|

### B20260923\-023（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-093|containers|MRG\-CRATES\-CONTAINERS\-0001|析构与panic安全|

### B20260924\-024（3条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-090|arrow2|MRG\-CRATES\-ARROW2\-0001|析构与panic安全|
|A\-057|av\-data|MRG\-CRATES\-AVDATA\-0001|生命周期与借用别名|
|A\-094|futures\-util|MRG\-CRATES\-FUTURESUTIL\-0002|析构与panic安全|

### B20260924\-025（4条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-029|capnp|MRG\-CRATES\-CAPNP\-0001|边界与整数溢出|
|A\-081|lock\_api|MRG\-CRATES\-LOCKAPI\-0001|并发与线程安全|
|A\-021|safe\-transmute|MRG\-CRATES\-SAFETRANSMUTE\-0001|初始化与值有效性|
|A\-085|thread\_local|MRG\-CRATES\-THREADLOCAL\-0001|并发与线程安全|

### B20260926\-031（6条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-031|cryptoki|MRG\-CRATES\-CRYPTOKI\-0001|边界与整数溢出|
|A\-011|csv\-sniffer|MRG\-CRATES\-CSVSNIFFER\-0001|初始化与值有效性|
|A\-097|http|MRG\-CRATES\-HTTP\-0001|析构与panic安全|
|A\-082|metrics\-util|MRG\-CRATES\-METRICSUTIL\-0001|并发与线程安全|
|A\-105|rocket\_http|MRG\-CRATES\-ROCKETHTTP\-0001|析构与panic安全|
|A\-108|sized\-chunks|MRG\-CRATES\-SIZEDCHUNKS\-0001|析构与panic安全|

### B20260926\-032（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-017|marc|MRG\-CRATES\-MARC\-0001|初始化与值有效性|

### B20261001\-036（5条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-075|conquer\-once|MRG\-CRATES\-CONQUERONCE\-0001|并发与线程安全|
|A\-076|conqueue|MRG\-CRATES\-CONQUEUE\-0001|并发与线程安全|
|A\-079|hashconsing|MRG\-CRATES\-HASHCONSING\-0001|并发与线程安全|
|A\-106|rtrb|MRG\-CRATES\-RTRB\-0001|析构与panic安全|
|A\-109|skiplist|MRG\-CRATES\-SKIPLIST\-0001|析构与panic安全|

### B20261006\-059（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-012|direct\_ring\_buffer|MRG\-CRATES\-DIRECTRINGBUFFER\-0001|初始化与值有效性|

### B20261006\-062（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-035|grid|MRG\-CRATES\-GRID\-0001|边界与整数溢出|

### B20261006\-066（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-045|rustdx|MRG\-CRATES\-RUSTDX\-0001|边界与整数溢出|

### B20261007\-069（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-100|once\_cell|MRG\-CRATES\-ONCECELL\-0001|析构与panic安全|

### B20261007\-072（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-044|partial\_sort|MRG\-CRATES\-PARTIALSORT\-0001|边界与整数溢出|

### B20261007\-073（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-111|stack\_collections|MRG\-CRATES\-STACKCOLLECTIONS\-0001|析构与panic安全|

### B20261014\-081（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-028|caja|MRG\-CRATES\-CAJA\-0001|边界与整数溢出|

### B20261014\-082（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-039|jxl\-grid|MRG\-CRATES\-JXLGRID\-0001|边界与整数溢出|

### B20261015\-083（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-040|jxl\-grid|MRG\-CRATES\-JXLGRID\-0002|边界与整数溢出|

### B20261015\-084（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-041|jxl\-grid|MRG\-CRATES\-JXLGRID\-0003|边界与整数溢出|

### B20261016\-086（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-002|ascii|MRG\-CRATES\-ASCII\-0001|初始化与值有效性|

### B20261017\-087（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-004|borrowck\_sacrifices|MRG\-CRATES\-BORROWCK\-SACRIFICES\-0001|初始化与值有效性|

### B20261017\-088（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-023|stackvector|MRG\-CRATES\-STACKVECTOR\-0001|初始化与值有效性|

### B20261017\-090（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-032|dahl\-salso|MRG\-CRATES\-DAHLSALSO\-0001|边界与整数溢出|

### B20261017\-091（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-048|smallbitvec|MRG\-CRATES\-SMALLBITVEC\-0001|边界与整数溢出|

### B20261018\-092（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-054|xxhash\-rust|MRG\-CRATES\-XXHASH\-RUST\-0001|边界与整数溢出|

### B20261018\-093（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-069|salsa|MRG\-CRATES\-SALSA\-RUST\-0001|生命周期与借用别名|

### B20261019\-094（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-104|rkyv|MRG\-CRATES\-RKYV\-0001|析构与panic安全|

### B20261020\-095（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-103|ringbuf|MRG\-CRATES\-RINGBUF\-0001|析构与panic安全|

### B20261022\-100（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-058|crossbeam\-epoch|MRG\-CRATES\-CROSSBEAMEPOCH\-0002|生命周期与借用别名|

### B20261025\-104（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-088|aligned\_box|MRG\-CRATES\-ALIGNEDBOX\-0001|析构与panic安全|

### B20261108\-153（1条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-003|ash|MRG\-CRATES\-ASH\-0001|初始化与值有效性|

### B20261125\-248（31条）

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-073|abox|MRG\-CRATES\-ABOX\-0001|并发与线程安全|
|A\-074|atom|MRG\-CRATES\-ATOM\-0001|并发与线程安全|
|A\-005|bra|MRG\-CRATES\-BRA\-0001|初始化与值有效性|
|A\-007|claxon|MRG\-CRATES\-CLAXON\-0001|初始化与值有效性|
|A\-008|compact\_arena|MRG\-CRATES\-COMPACTARENA\-0001|初始化与值有效性|
|A\-010|crossbeam\-queue|MRG\-CRATES\-CROSSBEAMQUEUE\-0001|初始化与值有效性|
|A\-115|dync|MRG\-CRATES\-DYNC\-0001|分配器与内存布局|
|A\-060|error\-stack|MRG\-CRATES\-ERRORSTACK\-0001|生命周期与借用别名|
|A\-120|eyre|MRG\-CRATES\-EYRE\-0001|其他不变量与类型契约|
|A\-033|fast\-able|MRG\-CRATES\-FASTABLE\-0001|边界与整数溢出|
|A\-036|i\_tree|MRG\-CRATES\-ITREE\-0001|边界与整数溢出|
|A\-098|imbl\-sized\-chunks|MRG\-CRATES\-IMBLSIZEDCHUNKS\-0001|析构与panic安全|
|A\-062|intaglio|MRG\-CRATES\-INTAGLIO\-0001|生命周期与借用别名|
|A\-080|late\-static|MRG\-CRATES\-LATESTATIC\-0001|并发与线程安全|
|A\-116|linked\_list\_allocator|MRG\-CRATES\-LINKEDLISTALLOC\-0001|分配器与内存布局|

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-016|lzf|MRG\-CRATES\-LZF\-0001|初始化与值有效性|
|A\-018|memoffset|MRG\-CRATES\-MEMOFFSET\-0001|初始化与值有效性|
|A\-065|nanorand|MRG\-CRATES\-NANORAND\-0001|生命周期与借用别名|
|A\-117|obstack|MRG\-CRATES\-OBSTACK\-0001|分配器与内存布局|
|A\-101|ordered\-float|MRG\-CRATES\-ORDEREDFLOAT\-0001|析构与panic安全|
|A\-067|rand|MRG\-CRATES\-RAND\-0001|生命周期与借用别名|
|A\-118|rand\_core|MRG\-CRATES\-RANDCORE\-0001|分配器与内存布局|
|A\-068|ref\-swap|MRG\-CRATES\-REFSWAP\-0001|生命周期与借用别名|
|A\-083|reffers|MRG\-CRATES\-REFFERS\-0001|并发与线程安全|
|A\-019|reorder|MRG\-CRATES\-REORDER\-0001|初始化与值有效性|
|A\-020|rgb|MRG\-CRATES\-RGB\-0001|初始化与值有效性|
|A\-046|simple\-slab|MRG\-CRATES\-SIMPLESLAB\-0001|边界与整数溢出|
|A\-050|stack|MRG\-CRATES\-STACK\-0001|边界与整数溢出|
|A\-051|surrealkv|MRG\-CRATES\-SURREALKV\-0001|边界与整数溢出|
|A\-086|ticketed\_lock|MRG\-CRATES\-TICKETEDLOCK\-0001|并发与线程安全|

|A级编号|crate|case\_id|缺陷族|
|---|---|---|---|
|A\-052|transpose|MRG\-CRATES\-TRANSPOSE\-0001|边界与整数溢出|

---

## 附录：字段缺失清单

缺失统计以本篇最终显示字段为准；“原root\_cause\_summary”缺失与可从ub\_category\.mechanism整理的根因链区分。修复版本字段缺失不等于没有验证端点，repair input未记录不等于未入包。

### 缺失数量

|字段|缺失条数|口径|
|---|---|---|
|repository|2|按本篇A级编号列示|
|api\_contract\_change|58|按本篇A级编号列示|
|修复版本字段|9|按本篇A级编号列示|
|复现harness|14|按本篇A级编号列示|
|repair input是否已入包|55|按本篇A级编号列示|
|unsafe与源位置|6|按本篇A级编号列示|
|修复定位|5|按本篇A级编号列示|
|原root\_cause\_summary|4|按本篇A级编号列示|
|advisory与PR线索|3|按本篇A级编号列示|
|新臂逐次rc与诊断|2|按本篇A级编号列示|
|重复与对照|2|按本篇A级编号列示|

### repository（2条）

A\-001、A\-057

### api\_contract\_change（58条）

A\-001、A\-002、A\-003、A\-004、A\-006、A\-011、A\-012、A\-014、A\-015、A\-017、A\-021、A\-023、A\-029、A\-031、A\-032、A\-034、A\-035、A\-040、A\-041、A\-042、A\-043、A\-044、A\-045、A\-048、A\-053、A\-054、A\-056、A\-057、A\-066、A\-069、A\-071、A\-075、A\-076、A\-077、A\-079、A\-081、A\-082、A\-085、A\-090、A\-091、A\-092、A\-093、A\-094、A\-095、A\-096、A\-097、A\-100、A\-102、A\-103、A\-104、A\-105、A\-106、A\-108、A\-109、A\-110、A\-111、A\-113、A\-114

### 修复版本字段（9条）

A\-002、A\-004、A\-023、A\-032、A\-040、A\-041、A\-048、A\-054、A\-069

### 复现harness（14条）

A\-002、A\-004、A\-015、A\-023、A\-032、A\-040、A\-041、A\-048、A\-054、A\-066、A\-069、A\-090、A\-103、A\-104

### repair input是否已入包（55条）

A\-005、A\-007、A\-008、A\-010、A\-013、A\-014、A\-015、A\-016、A\-018、A\-019、A\-020、A\-026、A\-027、A\-028、A\-030、A\-033、A\-036、A\-037、A\-038、A\-039、A\-040、A\-041、A\-046、A\-047、A\-049、A\-050、A\-051、A\-052、A\-056、A\-058、A\-059、A\-060、A\-062、A\-064、A\-065、A\-066、A\-067、A\-068、A\-073、A\-074、A\-077、A\-080、A\-083、A\-084、A\-086、A\-095、A\-098、A\-099、A\-101、A\-114、A\-115、A\-116、A\-117、A\-118、A\-120

### unsafe与源位置（6条）

A\-028、A\-037、A\-038、A\-059、A\-064、A\-084

### 修复定位（5条）

A\-033、A\-052、A\-066、A\-118、A\-120

### 原root\_cause\_summary（4条）

A\-035、A\-044、A\-045、A\-100

### advisory与PR线索（3条）

A\-037、A\-045、A\-064

### 新臂逐次rc与诊断（2条）

A\-040、A\-041

### 重复与对照（2条）

A\-069、A\-111

### 无整字段缺失项

编号、case\_id、crate、版本对、缺陷族、快照批次、缺陷摘要、整理根因链、旧臂结果、编译门、人工复核状态均无整字段缺失。环境字段保留原始partial信息；内部工具链或flags未记录处仍在条目中明示，不补默认值。

---

## 快照来源

来源为已校验SHA\-256的父/子候选清单，父清单选出89条A，子append31全为A，合计120；原清单未修改。以下哈希用于定位本篇取材快照，不代表重新运行实验。

- 父清单：candidate\-manifest\-B20261116\-172\.jsonl；126条；SHA\-256：3904f7a9c432a00ca504463e9d51a97bd00596e946a74ffdcbc19c057939b14f

- 子清单：candidate\-manifest\-B20261125\-248\-append31\.jsonl；31条；SHA\-256：473f3278fd746faa51cc9d8e8aeb04e11ad4f50915b923c6744b27e37fb18387

- 入包状态按repair\_input\_included原值：是26、否39、未记录55；不等同于外部repair运行数量。

- 48个snapshot\_batch只表示清单快照归属；不把旧证据复用说成新执行，不把每条A记录视为独立crate。

本篇采用根因主族组织、逐条原始回执对照的整理标准；出处不足的字段保持“未记录”，各条保留技术边界，后续若补充回执可按case\_id定向更新而不改变现有编号对应。

