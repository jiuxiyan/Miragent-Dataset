//! R-091 · functional tests of simd-json that pass on the original release and on the fixed release
//! alike: documents whose strings sit at least 32 bytes before the end of the input (the 256-bit
//! read of a string in the original then stays inside the input), the error for an invalid
//! document, and the values read back. The documents hold strings, arrays and objects only:
//! both releases read numbers and the atoms true, false and null through a pointer cast to u64,
//! which Miri reports for a buffer that is not 8-byte aligned (unrelated to the advisory).
use simd_json::{to_borrowed_value, to_owned_value, OwnedValue, ValueTrait};

/// A document followed by 40 spaces: JSON allows trailing whitespace, and the 32 bytes the parser
/// reads behind the last string are part of the input.
fn document(text: &str) -> Vec<u8> {
    let mut data = text.as_bytes().to_vec();
    data.extend_from_slice(&[b' '; 40]);
    data
}

#[test]
fn an_object_with_strings_away_from_the_end_parses_into_values() {
    let mut data = document(r#"{"name": "simd", "words": ["a", "b", "c"], "text": "end"}"#);
    let v = to_owned_value(&mut data).unwrap();
    assert!(v.is_object());
    assert_eq!(v["name"].as_string(), Some("simd".to_string()));
    let words = v["words"].as_array().expect("words is an array");
    assert_eq!(words.len(), 3);
    assert_eq!(words[1].as_string(), Some("b".to_string()));
    assert_eq!(v["text"].as_string(), Some("end".to_string()));
    assert!(v["missing"].is_null());
}

#[test]
fn borrowed_and_owned_parsing_agree() {
    let text = r#"{"a": ["x", "y"], "b": {"c": "d"}, "e": "f"}"#;
    let mut owned = document(text);
    let mut borrowed = document(text);
    let owned: OwnedValue = to_owned_value(&mut owned).unwrap();
    let borrowed = to_borrowed_value(&mut borrowed).unwrap();
    let from_borrowed: OwnedValue = borrowed.into();
    assert_eq!(owned, from_borrowed);
    assert_eq!(owned["a"].as_array().map(|a| a[1].as_string()), Some(Some("y".to_string())));
    assert_eq!(owned["b"]["c"].as_string(), Some("d".to_string()));
    assert_eq!(owned["e"].as_string(), Some("f".to_string()));
}

#[test]
fn escapes_in_a_string_are_resolved() {
    let mut data = document(r#"{"key": "line\nbreak \"quote\" \u00fc and slash\\"}"#);
    let v = to_owned_value(&mut data).unwrap();
    assert_eq!(v["key"].as_string(), Some("line\nbreak \"quote\" \u{fc} and slash\\".to_string()));
}

#[test]
fn an_array_of_strings_away_from_the_end_parses() {
    let mut data = document(r#"["one", "two", "three", "four", "five"]"#);
    let v = to_owned_value(&mut data).unwrap();
    let items = v.as_array().expect("an array");
    let names: Vec<String> = items.iter().map(|x| x.as_string().expect("a string")).collect();
    assert_eq!(names, ["one", "two", "three", "four", "five"]);
}

#[test]
fn an_invalid_document_is_an_error() {
    let mut data = document("{invalid}");
    assert!(to_owned_value(&mut data).is_err());
    let mut data = document(r#"{"open": ["a", "b""#);
    assert!(to_borrowed_value(&mut data).is_err());
}
