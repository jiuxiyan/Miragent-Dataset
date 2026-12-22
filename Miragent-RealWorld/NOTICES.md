# Real-world 原始包与上游声明

[数据集说明](README.md) · [逐包来源与 SHA-256](notices.jsonl) · [原始发行包](sources/) · [历史补充记录](https://github.com/jiuxiyan/Miragent-Dataset/blob/58efa1aafea21570a6847677a7b57bb3607e54f1/Miragent-L62/notices.jsonl)

119 题来自 111 份发行包。下表按包名排序，题号链接到相应的可见输入。原包逐字节保留，包含完整的 `Cargo.toml`、源码内声明、第三方说明及随附的许可文件。输入文件经过评测遮蔽，部分注释或测试区域以等长空白替换。查阅权属和原始文本时，请使用对应原包。

- 作者取自发行包的 `package.authors`，表中略去电子邮件地址。作者字段不完整时请一并参阅包内版权声明。此表不另行认定著作权归属。
- 许可列按 `package.license` 原文列出，只有 `license-file` 的包指向原件。最后一列的包内路径均相对该发行包的顶层目录。
- 89 份包自带独立声明文件，其余 22 份标为“无独立文件”。其中 7 份沿用仓库已有的[补充材料](notices/)，包括 3 份包共用的通用 MIT 文本。通用文本与原作者随包提供的文件分开列出。其余 15 份沿用包内元数据和已有声明，部分源码或说明文档也含许可文字。
- [机器清单](notices.jsonl) 记录所涉题号、包摘要、包内文件摘要和补充文本的原始来源。随附材料仅覆盖当前版本涉及的包。

| 发行包 | 题号 | 元数据作者 | 许可声明 | 包内文件及补充材料 |
|---|---|---|---|---|
| [aligned_box-0.3.0](sources/aligned_box-0.3.0.crate) | [A-088](inputs/A-088/) | Michael Lass | `MIT` | `LICENSE` |
| [anyhow-1.0.102](sources/anyhow-1.0.102.crate) | [A-055](inputs/A-055/) | David Tolnay | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [arc-swap-1.0.0](sources/arc-swap-1.0.0.crate) | [A-056](inputs/A-056/) | Michal 'vorner' Vaner | `Apache-2.0/MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [arenavec-0.1.1](sources/arenavec-0.1.1.crate) | [L-040](inputs/L-040/)、[L-041](inputs/L-041/) | Inokentiy Babushkin | `MIT` | `LICENSE` |
| [arr-0.6.0](sources/arr-0.6.0.crate) | [L-023](inputs/L-023/)、[L-024](inputs/L-024/) | Adam Schwab | `MIT` | `LICENSE` |
| [array-init-cursor-0.2.0](sources/array-init-cursor-0.2.0.crate) | [A-089](inputs/A-089/) | 未列出 | `MIT/Apache-2.0` | 无独立文件 |
| [array-queue-0.3.3](sources/array-queue-0.3.3.crate) | [A-001](inputs/A-001/)、[L-030](inputs/L-030/) | Yota Toyama | `MIT` | `LICENSE` |
| [arrow2-0.9.1](sources/arrow2-0.9.1.crate) | [A-090](inputs/A-090/) | Jorge C. Leitao、Apache Arrow | `Apache-2.0` | `LICENSE` |
| [ash-0.33.0+1.2.186](sources/ash-0.33.0+1.2.186.crate) | [A-003](inputs/A-003/) | maik klein | `MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [autorand-0.2.2](sources/autorand-0.2.2.crate) | [L-032](inputs/L-032/) | Mike Lubinets | `MIT` | 无独立文件 · [通用 MIT 文本](notices/MIT.txt) |
| [bitvec-0.17.3](sources/bitvec-0.17.3.crate) | [L-019](inputs/L-019/) | myrrlyn | `MIT` | 无独立文件 · [LICENSE.txt](notices/bitvec-0.17.3/LICENSE.txt) |
| [bra-0.1.0](sources/bra-0.1.0.crate) | [A-005](inputs/A-005/) | Eduardo Pinho | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [bumpalo-3.2.0](sources/bumpalo-3.2.0.crate) | [A-026](inputs/A-026/) | Nick Fitzgerald | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [byte_struct-0.6.0](sources/byte_struct-0.6.0.crate) | [A-091](inputs/A-091/) | Weiyi Wang | `MIT OR Apache-2.0` | 无独立文件 |
| [bytes-1.11.0](sources/bytes-1.11.0.crate) | [A-027](inputs/A-027/) | Carl Lerche、Sean McArthur | `MIT` | `LICENSE` |
| [capnp-0.15.1](sources/capnp-0.15.1.crate) | [L-060](inputs/L-060/) | David Renshaw | `MIT` | `LICENSE` |
| [capnp-0.23.1](sources/capnp-0.23.1.crate) | [A-029](inputs/A-029/) | David Renshaw | `MIT` | `LICENSE` |
| [cdr-0.2.3](sources/cdr-0.2.3.crate) | [A-006](inputs/A-006/) | Katsutoshi Horie | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [circular-buffer-2.0.0](sources/circular-buffer-2.0.0.crate) | [A-092](inputs/A-092/) | Andrea Corbellini | `BSD-3-Clause` | `LICENSE` |
| [claxon-0.3.1](sources/claxon-0.3.1.crate) | [A-007](inputs/A-007/) | Ruud van Asseldonk | `Apache-2.0` | `license` |
| [compact_arena-0.3.2](sources/compact_arena-0.3.2.crate) | [A-008](inputs/A-008/) | Andre Bogus | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [compact_str-0.9.0](sources/compact_str-0.9.0.crate) | [A-009](inputs/A-009/)、[A-114](inputs/A-114/) | Parker Timmerman | `MIT` | `LICENSE` |
| [crossbeam-epoch-0.9.19](sources/crossbeam-epoch-0.9.19.crate) | [A-058](inputs/A-058/) | 未列出 | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [crossbeam-epoch-0.9.4](sources/crossbeam-epoch-0.9.4.crate) | [A-030](inputs/A-030/) | The Crossbeam Project Developers | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [crossbeam-queue-0.2.1](sources/crossbeam-queue-0.2.1.crate) | [A-010](inputs/A-010/) | The Crossbeam Project Developers | `MIT/Apache-2.0 AND BSD-2-Clause` | `LICENSE-APACHE` · `LICENSE-MIT` · `LICENSE-THIRD-PARTY` |
| [crypto2-0.1.2](sources/crypto2-0.1.2.crate) | [L-058](inputs/L-058/) | luozijun | `MIT` | `LICENSE` |
| [cryptoki-0.12.0](sources/cryptoki-0.12.0.crate) | [A-031](inputs/A-031/) | Contributors to the Parsec project | `Apache-2.0` | `LICENSE` |
| [csv-sniffer-0.1.1](sources/csv-sniffer-0.1.1.crate) | [A-011](inputs/A-011/) | Jamie Blondin | `见 LICENSE` | `LICENSE` |
| [dahl-salso-0.6.6](sources/dahl-salso-0.6.6.crate) | [A-032](inputs/A-032/) | David B. Dahl | `MIT OR Apache-2.0` | 无独立文件 |
| [direct_ring_buffer-0.2.1](sources/direct_ring_buffer-0.2.1.crate) | [A-012](inputs/A-012/) | Seiji Ainoguchi | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [dync-0.4.0](sources/dync-0.4.0.crate) | [A-115](inputs/A-115/) | Egor Larionov | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [eyre-0.6.11](sources/eyre-0.6.11.crate) | [A-120](inputs/A-120/) | David Tolnay、Jane Lusby | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [fast-able-1.13.6](sources/fast-able-1.13.6.crate) | [A-033](inputs/A-033/) | 仅列邮箱 | `MIT/Apache-2.0` | `LICENSE` |
| [fast-float2-0.2.1](sources/fast-float2-0.2.1.crate) | [A-034](inputs/A-034/) | Ivan Smirnov、Alex Huszagh | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [flatbuffers-0.8.4](sources/flatbuffers-0.8.4.crate) | [A-013](inputs/A-013/) | Robert Winslow、FlatBuffers Maintainers | `Apache-2.0` | 无独立文件 · 包内声明见 `src/lib.rs` |
| [flumedb-0.1.5](sources/flumedb-0.1.5.crate) | [L-051](inputs/L-051/) | Piet Geursen、sean billig | `AGPL-3.0` | `LICENSE` |
| [fragile-2.0.0](sources/fragile-2.0.0.crate) | [A-077](inputs/A-077/) | Armin Ronacher | `Apache-2.0` | `LICENSE` |
| [futures-util-0.3.30](sources/futures-util-0.3.30.crate) | [A-094](inputs/A-094/) | 未列出 | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [generic-array-0.14.4](sources/generic-array-0.14.4.crate) | [A-014](inputs/A-014/) | Bartłomiej Kamiński、Aaron Trent | `MIT` | `LICENSE` |
| [gfx-auxil-0.7.0](sources/gfx-auxil-0.7.0.crate) | [L-053](inputs/L-053/) | The Gfx-rs Developers | `MIT OR Apache-2.0` | 无独立文件 · [LICENSE-APACHE.txt](notices/gfx-auxil-0.7.0/LICENSE-APACHE.txt) · [LICENSE-MIT.txt](notices/gfx-auxil-0.7.0/LICENSE-MIT.txt) |
| [grid-1.0.0](sources/grid-1.0.0.crate) | [A-035](inputs/A-035/) | Armin Becher | `MIT` | `LICENSE` |
| [hashbrown-0.16.1](sources/hashbrown-0.16.1.crate) | [A-015](inputs/A-015/)、[A-095](inputs/A-095/) | Amanieu d'Antras | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [heapless-0.9.2](sources/heapless-0.9.2.crate) | [A-096](inputs/A-096/) | Jorge Aparicio、Per Lindgren、Emil Fresk | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [http-0.1.19](sources/http-0.1.19.crate) | [A-097](inputs/A-097/) | Alex Crichton、Carl Lerche、Sean McArthur | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [i_tree-0.9.0](sources/i_tree-0.9.0.crate) | [A-036](inputs/A-036/) | Nail Sharipov | `MIT` | `LICENSE` |
| [iced-x86-1.10.3](sources/iced-x86-1.10.3.crate) | [A-037](inputs/A-037/) | 0xd4d | `MIT` | 无独立文件 · 包内声明见 `src/lib.rs` |
| [imageproc-0.26.1](sources/imageproc-0.26.1.crate) | [A-038](inputs/A-038/) | theotherphil | `MIT` | `LICENSE` |
| [imbl-sized-chunks-0.1.3](sources/imbl-sized-chunks-0.1.3.crate) | [A-098](inputs/A-098/) | Bodil Stokke、Joe Neeman | `MPL-2.0+` | `LICENCE.md` |
| [insert_many-0.1.1](sources/insert_many-0.1.1.crate) | [L-042](inputs/L-042/) | Robert Habermeier | `MIT` | `LICENSE` |
| [intaglio-1.8.0](sources/intaglio-1.8.0.crate) | [A-062](inputs/A-062/) | Ryan Lopopolo | `MIT` | `LICENSE` |
| [libflate-0.1.24](sources/libflate-0.1.24.crate) | [L-007](inputs/L-007/) | Takeru Ohta | `MIT` | `LICENSE` |
| [linked-hash-map-0.5.2](sources/linked-hash-map-0.5.2.crate) | [L-014](inputs/L-014/) | Stepan Koltsov、Andrew Paseltiner | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [linked_list_allocator-0.10.1](sources/linked_list_allocator-0.10.1.crate) | [A-116](inputs/A-116/) | Philipp Oppermann | `Apache-2.0/MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [lru-0.18.1](sources/lru-0.18.1.crate) | [A-099](inputs/A-099/) | Jerome Froelich | `MIT` | `LICENSE` |
| [lz4_flex-0.12.0](sources/lz4_flex-0.12.0.crate) | [A-042](inputs/A-042/) | Pascal Seitz、Arthur Silva、ticki | `MIT` | `LICENSE` |
| [lzf-0.3.1](sources/lzf-0.3.1.crate) | [A-016](inputs/A-016/) | Jan-Erik Rediger | `BSD-3-Clause` | `LICENSE` |
| [marc-1.5.0](sources/marc-1.5.0.crate) | [A-017](inputs/A-017/) | AIkorsky | `MIT/Apache-2.0` | 无独立文件 |
| [memoffset-0.4.0](sources/memoffset-0.4.0.crate) | [A-018](inputs/A-018/) | Gilad Naaman | `MIT` | `LICENSE` |
| [ms3d-0.1.2](sources/ms3d-0.1.2.crate) | [A-043](inputs/A-043/) | Andrew Hickman | `MIT` | 无独立文件 |
| [nalgebra-0.25.0](sources/nalgebra-0.25.0.crate) | [L-049](inputs/L-049/) | Sébastien Crozet | `BSD-3-Clause` | `LICENSE` |
| [nano_arena-0.5.1](sources/nano_arena-0.5.1.crate) | [A-064](inputs/A-064/) | Bennett Hardwick | `MIT` | 无独立文件 |
| [nanorand-0.6.0](sources/nanorand-0.6.0.crate) | [A-065](inputs/A-065/) | Lucy | `Zlib` | 无独立文件 |
| [obstack-0.1.3](sources/obstack-0.1.3.crate) | [A-117](inputs/A-117/) | Peter Todd | `MIT OR Apache-2.0` | `LICENSE` |
| [once_cell-1.0.0](sources/once_cell-1.0.0.crate) | [A-100](inputs/A-100/) | Aleksey Kladov | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [ordered-float-1.1.0](sources/ordered-float-1.1.0.crate) | [A-101](inputs/A-101/) | Jonathan Reem、Matt Brubeck | `MIT` | `LICENSE-MIT` |
| [ordnung-0.0.1](sources/ordnung-0.0.1.crate) | [L-026](inputs/L-026/) | Maciej Hirsz | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [ouroboros-0.15.0](sources/ouroboros-0.15.0.crate) | [A-066](inputs/A-066/) | Joshua Maros | `MIT OR Apache-2.0` | 无独立文件 |
| [partial_sort-0.1.2](sources/partial_sort-0.1.2.crate) | [A-044](inputs/A-044/) | sundy-li | `MIT/Apache-2.0` | 无独立文件 |
| [postscript-0.13.2](sources/postscript-0.13.2.crate) | [L-038](inputs/L-038/) | Ivan Ukhov | `Apache-2.0/MIT` | `LICENSE.md` |
| [qwutils-0.3.0](sources/qwutils-0.3.0.crate) | [A-102](inputs/A-102/) | qwertz19281 | `MIT OR Apache-2.0` | 无独立文件 · [通用 MIT 文本](notices/MIT.txt) |
| [rand-0.9.2](sources/rand-0.9.2.crate) | [A-067](inputs/A-067/) | The Rand Project Developers、The Rust Project Developers | `MIT OR Apache-2.0` | `COPYRIGHT` · `LICENSE-APACHE` · `LICENSE-MIT` |
| [rand_core-0.4.0](sources/rand_core-0.4.0.crate) | [A-118](inputs/A-118/) | The Rand Project Developers、The Rust Project Developers | `MIT/Apache-2.0` | `COPYRIGHT` · `LICENSE-APACHE` · `LICENSE-MIT` |
| [rdiff-0.1.2](sources/rdiff-0.1.2.crate) | [L-054](inputs/L-054/) | Daniel Yule | `CC0-1.0` | 无独立文件 · 包内声明见 `README.md` · [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [reorder-1.0.3](sources/reorder-1.0.3.crate) | [A-019](inputs/A-019/) | Ken Reed | `MIT/Apache-2.0` | 无独立文件 |
| [ringbuf-0.5.1](sources/ringbuf-0.5.1.crate) | [A-103](inputs/A-103/) | Alexey Gerasev | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [rkyv-0.8.15](sources/rkyv-0.8.15.crate) | [A-104](inputs/A-104/) | David Koloski | `MIT` | `LICENSE` |
| [rocket_http-0.4.6](sources/rocket_http-0.4.6.crate) | [A-105](inputs/A-105/) | Sergio Benitez | `MIT/Apache-2.0` | 无独立文件 · [LICENSE-APACHE.txt](notices/rocket_http-0.4.6/LICENSE-APACHE.txt) · [LICENSE-MIT.txt](notices/rocket_http-0.4.6/LICENSE-MIT.txt) |
| [rtrb-0.3.4](sources/rtrb-0.3.4.crate) | [A-106](inputs/A-106/) | Stjepan Glavina、Matthias Geier | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [rustdx-0.4.3](sources/rustdx-0.4.3.crate) | [A-045](inputs/A-045/) | zjp | `MIT` | 无独立文件 |
| [safe-transmute-0.10.0](sources/safe-transmute-0.10.0.crate) | [A-021](inputs/A-021/) | nabijaczleweli、Eduardo Pinho | `MIT` | `LICENSE` |
| [salsa-0.28.4](sources/salsa-0.28.4.crate) | [A-069](inputs/A-069/) | Salsa developers | `Apache-2.0 OR MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [scratchpad-1.3.0](sources/scratchpad-1.3.0.crate) | [A-107](inputs/A-107/) | Theodore Cipicchio | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [simd-json-0.1.14](sources/simd-json-0.1.14.crate) | [L-005](inputs/L-005/) | Heinz N. Gies | `Apache-2.0/MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [sized-chunks-0.6.2](sources/sized-chunks-0.6.2.crate) | [A-108](inputs/A-108/)、[L-015](inputs/L-015/)、[L-016](inputs/L-016/) | Bodil Stokke | `MPL-2.0+` | `LICENCE.md` |
| [skiplist-1.1.0](sources/skiplist-1.1.0.crate) | [A-109](inputs/A-109/) | 未列出 | `MIT` | `LICENSE` |
| [slab-0.4.10](sources/slab-0.4.10.crate) | [A-047](inputs/A-047/) | Carl Lerche | `MIT` | `LICENSE` |
| [smallbitvec-2.6.0](sources/smallbitvec-2.6.0.crate) | [A-048](inputs/A-048/) | Matt Brubeck | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [smallbox-0.8.4](sources/smallbox-0.8.4.crate) | [A-071](inputs/A-071/) | andylokandy | `MIT` | `LICENCE` |
| [smallvec-0.6.9](sources/smallvec-0.6.9.crate) | [L-006](inputs/L-006/)、[L-008](inputs/L-008/) | Simon Sapin | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [smallvec-1.6.0](sources/smallvec-1.6.0.crate) | [A-049](inputs/A-049/) | The Servo Project Developers | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [spin-0.5.1](sources/spin-0.5.1.crate) | [A-084](inputs/A-084/) | Mathijs van de Nes、John Ericson | `MIT` | `LICENSE` |
| [stable-vec-0.4.2](sources/stable-vec-0.4.2.crate) | [A-110](inputs/A-110/) | Lukas Kalbertodt | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [stack-0.3.0](sources/stack-0.3.0.crate) | [A-050](inputs/A-050/) | arcnmx | `MIT` | `COPYING` |
| [stack_collections-0.3.2](sources/stack_collections-0.3.2.crate) | [A-111](inputs/A-111/) | Kyle Thapar | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [stackvector-1.0.8](sources/stackvector-1.0.8.crate) | [L-046](inputs/L-046/) | Alex Huszagh | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [stackvector-1.2.0](sources/stackvector-1.2.0.crate) | [A-023](inputs/A-023/) | Alex Huszagh | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [static-alloc-0.2.5](sources/static-alloc-0.2.5.crate) | [A-024](inputs/A-024/) | Andreas Molzer | `MIT OR Apache-2.0 OR Zlib` | 无独立文件 · 包内声明见 `src/lib.rs` |
| [string-interner-0.7.0](sources/string-interner-0.7.0.crate) | [L-012](inputs/L-012/) | Robbepop | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [surrealkv-1.0.0](sources/surrealkv-1.0.0.crate) | [A-051](inputs/A-051/) | 未列出 | `Apache-2.0` | `LICENSE` |
| [tectonic_xdv-0.1.11](sources/tectonic_xdv-0.1.11.crate) | [L-057](inputs/L-057/) | Peter Williams | `MIT` | 无独立文件 · 包内声明见 `src/lib.rs` · [LICENSE.txt](notices/tectonic_xdv-0.1.11/LICENSE.txt) |
| [thin-vec-0.2.15](sources/thin-vec-0.2.15.crate) | [A-112](inputs/A-112/) | Aria Beingessner | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [thread_local-1.1.3](sources/thread_local-1.1.3.crate) | [A-085](inputs/A-085/) | Amanieu d'Antras | `Apache-2.0/MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [through-0.1.0](sources/through-0.1.0.crate) | [L-047](inputs/L-047/) | Phoenix | `MIT` | 无独立文件 · [通用 MIT 文本](notices/MIT.txt) |
| [tokio-1.15.0](sources/tokio-1.15.0.crate) | [A-025](inputs/A-025/) | Tokio Contributors | `MIT` | `LICENSE` |
| [tokio-1.44.1](sources/tokio-1.44.1.crate) | [A-087](inputs/A-087/) | Tokio Contributors | `MIT` | `LICENSE` |
| [transpose-0.2.2](sources/transpose-0.2.2.crate) | [A-052](inputs/A-052/) | Elliott Mahler | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [unicycle-0.10.2](sources/unicycle-0.10.2.crate) | [A-113](inputs/A-113/) | John-John Tedro | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [versionize-0.1.9](sources/versionize-0.1.9.crate) | [L-061](inputs/L-061/) | Amazon Firecracker team | `Apache-2.0` | `LICENSE` |
| [vm-memory-0.12.1](sources/vm-memory-0.12.1.crate) | [L-062](inputs/L-062/) | Liu Jiang | `Apache-2.0 OR BSD-3-Clause` | `LICENSE-APACHE` · `LICENSE-BSD-3-Clause` |
| [xmas-elf-0.9.1](sources/xmas-elf-0.9.1.crate) | [A-053](inputs/A-053/) | Nick Cameron | `Apache-2.0 OR MIT` | `LICENSE.md` |
| [xxhash-rust-0.8.15](sources/xxhash-rust-0.8.15.crate) | [A-054](inputs/A-054/) | Douman | `BSL-1.0` | `LICENSE` |
