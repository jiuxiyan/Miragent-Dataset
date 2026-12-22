#![deny(unsafe_code)]
// Evaluator-owned normal client. Controlled substitutions act only on returned data.
fn inspect<T: std::cmp::PartialEq + std::fmt::Debug>(n: u32, got: T, want: T, alternative: T) {
    let inject = std::env::args().nth(1).and_then(|x| x.parse::<u32>().ok()) == Some(n);
    let seen = if inject { alternative } else { got };
    if seen != want {
        eprintln!("mismatch\t{}\t{:?}", n, seen);
        std::process::exit(71);
    }
    println!("ok\t{}\t{:?}", n, seen);
}
macro_rules! observe {
    ($number:expr, $measured:expr, $reference:expr, $contrast:expr $(,)?) => {
        inspect($number, $measured, $reference, $contrast)
    };
}

use std::io::{Read, Write};
use versionize::{VersionMap, Versionize, VersionizeResult};
use vmm_sys_util::fam::{FamStruct, FamStructWrapper};
#[repr(C)]
#[derive(Default, Debug)]
struct Tail([u32; 0]);
#[repr(C)]
#[derive(Default, Debug)]
struct Packet {
    count: u32,
    entries: Tail,
}
#[allow(unsafe_code)]
impl Tail {
    // SAFETY: the wrapper is the sole allocator and always supplies exactly the registered number of entries.
    // No external input is used. The reader below accepts only the declared header for this fixture.
    unsafe fn as_slice(&self, n: usize) -> &[u32] {
        assert!(n <= 4);
        unsafe { std::slice::from_raw_parts(self.0.as_ptr(), n) }
    }
    unsafe fn as_mut_slice(&mut self, n: usize) -> &mut [u32] {
        assert!(n <= 4);
        unsafe { std::slice::from_raw_parts_mut(self.0.as_mut_ptr(), n) }
    }
}
vmm_sys_util::generate_fam_struct_impl!(Packet, u32, entries, u32, count, 4);
impl Versionize for Packet {
    fn version() -> u16 {
        1
    }
    fn serialize<W: Write>(&self, dst: &mut W, map: &VersionMap, n: u16) -> VersionizeResult<()> {
        self.count.serialize(dst, map, n)
    }
    fn deserialize<R: Read>(src: &mut R, map: &VersionMap, n: u16) -> VersionizeResult<Self> {
        let count = u32::deserialize(src, map, n)?;
        assert_eq!(count, 4);
        Ok(Packet {
            count,
            entries: Tail::default(),
        })
    }
}
fn main() {
    let versions = VersionMap::new();
    let values = [63u32, 1, 4, 92];
    let data = FamStructWrapper::<Packet>::from_entries(&values).unwrap();
    let mut bytes = Vec::new();
    data.serialize(&mut bytes, &versions, 1).unwrap();
    let mut input = bytes.as_slice();
    let copy = FamStructWrapper::<Packet>::deserialize(&mut input, &versions, 1).unwrap();
    let len = copy.as_fam_struct_ref().count;
    assert_eq!(len, 4);
    // Check the backing allocation before comparing results. Do not access a reconstructed variable-size slice.
    let storage = copy.into_raw();
    let raw: Vec<_> = storage.into_iter().skip(1).map(|x| x.count).collect();
    observe!(
        1,
        (len, raw, input.len()),
        (4, values.to_vec(), 0),
        (3, vec![63, 1, 4], 0)
    );
}
