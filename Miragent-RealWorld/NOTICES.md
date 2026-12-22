# Real-world packages and upstream notices

[Dataset guide](README.md) · [Package sources and SHA-256](notices.jsonl) · [Original releases](sources/) · [Historical supplements](https://github.com/jiuxiyan/Miragent-Dataset/blob/58efa1aafea21570a6847677a7b57bb3607e54f1/Miragent-L62/notices.jsonl)

The 119 tasks use 111 package releases. The table is sorted by crate name. Each task ID links to the corresponding model input. For original notices, use the byte-preserved package, including its full `Cargo.toml`, source declarations, third-party notices and license files. Model inputs contain masked comments and tests and may include localized text.

- The author column reproduces `package.authors` without email addresses. If this field is incomplete, consult the copyright notices in the package. This inventory makes no separate determination of ownership.
- The license column gives `package.license` as recorded, or points to the file when only `license-file` is present. Paths within a package are relative to its top-level directory.
- 89 releases include standalone notice files. The remaining 22 are marked “No standalone file.” Seven of those use existing [supplementary material](notices/), including three that share a generic MIT text. Generic texts are listed separately from upstream files. For the remaining 15, consult the package metadata and existing declarations. Some source files and documentation also include license text.
- The [machine-readable inventory](notices.jsonl) gives task IDs, archive and file digests, and the original sources of supplementary texts. The inventory covers only packages used by this release.

| Release | Tasks | Authors in package metadata | Declared license | Package files and supplements |
|---|---|---|---|---|
| [aligned_box-0.3.0](sources/aligned_box-0.3.0.crate) | [R-060](inputs/R-060/) | Michael Lass | `MIT` | `LICENSE` |
| [anyhow-1.0.102](sources/anyhow-1.0.102.crate) | [R-046](inputs/R-046/) | David Tolnay | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [arc-swap-1.0.0](sources/arc-swap-1.0.0.crate) | [R-047](inputs/R-047/) | Michal 'vorner' Vaner | `Apache-2.0/MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [arenavec-0.1.1](sources/arenavec-0.1.1.crate) | [R-106](inputs/R-106/), [R-107](inputs/R-107/) | Inokentiy Babushkin | `MIT` | `LICENSE` |
| [arr-0.6.0](sources/arr-0.6.0.crate) | [R-100](inputs/R-100/), [R-101](inputs/R-101/) | Adam Schwab | `MIT` | `LICENSE` |
| [array-init-cursor-0.2.0](sources/array-init-cursor-0.2.0.crate) | [R-061](inputs/R-061/) | Not listed | `MIT/Apache-2.0` | No standalone file |
| [array-queue-0.3.3](sources/array-queue-0.3.3.crate) | [R-001](inputs/R-001/), [R-103](inputs/R-103/) | Yota Toyama | `MIT` | `LICENSE` |
| [arrow2-0.9.1](sources/arrow2-0.9.1.crate) | [R-062](inputs/R-062/) | Jorge C. Leitao, Apache Arrow | `Apache-2.0` | `LICENSE` |
| [ash-0.33.0+1.2.186](sources/ash-0.33.0+1.2.186.crate) | [R-002](inputs/R-002/) | maik klein | `MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [autorand-0.2.2](sources/autorand-0.2.2.crate) | [R-104](inputs/R-104/) | Mike Lubinets | `MIT` | No standalone file · [Generic MIT text](notices/MIT.txt) |
| [bitvec-0.17.3](sources/bitvec-0.17.3.crate) | [R-099](inputs/R-099/) | myrrlyn | `MIT` | No standalone file · [LICENSE.txt](notices/bitvec-0.17.3/LICENSE.txt) |
| [bra-0.1.0](sources/bra-0.1.0.crate) | [R-003](inputs/R-003/) | Eduardo Pinho | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [bumpalo-3.2.0](sources/bumpalo-3.2.0.crate) | [R-022](inputs/R-022/) | Nick Fitzgerald | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [byte_struct-0.6.0](sources/byte_struct-0.6.0.crate) | [R-063](inputs/R-063/) | Weiyi Wang | `MIT OR Apache-2.0` | No standalone file |
| [bytes-1.11.0](sources/bytes-1.11.0.crate) | [R-023](inputs/R-023/) | Carl Lerche, Sean McArthur | `MIT` | `LICENSE` |
| [capnp-0.15.1](sources/capnp-0.15.1.crate) | [R-117](inputs/R-117/) | David Renshaw | `MIT` | `LICENSE` |
| [capnp-0.23.1](sources/capnp-0.23.1.crate) | [R-024](inputs/R-024/) | David Renshaw | `MIT` | `LICENSE` |
| [cdr-0.2.3](sources/cdr-0.2.3.crate) | [R-004](inputs/R-004/) | Katsutoshi Horie | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [circular-buffer-2.0.0](sources/circular-buffer-2.0.0.crate) | [R-064](inputs/R-064/) | Andrea Corbellini | `BSD-3-Clause` | `LICENSE` |
| [claxon-0.3.1](sources/claxon-0.3.1.crate) | [R-005](inputs/R-005/) | Ruud van Asseldonk | `Apache-2.0` | `license` |
| [compact_arena-0.3.2](sources/compact_arena-0.3.2.crate) | [R-006](inputs/R-006/) | Andre Bogus | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [compact_str-0.9.0](sources/compact_str-0.9.0.crate) | [R-007](inputs/R-007/), [R-085](inputs/R-085/) | Parker Timmerman | `MIT` | `LICENSE` |
| [crossbeam-epoch-0.9.19](sources/crossbeam-epoch-0.9.19.crate) | [R-048](inputs/R-048/) | Not listed | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [crossbeam-epoch-0.9.4](sources/crossbeam-epoch-0.9.4.crate) | [R-025](inputs/R-025/) | The Crossbeam Project Developers | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [crossbeam-queue-0.2.1](sources/crossbeam-queue-0.2.1.crate) | [R-008](inputs/R-008/) | The Crossbeam Project Developers | `MIT/Apache-2.0 AND BSD-2-Clause` | `LICENSE-APACHE` · `LICENSE-MIT` · `LICENSE-THIRD-PARTY` |
| [crypto2-0.1.2](sources/crypto2-0.1.2.crate) | [R-116](inputs/R-116/) | luozijun | `MIT` | `LICENSE` |
| [cryptoki-0.12.0](sources/cryptoki-0.12.0.crate) | [R-026](inputs/R-026/) | Contributors to the Parsec project | `Apache-2.0` | `LICENSE` |
| [csv-sniffer-0.1.1](sources/csv-sniffer-0.1.1.crate) | [R-009](inputs/R-009/) | Jamie Blondin | `See LICENSE` | `LICENSE` |
| [dahl-salso-0.6.6](sources/dahl-salso-0.6.6.crate) | [R-027](inputs/R-027/) | David B. Dahl | `MIT OR Apache-2.0` | No standalone file |
| [direct_ring_buffer-0.2.1](sources/direct_ring_buffer-0.2.1.crate) | [R-010](inputs/R-010/) | Seiji Ainoguchi | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [dync-0.4.0](sources/dync-0.4.0.crate) | [R-086](inputs/R-086/) | Egor Larionov | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [eyre-0.6.11](sources/eyre-0.6.11.crate) | [R-090](inputs/R-090/) | David Tolnay, Jane Lusby | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [fast-able-1.13.6](sources/fast-able-1.13.6.crate) | [R-028](inputs/R-028/) | Email only | `MIT/Apache-2.0` | `LICENSE` |
| [fast-float2-0.2.1](sources/fast-float2-0.2.1.crate) | [R-029](inputs/R-029/) | Ivan Smirnov, Alex Huszagh | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [flatbuffers-0.8.4](sources/flatbuffers-0.8.4.crate) | [R-011](inputs/R-011/) | Robert Winslow, FlatBuffers Maintainers | `Apache-2.0` | No standalone file · Package notice in `src/lib.rs` |
| [flumedb-0.1.5](sources/flumedb-0.1.5.crate) | [R-112](inputs/R-112/) | Piet Geursen, sean billig | `AGPL-3.0` | `LICENSE` |
| [fragile-2.0.0](sources/fragile-2.0.0.crate) | [R-056](inputs/R-056/) | Armin Ronacher | `Apache-2.0` | `LICENSE` |
| [futures-util-0.3.30](sources/futures-util-0.3.30.crate) | [R-065](inputs/R-065/) | Not listed | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [generic-array-0.14.4](sources/generic-array-0.14.4.crate) | [R-012](inputs/R-012/) | Bartłomiej Kamiński, Aaron Trent | `MIT` | `LICENSE` |
| [gfx-auxil-0.7.0](sources/gfx-auxil-0.7.0.crate) | [R-113](inputs/R-113/) | The Gfx-rs Developers | `MIT OR Apache-2.0` | No standalone file · [LICENSE-APACHE.txt](notices/gfx-auxil-0.7.0/LICENSE-APACHE.txt) · [LICENSE-MIT.txt](notices/gfx-auxil-0.7.0/LICENSE-MIT.txt) |
| [grid-1.0.0](sources/grid-1.0.0.crate) | [R-030](inputs/R-030/) | Armin Becher | `MIT` | `LICENSE` |
| [hashbrown-0.16.1](sources/hashbrown-0.16.1.crate) | [R-013](inputs/R-013/), [R-066](inputs/R-066/) | Amanieu d'Antras | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [heapless-0.9.2](sources/heapless-0.9.2.crate) | [R-067](inputs/R-067/) | Jorge Aparicio, Per Lindgren, Emil Fresk | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [http-0.1.19](sources/http-0.1.19.crate) | [R-068](inputs/R-068/) | Alex Crichton, Carl Lerche, Sean McArthur | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [i_tree-0.9.0](sources/i_tree-0.9.0.crate) | [R-031](inputs/R-031/) | Nail Sharipov | `MIT` | `LICENSE` |
| [iced-x86-1.10.3](sources/iced-x86-1.10.3.crate) | [R-032](inputs/R-032/) | 0xd4d | `MIT` | No standalone file · Package notice in `src/lib.rs` |
| [imageproc-0.26.1](sources/imageproc-0.26.1.crate) | [R-033](inputs/R-033/) | theotherphil | `MIT` | `LICENSE` |
| [imbl-sized-chunks-0.1.3](sources/imbl-sized-chunks-0.1.3.crate) | [R-069](inputs/R-069/) | Bodil Stokke, Joe Neeman | `MPL-2.0+` | `LICENCE.md` |
| [insert_many-0.1.1](sources/insert_many-0.1.1.crate) | [R-108](inputs/R-108/) | Robert Habermeier | `MIT` | `LICENSE` |
| [intaglio-1.8.0](sources/intaglio-1.8.0.crate) | [R-049](inputs/R-049/) | Ryan Lopopolo | `MIT` | `LICENSE` |
| [libflate-0.1.24](sources/libflate-0.1.24.crate) | [R-093](inputs/R-093/) | Takeru Ohta | `MIT` | `LICENSE` |
| [linked-hash-map-0.5.2](sources/linked-hash-map-0.5.2.crate) | [R-096](inputs/R-096/) | Stepan Koltsov, Andrew Paseltiner | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [linked_list_allocator-0.10.1](sources/linked_list_allocator-0.10.1.crate) | [R-087](inputs/R-087/) | Philipp Oppermann | `Apache-2.0/MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [lru-0.18.1](sources/lru-0.18.1.crate) | [R-070](inputs/R-070/) | Jerome Froelich | `MIT` | `LICENSE` |
| [lz4_flex-0.12.0](sources/lz4_flex-0.12.0.crate) | [R-034](inputs/R-034/) | Pascal Seitz, Arthur Silva, ticki | `MIT` | `LICENSE` |
| [lzf-0.3.1](sources/lzf-0.3.1.crate) | [R-014](inputs/R-014/) | Jan-Erik Rediger | `BSD-3-Clause` | `LICENSE` |
| [marc-1.5.0](sources/marc-1.5.0.crate) | [R-015](inputs/R-015/) | AIkorsky | `MIT/Apache-2.0` | No standalone file |
| [memoffset-0.4.0](sources/memoffset-0.4.0.crate) | [R-016](inputs/R-016/) | Gilad Naaman | `MIT` | `LICENSE` |
| [ms3d-0.1.2](sources/ms3d-0.1.2.crate) | [R-035](inputs/R-035/) | Andrew Hickman | `MIT` | No standalone file |
| [nalgebra-0.25.0](sources/nalgebra-0.25.0.crate) | [R-111](inputs/R-111/) | Sébastien Crozet | `BSD-3-Clause` | `LICENSE` |
| [nano_arena-0.5.1](sources/nano_arena-0.5.1.crate) | [R-050](inputs/R-050/) | Bennett Hardwick | `MIT` | No standalone file |
| [nanorand-0.6.0](sources/nanorand-0.6.0.crate) | [R-051](inputs/R-051/) | Lucy | `Zlib` | No standalone file |
| [obstack-0.1.3](sources/obstack-0.1.3.crate) | [R-088](inputs/R-088/) | Peter Todd | `MIT OR Apache-2.0` | `LICENSE` |
| [once_cell-1.0.0](sources/once_cell-1.0.0.crate) | [R-071](inputs/R-071/) | Aleksey Kladov | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [ordered-float-1.1.0](sources/ordered-float-1.1.0.crate) | [R-072](inputs/R-072/) | Jonathan Reem, Matt Brubeck | `MIT` | `LICENSE-MIT` |
| [ordnung-0.0.1](sources/ordnung-0.0.1.crate) | [R-102](inputs/R-102/) | Maciej Hirsz | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [ouroboros-0.15.0](sources/ouroboros-0.15.0.crate) | [R-052](inputs/R-052/) | Joshua Maros | `MIT OR Apache-2.0` | No standalone file |
| [partial_sort-0.1.2](sources/partial_sort-0.1.2.crate) | [R-036](inputs/R-036/) | sundy-li | `MIT/Apache-2.0` | No standalone file |
| [postscript-0.13.2](sources/postscript-0.13.2.crate) | [R-105](inputs/R-105/) | Ivan Ukhov | `Apache-2.0/MIT` | `LICENSE.md` |
| [qwutils-0.3.0](sources/qwutils-0.3.0.crate) | [R-073](inputs/R-073/) | qwertz19281 | `MIT OR Apache-2.0` | No standalone file · [Generic MIT text](notices/MIT.txt) |
| [rand-0.9.2](sources/rand-0.9.2.crate) | [R-053](inputs/R-053/) | The Rand Project Developers, The Rust Project Developers | `MIT OR Apache-2.0` | `COPYRIGHT` · `LICENSE-APACHE` · `LICENSE-MIT` |
| [rand_core-0.4.0](sources/rand_core-0.4.0.crate) | [R-089](inputs/R-089/) | The Rand Project Developers, The Rust Project Developers | `MIT/Apache-2.0` | `COPYRIGHT` · `LICENSE-APACHE` · `LICENSE-MIT` |
| [rdiff-0.1.2](sources/rdiff-0.1.2.crate) | [R-114](inputs/R-114/) | Daniel Yule | `CC0-1.0` | No standalone file · Package notice in `README.md` · [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [reorder-1.0.3](sources/reorder-1.0.3.crate) | [R-017](inputs/R-017/) | Ken Reed | `MIT/Apache-2.0` | No standalone file |
| [ringbuf-0.5.1](sources/ringbuf-0.5.1.crate) | [R-074](inputs/R-074/) | Alexey Gerasev | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [rkyv-0.8.15](sources/rkyv-0.8.15.crate) | [R-075](inputs/R-075/) | David Koloski | `MIT` | `LICENSE` |
| [rocket_http-0.4.6](sources/rocket_http-0.4.6.crate) | [R-076](inputs/R-076/) | Sergio Benitez | `MIT/Apache-2.0` | No standalone file · [LICENSE-APACHE.txt](notices/rocket_http-0.4.6/LICENSE-APACHE.txt) · [LICENSE-MIT.txt](notices/rocket_http-0.4.6/LICENSE-MIT.txt) |
| [rtrb-0.3.4](sources/rtrb-0.3.4.crate) | [R-077](inputs/R-077/) | Stjepan Glavina, Matthias Geier | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [rustdx-0.4.3](sources/rustdx-0.4.3.crate) | [R-037](inputs/R-037/) | zjp | `MIT` | No standalone file |
| [safe-transmute-0.10.0](sources/safe-transmute-0.10.0.crate) | [R-018](inputs/R-018/) | nabijaczleweli, Eduardo Pinho | `MIT` | `LICENSE` |
| [salsa-0.28.4](sources/salsa-0.28.4.crate) | [R-054](inputs/R-054/) | Salsa developers | `Apache-2.0 OR MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [scratchpad-1.3.0](sources/scratchpad-1.3.0.crate) | [R-078](inputs/R-078/) | Theodore Cipicchio | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [simd-json-0.1.14](sources/simd-json-0.1.14.crate) | [R-091](inputs/R-091/) | Heinz N. Gies | `Apache-2.0/MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [sized-chunks-0.6.2](sources/sized-chunks-0.6.2.crate) | [R-079](inputs/R-079/), [R-097](inputs/R-097/), [R-098](inputs/R-098/) | Bodil Stokke | `MPL-2.0+` | `LICENCE.md` |
| [skiplist-1.1.0](sources/skiplist-1.1.0.crate) | [R-080](inputs/R-080/) | Not listed | `MIT` | `LICENSE` |
| [slab-0.4.10](sources/slab-0.4.10.crate) | [R-038](inputs/R-038/) | Carl Lerche | `MIT` | `LICENSE` |
| [smallbitvec-2.6.0](sources/smallbitvec-2.6.0.crate) | [R-039](inputs/R-039/) | Matt Brubeck | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [smallbox-0.8.4](sources/smallbox-0.8.4.crate) | [R-055](inputs/R-055/) | andylokandy | `MIT` | `LICENCE` |
| [smallvec-0.6.9](sources/smallvec-0.6.9.crate) | [R-092](inputs/R-092/), [R-094](inputs/R-094/) | Simon Sapin | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [smallvec-1.6.0](sources/smallvec-1.6.0.crate) | [R-040](inputs/R-040/) | The Servo Project Developers | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [spin-0.5.1](sources/spin-0.5.1.crate) | [R-057](inputs/R-057/) | Mathijs van de Nes, John Ericson | `MIT` | `LICENSE` |
| [stable-vec-0.4.2](sources/stable-vec-0.4.2.crate) | [R-081](inputs/R-081/) | Lukas Kalbertodt | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [stack-0.3.0](sources/stack-0.3.0.crate) | [R-041](inputs/R-041/) | arcnmx | `MIT` | `COPYING` |
| [stack_collections-0.3.2](sources/stack_collections-0.3.2.crate) | [R-082](inputs/R-082/) | Kyle Thapar | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [stackvector-1.0.8](sources/stackvector-1.0.8.crate) | [R-109](inputs/R-109/) | Alex Huszagh | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [stackvector-1.2.0](sources/stackvector-1.2.0.crate) | [R-019](inputs/R-019/) | Alex Huszagh | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [static-alloc-0.2.5](sources/static-alloc-0.2.5.crate) | [R-020](inputs/R-020/) | Andreas Molzer | `MIT OR Apache-2.0 OR Zlib` | No standalone file · Package notice in `src/lib.rs` |
| [string-interner-0.7.0](sources/string-interner-0.7.0.crate) | [R-095](inputs/R-095/) | Robbepop | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [surrealkv-1.0.0](sources/surrealkv-1.0.0.crate) | [R-042](inputs/R-042/) | Not listed | `Apache-2.0` | `LICENSE` |
| [tectonic_xdv-0.1.11](sources/tectonic_xdv-0.1.11.crate) | [R-115](inputs/R-115/) | Peter Williams | `MIT` | No standalone file · Package notice in `src/lib.rs` · [LICENSE.txt](notices/tectonic_xdv-0.1.11/LICENSE.txt) |
| [thin-vec-0.2.15](sources/thin-vec-0.2.15.crate) | [R-083](inputs/R-083/) | Aria Beingessner | `MIT/Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [thread_local-1.1.3](sources/thread_local-1.1.3.crate) | [R-058](inputs/R-058/) | Amanieu d'Antras | `Apache-2.0/MIT` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [through-0.1.0](sources/through-0.1.0.crate) | [R-110](inputs/R-110/) | Phoenix | `MIT` | No standalone file · [Generic MIT text](notices/MIT.txt) |
| [tokio-1.15.0](sources/tokio-1.15.0.crate) | [R-021](inputs/R-021/) | Tokio Contributors | `MIT` | `LICENSE` |
| [tokio-1.44.1](sources/tokio-1.44.1.crate) | [R-059](inputs/R-059/) | Tokio Contributors | `MIT` | `LICENSE` |
| [transpose-0.2.2](sources/transpose-0.2.2.crate) | [R-043](inputs/R-043/) | Elliott Mahler | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [unicycle-0.10.2](sources/unicycle-0.10.2.crate) | [R-084](inputs/R-084/) | John-John Tedro | `MIT OR Apache-2.0` | `LICENSE-APACHE` · `LICENSE-MIT` |
| [versionize-0.1.9](sources/versionize-0.1.9.crate) | [R-118](inputs/R-118/) | Amazon Firecracker team | `Apache-2.0` | `LICENSE` |
| [vm-memory-0.12.1](sources/vm-memory-0.12.1.crate) | [R-119](inputs/R-119/) | Liu Jiang | `Apache-2.0 OR BSD-3-Clause` | `LICENSE-APACHE` · `LICENSE-BSD-3-Clause` |
| [xmas-elf-0.9.1](sources/xmas-elf-0.9.1.crate) | [R-044](inputs/R-044/) | Nick Cameron | `Apache-2.0 OR MIT` | `LICENSE.md` |
| [xxhash-rust-0.8.15](sources/xxhash-rust-0.8.15.crate) | [R-045](inputs/R-045/) | Douman | `BSL-1.0` | `LICENSE` |
