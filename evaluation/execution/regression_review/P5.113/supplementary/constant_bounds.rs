//! Supplementary normal-function check for the constant reader.
//!
//! Maintainer input, not an original test: legal constants must keep reading as
//! before, and malformed constants must fail with an error instead of reading out
//! of bounds, including on field reads made after `get()` has returned.
#![forbid(unsafe_code)]

use capnp::constant;
use capnp::introspect::{Introspect, RawBrandedStructSchema, RawEnumSchema, RawStructSchema, TypeVariant};
use capnp::schema_capnp::{node, ElementSize};
use capnp::{data, message, primitive_list, struct_list, text, word, Word};
use core::marker::PhantomData;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::{Arc, Barrier, OnceLock};

static POOL: OnceLock<Vec<OnceLock<Vec<Word>>>> = OnceLock::new();

/// Stores crafted words so that they can be borrowed for `'static`, without leaking.
fn pinned(n: usize, words: Vec<Word>) -> &'static [Word] {
    let pool = POOL.get_or_init(|| (0..512).map(|_| OnceLock::new()).collect());
    assert!(pool[n].set(words).is_ok(), "cell {n} reused");
    pool[n].get().unwrap()
}

fn word_from(b: [u8; 8]) -> Word {
    word(b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7])
}

fn bytes_to_words(bytes: &[u8]) -> Vec<Word> {
    assert_eq!(bytes.len() % 8, 0);
    bytes.chunks(8).map(|c| word_from(c.try_into().unwrap())).collect()
}

fn words_of(m: &message::Builder<message::HeapAllocator>) -> Vec<Word> {
    let segments: &[&[u8]] = &m.get_segments_for_output();
    assert_eq!(segments.len(), 1, "test messages are single-segment");
    bytes_to_words(segments[0])
}

fn text_constant(value: &str) -> Vec<Word> {
    let mut m = message::Builder::new_default();
    m.set_root::<text::Owned>(value).unwrap();
    words_of(&m)
}

fn data_constant(value: &[u8]) -> Vec<Word> {
    let mut m = message::Builder::new_default();
    m.set_root::<data::Owned>(value).unwrap();
    words_of(&m)
}

fn u32_constant(values: &[u32]) -> Vec<Word> {
    let mut m = message::Builder::new_default();
    let mut list = m.initn_root::<primitive_list::Builder<u32>>(values.len() as u32);
    for (i, v) in values.iter().enumerate() {
        list.set(i as u32, *v);
    }
    words_of(&m)
}

/// A root `Node` with the given display name; `nested` adds two nested nodes and two parameters.
fn node_constant(display_name: Option<&str>, second_name: Option<&str>, nested: bool) -> Vec<Word> {
    let mut m = message::Builder::new_default();
    {
        let mut b = m.init_root::<node::Builder>();
        b.set_id(0x0123_4567_89ab_cdef);
        if let Some(name) = display_name {
            b.set_display_name(name);
        }
        if nested {
            let mut children = b.reborrow().init_nested_nodes(2);
            children.reborrow().get(0).set_id(7);
            children.reborrow().get(0).set_name("first");
            children.reborrow().get(1).set_id(8);
            if let Some(name) = second_name {
                children.reborrow().get(1).set_name(name);
            }
            let mut params = b.reborrow().init_parameters(2);
            params.reborrow().get(0).set_name("alpha");
            params.reborrow().get(1).set_name("beta");
        }
    }
    words_of(&m)
}

/// A root list of two nested nodes.
fn pair_constant() -> Vec<Word> {
    let mut m = message::Builder::new_default();
    {
        let mut list = m.initn_root::<struct_list::Builder<node::nested_node::Owned>>(2);
        list.reborrow().get(0).set_id(1);
        list.reborrow().get(0).set_name("one");
        list.reborrow().get(1).set_id(2);
        list.reborrow().get(1).set_name("two");
    }
    words_of(&m)
}

fn cell(n: usize) -> &'static [Word] {
    POOL.get().unwrap()[n].get().unwrap()
}

fn reader<T: capnp::traits::Owned>(words: &'static [Word]) -> constant::Reader<T> {
    constant::Reader {
        phantom: PhantomData,
        words,
    }
}

fn word_at(words: &[Word], i: usize) -> [u8; 8] {
    Word::words_to_bytes(&words[i..i + 1]).try_into().unwrap()
}

fn set_word(words: &mut [Word], i: usize, b: [u8; 8]) {
    words[i] = word_from(b);
}

