//! L-060 · capnp 0.15.1 · functional tests of reading and storing lists through `any_pointer`
//!
//! A pointer list copied from one message into another, a list of structs read where the schema
//! announces a pointer list (its elements' first pointers are the list's elements), and a whole
//! list forwarded with the untyped copy. These pass on the original and on the fixed release alike:
//! they are the interface the fix has to keep.

use capnp::message::{Builder, Reader, ReaderOptions, SegmentArray};
use capnp::{any_pointer, text_list, Word};

/// A word with the given content, least significant byte first.
fn word(value: u64) -> Word {
    let bytes = value.to_le_bytes();
    capnp::word(bytes[0], bytes[1], bytes[2], bytes[3], bytes[4], bytes[5], bytes[6], bytes[7])
}

/// The tag word of an inline composite list, laid out like a struct pointer: `count` in the field
/// a struct pointer uses for its offset, `data` data words and `pointers` pointer words per struct.
fn list_tag(count: u64, data: u64, pointers: u64) -> Word {
    word((count << 2) | (data << 32) | (pointers << 48))
}

/// A list pointer to an inline composite list whose elements occupy the `words` words behind its
/// tag word (the tag is not counted).
fn composite_list_pointer(words: u64) -> Word {
    word(1 | (((words << 3) | 7) << 32))
}

/// One segment, ending with the list: the root is a list of two structs, each one data word and one
/// (null) pointer — what a producer sends who has turned a `List(Text)` field into a list of
/// structs.
fn struct_list_message() -> Vec<Word> {
    vec![
        composite_list_pointer(4), // the root: a list whose two structs take four words
        list_tag(2, 1, 1),         // its tag: two structs, one data word and one pointer each
        word(1),                   // the data word of the first struct
        word(0),                   // its null pointer
        word(2),                   // the data word of the second struct
        word(0),                   // its null pointer
    ]
}

#[test]
fn a_pointer_list_is_copied_from_one_message_into_another() {
    let mut message = Builder::new_default();
    {
        let root = message.init_root::<any_pointer::Builder>();
        let mut list = root.initn_as::<text_list::Builder>(3);
        list.set(0, "alpha".into());
        list.set(1, "beta".into());
        list.set(2, "gamma".into());
    }
    let list = message
        .get_root_as_reader::<any_pointer::Reader>()
        .unwrap()
        .get_as::<text_list::Reader>()
        .unwrap();
    assert_eq!(list.len(), 3);
    assert_eq!(&*list.get(1).unwrap(), "beta");

    let mut out = Builder::new_default();
    out.init_root::<any_pointer::Builder>().set_as(list).unwrap();
    let copied = out
        .get_root_as_reader::<any_pointer::Reader>()
        .unwrap()
        .get_as::<text_list::Reader>()
        .unwrap();
    assert_eq!(copied.len(), 3);
    let texts: Vec<&str> = copied.iter().map(|t| &*t.unwrap()).collect();
    assert_eq!(texts, ["alpha", "beta", "gamma"]);
}

#[test]
fn a_struct_list_is_read_where_a_pointer_list_is_expected() {
    let words = struct_list_message();
    let segment = [Word::words_to_bytes(&words)];
    let reader = Reader::new(SegmentArray::new(&segment), ReaderOptions::new());
    let list = reader
        .get_root::<any_pointer::Reader>()
        .unwrap()
        .get_as::<text_list::Reader>()
        .unwrap();
    assert_eq!(list.len(), 2);
    // the first pointer of each struct is taken for the element; both are null
    assert_eq!(&*list.get(0).unwrap(), "");
    assert_eq!(&*list.get(1).unwrap(), "");
}

#[test]
fn a_whole_list_is_forwarded_as_it_is_with_the_untyped_copy() {
    let words = struct_list_message();
    let segment = [Word::words_to_bytes(&words)];
    let reader = Reader::new(SegmentArray::new(&segment), ReaderOptions::new());
    let root = reader.get_root::<any_pointer::Reader>().unwrap();
    let mut out = Builder::new_default();
    out.init_root::<any_pointer::Builder>().set_as(root).unwrap();
    // the root pointer, the list's tag and the two structs: all six words
    let segments = out.get_segments_for_output();
    assert_eq!(segments.len(), 1);
    assert_eq!(&segments[0][..48], Word::words_to_bytes(&words));
}
