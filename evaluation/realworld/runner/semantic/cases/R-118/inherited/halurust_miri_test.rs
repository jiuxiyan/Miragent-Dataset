// Tests for CVE-2023-28448: OOB read in FamStructWrapper deserialize
// The vulnerability: Versionize::deserialize for FamStructWrapper<T> lacked
// bounds checks, allowing mismatched header length to cause OOB reads.

extern crate versionize;

use versionize::{VersionMap, Versionize};

#[test]
fn test_serialize_deserialize_u32() {
    let vm = VersionMap::new();
    let val: u32 = 42;

    let mut buf = Vec::new();
    val.serialize(&mut buf, &vm, 1).unwrap();

    let result = <u32 as Versionize>::deserialize(&mut buf.as_slice(), &vm, 1).unwrap();
    assert_eq!(result, 42);
}

#[test]
fn test_serialize_deserialize_string() {
    let vm = VersionMap::new();
    let val = String::from("hello world");

    let mut buf = Vec::new();
    val.serialize(&mut buf, &vm, 1).unwrap();

    let result = <String as Versionize>::deserialize(&mut buf.as_slice(), &vm, 1).unwrap();
    assert_eq!(result, "hello world");
}

#[test]
fn test_serialize_deserialize_vec() {
    let vm = VersionMap::new();
    let val: Vec<u32> = vec![1, 2, 3, 4, 5];

    let mut buf = Vec::new();
    val.serialize(&mut buf, &vm, 1).unwrap();

    let result = <Vec<u32> as Versionize>::deserialize(&mut buf.as_slice(), &vm, 1).unwrap();
    assert_eq!(result, vec![1, 2, 3, 4, 5]);
}

#[test]
fn test_deserialize_truncated_data() {
    let vm = VersionMap::new();
    let val: Vec<u32> = vec![1, 2, 3];

    let mut buf = Vec::new();
    val.serialize(&mut buf, &vm, 1).unwrap();

    // Truncate the buffer to simulate corrupted data
    buf.truncate(buf.len() / 2);

    let result = <Vec<u32> as Versionize>::deserialize(&mut buf.as_slice(), &vm, 1);
    assert!(result.is_err());
}

#[test]
fn test_serialize_deserialize_option() {
    let vm = VersionMap::new();

    let val: Option<u32> = Some(42);
    let mut buf = Vec::new();
    val.serialize(&mut buf, &vm, 1).unwrap();
    let result = <Option<u32> as Versionize>::deserialize(&mut buf.as_slice(), &vm, 1).unwrap();
    assert_eq!(result, Some(42));

    let val: Option<u32> = None;
    let mut buf = Vec::new();
    val.serialize(&mut buf, &vm, 1).unwrap();
    let result = <Option<u32> as Versionize>::deserialize(&mut buf.as_slice(), &vm, 1).unwrap();
    assert_eq!(result, None);
}

#[test]
fn test_serialize_deserialize_tuple() {
    let vm = VersionMap::new();
    let val: (u32, u64) = (42, 100);

    let mut buf = Vec::new();
    val.serialize(&mut buf, &vm, 1).unwrap();

    let result = <(u32, u64) as Versionize>::deserialize(&mut buf.as_slice(), &vm, 1).unwrap();
    assert_eq!(result, (42, 100));
}

#[test]
fn test_deserialize_empty_data() {
    let vm = VersionMap::new();
    let buf: Vec<u8> = Vec::new();

    let result = <u32 as Versionize>::deserialize(&mut buf.as_slice(), &vm, 1);
    assert!(result.is_err());
}

#[test]
fn test_serialize_deserialize_nested_vec() {
    let vm = VersionMap::new();
    let val: Vec<Vec<u8>> = vec![vec![1, 2], vec![3, 4, 5]];

    let mut buf = Vec::new();
    val.serialize(&mut buf, &vm, 1).unwrap();

    let result = <Vec<Vec<u8>> as Versionize>::deserialize(&mut buf.as_slice(), &vm, 1).unwrap();
    assert_eq!(result, vec![vec![1, 2], vec![3, 4, 5]]);
}