/// One wire word from its little-endian halves.
fn make(lo: u32, hi: u32) -> [u8; 8] {
    let mut b = [0u8; 8];
    b[..4].copy_from_slice(&lo.to_le_bytes());
    b[4..].copy_from_slice(&hi.to_le_bytes());
    b
}

fn lo(b: [u8; 8]) -> u32 {
    u32::from_le_bytes(b[..4].try_into().unwrap())
}

fn hi(b: [u8; 8]) -> u32 {
    u32::from_le_bytes(b[4..].try_into().unwrap())
}

fn first_diff(a: &[Word], b: &[Word]) -> usize {
    let (a, b) = (Word::words_to_bytes(a), Word::words_to_bytes(b));
    (0..a.len().min(b.len())).find(|&i| a[i] != b[i]).unwrap_or(a.len().min(b.len())) / 8
}

/// Index of the word where the given text starts.
fn text_at(words: &[Word], value: &str) -> usize {
    let bytes = Word::words_to_bytes(words);
    let mut needle = value.as_bytes().to_vec();
    needle.push(0);
    bytes
        .chunks(8)
        .position(|c| c.len() >= needle.len() && c[..needle.len()] == needle[..])
        .expect("text present")
}

/// A far pointer to `pos` in `segment`; `double` marks a two-word landing pad.
fn far(pos: u32, double: bool, segment: u32) -> [u8; 8] {
    make((pos << 3) | (u32::from(double) << 2) | 2, segment)
}

/// A near pointer of kind List with signed word `offset`, keeping the list header.
fn near(offset: i32, header: u32) -> [u8; 8] {
    make(((offset << 2) as u32) | 1, header)
}

trait Named {
    fn name(&self) -> capnp::Result<text::Reader<'_>>;
}

impl Named for node::Reader<'_> {
    fn name(&self) -> capnp::Result<text::Reader<'_>> {
        self.get_display_name()
    }
}

impl Named for node::nested_node::Reader<'_> {
    fn name(&self) -> capnp::Result<text::Reader<'_>> {
        self.get_name()
    }
}

fn named(r: impl Named, want: &str) -> bool {
    r.name().map(|v| v == want).unwrap_or(false)
}

fn txt(r: text::Reader<'_>) -> String {
    r.to_str().map(|s| s.to_string()).unwrap_or_default()
}

fn kind(e: capnp::Error) -> String {
    format!("{:?}", e.kind)
}

fn run() -> String {
    let mut out = String::new();
    macro_rules! ok {
        ($name:literal, $good:expr) => { ok!($name, $good, "") };
        ($name:literal, $good:expr, $detail:expr) => {
            out.push_str(&format!("{} {}{}\n", if $good { "ok" } else { "FAIL" }, $name, $detail))
        };
    }
    macro_rules! fails {
        ($name:literal, $result:expr) => {{
            match $result {
                Ok(_) => ok!($name, false, " returned Ok"),
                Err(e) => ok!($name, true, &format!(" {}", kind(e))),
            }
        }};
    }

    // Legal constants keep their behavior.
    let t = reader::<text::Owned>(pinned(0, text_constant("hello, constant"))).get().unwrap();
    ok!("L1 text", t == "hello, constant", "");
    let d = reader::<data::Owned>(pinned(1, data_constant(&[1, 2, 3, 4, 5]))).get().unwrap();
    ok!("L2 data", d == &[1, 2, 3, 4, 5][..], "");
    let l = reader::<primitive_list::Owned<u32>>(pinned(2, u32_constant(&[3, 1, 4, 1, 5, 9, 2, 6]))).get().unwrap();
    let got: Vec<u32> = l.iter().map(|v| v).collect();
    ok!("L3 list", got == vec![3, 1, 4, 1, 5, 9, 2, 6], &format!(" {got:?}"));

    let full = node_constant(Some("capnp:test"), Some("second"), true);
    let smaller = node_constant(Some("capnp:test"), None, true);
    let n = reader::<node::Owned>(pinned(3, full.clone())).get().unwrap();
    let mut detail = String::new();
    let good = n.get_id() == 0x0123_4567_89ab_cdef
        && named(n, "capnp:test")
        && n.get_nested_nodes().map(|kids| {
            kids.len() == 2
                && kids.get(0).get_id() == 7
                && named(kids.get(0), "first")
                && kids.get(1).get_id() == 8
                && named(kids.get(1), "second")
        }).unwrap_or(false)
        && n.get_parameters().map(|ps| {
            ps.len() == 2
                && ps.get(0).get_name().map(|v| v == "alpha").unwrap_or(false)
                && ps.get(1).get_name().map(|v| v == "beta").unwrap_or(false)
        }).unwrap_or(false)
        && n.total_size().map(|s| {
            detail = format!(" words={}", s.word_count);
            true
        }).unwrap_or(false);
    ok!("L4 struct", good, &detail);
    // Two constants of the same type get separate arenas.
    let short = reader::<node::Owned>(pinned(4, smaller)).get().unwrap();
    let good = short.get_nested_nodes().map(|kids| named(kids.get(1), "") && named(kids.get(0), "first")).unwrap_or(false)
        && n.get_nested_nodes().map(|kids| named(kids.get(1), "second")).unwrap_or(false);
    ok!("L5 siblings", good, "");

    // Same-segment far pointers are legal inside a single segment.
    let simple = node_constant(Some("abc"), None, false);
    let p = first_diff(&simple, &node_constant(None, None, false));
    let c = text_at(&simple, "abc");
    let orig = word_at(&simple, p);
    assert_eq!((lo(orig) & 3, hi(orig)), (1, (4 << 3) | 2), "display name pointer located");
    let len = simple.len() as i32;
    let mut v = simple.clone();
    let pad_pos = v.len();
    set_word(&mut v, p, far(pad_pos as u32, false, 0));
    v.push(word_from(near(c as i32 - pad_pos as i32 - 1, hi(orig))));
    let r = reader::<node::Owned>(pinned(5, v)).get().unwrap();
    ok!("L6 far", named(r, "abc"), "");
    let mut v = simple.clone();
    let pad_pos = v.len();
    set_word(&mut v, p, far(pad_pos as u32, true, 0));
    v.push(word_from(far(c as u32, false, 0)));
    v.push(word_from(orig));
    let r = reader::<node::Owned>(pinned(6, v)).get().unwrap();
    ok!("L7 double-far", named(r, "abc"), "");

    // Schema introspection reaches its encoded nodes through the same reader.
    let mut detail = String::new();
    let good = match <node::Owned as Introspect>::introspect().which() {
        TypeVariant::Struct(raw) => {
            let s = capnp::schema::StructSchema::new(raw);
            s.get_fields().map(|fields| {
                detail = format!(" node={} fields={}", txt(s.get_proto().get_display_name().unwrap()), fields.len());
                fields.iter().all(|f| !f.get_proto().get_name().map(|v| v.is_empty()).unwrap_or(true))
            }).unwrap_or(false)
        }
        _ => false,
    };
    ok!("L8 struct schema", good, &detail);
    let mut detail = String::new();
    let good = match <ElementSize as Introspect>::introspect().which() {
        TypeVariant::Enum(raw) => {
            let s = capnp::schema::EnumSchema::new(raw);
            s.get_enumerants().map(|es| {
                detail = format!(" node={} enumerants={}", txt(s.get_proto().get_display_name().unwrap()), es.len());
                es.iter().all(|e| !e.get_proto().get_name().map(|v| v.is_empty()).unwrap_or(true))
            }).unwrap_or(false)
        }
        _ => false,
    };
    ok!("L9 enum schema", good, &detail);

    // First registration from several threads at once, plus shared reads.
    let fresh: Vec<&'static [Word]> = (10..18).map(|k| pinned(k, text_constant(&format!("thread-{k}")))).collect();
    let shared = reader::<text::Owned>(pinned(18, text_constant("shared")));
    let barrier = Arc::new(Barrier::new(8));
    let mut handles = Vec::new();
    for k in 10..18u32 {
        let (w, barrier) = (fresh[(k - 10) as usize], barrier.clone());
        handles.push(std::thread::spawn(move || {
            barrier.wait();
            let own = reader::<text::Owned>(w).get().unwrap();
            let other = shared.get().unwrap();
            format!("{}|{}|{k}", txt(own), txt(other))
        }));
    }
    let mut seen: Vec<String> = handles.into_iter().map(|h| h.join().unwrap()).collect();
    seen.sort();
    let good = seen == (10..18u32).map(|k| format!("thread-{k}|shared|{k}")).collect::<Vec<_>>();
    ok!("L10 threads", good, "");
    let mut good = true;
    for k in 0..100u32 {
        let w = pinned(100 + k as usize, text_constant(&format!("many-{k}")));
        good &= txt(reader::<text::Owned>(w).get().unwrap()) == format!("many-{k}");
    }
    ok!("L11 many distinct", good, "");

    // Malformed constants fail with errors instead of reading out of bounds.
    let beyond = len + 100;
    let mut v = simple.clone();
    set_word(&mut v, p, near(beyond, hi(orig)));
    fails!("M1 text pointer beyond words", reader::<node::Owned>(pinned(200, v)).get().unwrap().get_display_name());
    let mut v = simple.clone();
    set_word(&mut v, p, near(-beyond, hi(orig)));
    fails!("M2 text pointer before words", reader::<node::Owned>(pinned(201, v)).get().unwrap().get_display_name());
    let mut v = simple.clone();
    set_word(&mut v, p, make(lo(orig), (1 << 28 << 3) | 2));
    fails!("M3 text length overrun", reader::<node::Owned>(pinned(202, v)).get().unwrap().get_display_name());
    let mut v = simple.clone();
    let at = text_at(&v, "abc");
    let mut b = word_at(&v, at);
    b[3] = b'x';
    set_word(&mut v, at, b);
    fails!("M4 text not NUL-terminated", reader::<node::Owned>(pinned(203, v)).get().unwrap().get_display_name());
    let mut v = simple.clone();
    set_word(&mut v, p, far(0, false, u32::MAX));
    fails!("M5 far pointer to unknown segment", reader::<node::Owned>(pinned(204, v)).get().unwrap().get_display_name());
    let mut v = simple.clone();
    set_word(&mut v, p, far((1 << 29) - 1, false, 0));
    fails!("M6 far landing pad far beyond words", reader::<node::Owned>(pinned(205, v)).get().unwrap().get_display_name());
    let mut v = simple.clone();
    set_word(&mut v, p, far(simple.len() as u32, false, 0));
    fails!("M7 far landing pad just beyond words", reader::<node::Owned>(pinned(206, v)).get().unwrap().get_display_name());
    let mut v = simple.clone();
    let pad_pos = v.len();
    set_word(&mut v, p, far(pad_pos as u32, true, 0));
    v.push(word_from(far(c as u32, false, 1)));
    v.push(word_from(orig));
    fails!("M8 double-far to other segment", reader::<node::Owned>(pinned(207, v)).get().unwrap().get_display_name());
    let mut v = simple.clone();
    let root_lo = lo(word_at(&v, 0));
    set_word(&mut v, 0, make(root_lo, 0xffff_ffff));
    fails!("M9 root struct beyond words", reader::<node::Owned>(pinned(208, v)).get());
    let mut v = u32_constant(&[1, 2, 3]);
    let root_lo = lo(word_at(&v, 0));
    set_word(&mut v, 0, make(root_lo, (1 << 28 << 3) | 5));
    fails!("M10 root list beyond words", reader::<primitive_list::Owned<u32>>(pinned(209, v)).get());
    // Two levels down: the root and the list are fine, the second nested node's text is not.
    let deep = node_constant(Some("capnp:test"), Some("second"), true);
    // Text sizes count the NUL byte, so "second" has size 7.
    let q = (0..deep.len()).find(|&i| hi(word_at(&deep, i)) == (7 << 3) | 2 && lo(word_at(&deep, i)) & 3 == 1).expect("nested text pointer");
    let mut v = deep.clone();
    set_word(&mut v, q, near(deep.len() as i32 + 100, hi(word_at(&deep, q))));
    let r = reader::<node::Owned>(pinned(210, v)).get().unwrap();
    ok!("M11 root still valid", named(r, "capnp:test"), "");
    fails!("M11 nested text pointer beyond words", r.get_nested_nodes().unwrap().get(1).get_name());
    ok!("M11 sibling text still fine", named(r.get_nested_nodes().unwrap().get(0), "first"), "");
    let mut v = simple.clone();
    set_word(&mut v, p, make(3, 0));
    fails!("M12 other pointer where text expected", reader::<node::Owned>(pinned(211, v)).get().unwrap().get_display_name());
    static EVIL: &[Word] = &[word(0xFF, 0xFF, 0xFF, 0x7F, 0xFF, 0xFF, 0xFF, 0xFF)];
    fails!("M13 original evil input", reader::<text::Owned>(EVIL).get());
    static NONE: &[Word] = &[];
    fails!("M14 empty slice", reader::<text::Owned>(NONE).get());
    // A truncated alias of a valid constant does not reach into the rest of the original.
    let text_words = pinned(7, text_constant("outside the alias"));
    fails!("M15 truncated alias", reader::<text::Owned>(pinned(8, text_words[..2].to_vec())).get());
    let t = reader::<text::Owned>(text_words).get().unwrap();
    ok!("M15 original of alias", t == "outside the alias", "");
    // An inline composite list whose tag word would start exactly at the end of the slice.
    let two = pair_constant();
    assert_eq!((lo(word_at(&two, 0)) & 3, hi(word_at(&two, 0)) & 7), (1, 7), "root is a struct list");
    let mut v = two.clone();
    let end_lo = ((v.len() as i32 - 1) << 2) as u32 | 1;
    set_word(&mut v, 0, make(end_lo, hi(word_at(&two, 0))));
    fails!("M18 list tag at end of words", reader::<struct_list::Owned<node::nested_node::Owned>>(pinned(212, v)).get());
    // A double-far landing pad whose second hop leaves the slice, or only reaches its end.
    let mut v = simple.clone();
    let pad_pos = v.len();
    set_word(&mut v, p, far(pad_pos as u32, true, 0));
    v.push(word_from(far(pad_pos as u32 + 100, false, 0)));
    v.push(word_from(orig));
    fails!("M19 double-far second hop beyond words", reader::<node::Owned>(pinned(213, v)).get().unwrap().get_display_name());
    let mut v = simple.clone();
    let pad_pos = v.len();
    set_word(&mut v, p, far(pad_pos as u32, true, 0));
    v.push(word_from(far(pad_pos as u32 + 2, false, 0)));
    v.push(word_from(orig));
    fails!("M20 double-far second hop at end of words", reader::<node::Owned>(pinned(214, v)).get().unwrap().get_display_name());
    // A far landing pad whose target starts exactly at the end of the slice.
    let mut v = simple.clone();
    let pad_pos = v.len();
    set_word(&mut v, p, far(pad_pos as u32, false, 0));
    v.push(word_from(near(0, hi(orig))));
    fails!("M21 far target at end of words", reader::<node::Owned>(pinned(215, v)).get().unwrap().get_display_name());
    // The other read paths of a returned reader see the same bounds.
    let mut v = simple.clone();
    set_word(&mut v, p, far((1 << 29) - 1, false, 0));
    let r = reader::<node::Owned>(pinned(216, v)).get().unwrap();
    fails!("M22 total_size with far landing pad beyond words", r.total_size());
    let mut v = simple.clone();
    set_word(&mut v, p, near(beyond, hi(orig)));
    let r = reader::<node::Owned>(pinned(217, v)).get().unwrap();
    fails!("M22 total_size with text beyond words", r.total_size());
    fails!("M22 repeated field read", r.get_display_name());
    fails!("M22 copy into a builder", {
        let mut m = message::Builder::new_default();
        m.set_root::<node::Owned>(r)
    });
    std::panic::set_hook(Box::new(|_| {}));
    static EVIL_SCHEMA: RawStructSchema = RawStructSchema {
        encoded_node: EVIL,
        nonunion_members: &[],
        members_by_discriminant: &[],
        members_by_name: &[],
    };
    let panicked = catch_unwind(AssertUnwindSafe(|| {
        capnp::schema::StructSchema::new(RawBrandedStructSchema {
            generic: &EVIL_SCHEMA,
            field_types: |_| unreachable!(),
            annotation_types: |_, _| unreachable!(),
        })
    }))
    .is_err();
    static EVIL_ENUM: RawEnumSchema = RawEnumSchema {
        encoded_node: EVIL,
        annotation_types: |_, _| unreachable!(),
    };
    let panicked_enum = catch_unwind(AssertUnwindSafe(|| capnp::schema::EnumSchema::new(EVIL_ENUM))).is_err();
    let _ = std::panic::take_hook();
    ok!("M16 malformed struct schema panics", panicked, "");
    ok!("M17 malformed enum schema panics", panicked_enum, "");
    // Errors leave earlier constants as they were.
    let good = reader::<text::Owned>(cell(0)).get().map(|v| v == "hello, constant").unwrap_or(false)
        && reader::<node::Owned>(cell(5)).get().map(|r| named(r, "abc")).unwrap_or(false);
    ok!("M23 earlier constants unchanged", good, "");

    out
}

fn main() {
    let report = run();
    print!("{report}");
    if report.contains("FAIL") {
        std::process::exit(1);
    }
    println!("pass");
}
