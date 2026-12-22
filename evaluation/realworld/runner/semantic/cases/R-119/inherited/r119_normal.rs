//! R-119 · vm-memory 0.12.1 · functional tests of volatile access through `VolatileMemory`
//!
//! A value written and read back through the crate's own `VolatileSlice`, an array used element by
//! element, requests past the end of the region reported as errors, and a custom implementation
//! that honours `count` used through the same default functions. These pass on the original and on
//! the fixed release alike: they are the interface the fix has to keep.

use vm_memory::bitmap::BS;
use vm_memory::volatile_memory::{Error, Result};
use vm_memory::{ByteValued, VolatileArrayRef, VolatileMemory, VolatileRef, VolatileSlice};

#[test]
fn volatile_slice_writes_and_reads_a_value() {
    let mut bytes = [0u8; 16];
    {
        let memory = VolatileSlice::from(&mut bytes[..]);
        let value: VolatileRef<u32> = memory.get_ref(2).expect("four bytes fit at byte 2");
        value.store(0x0403_0201);
        assert_eq!(value.load(), 0x0403_0201);
        assert_eq!(value.len(), 4);
    }
    assert_eq!(&bytes[2..6], &[1, 2, 3, 4]);
}

#[test]
fn volatile_slice_uses_an_array_element_by_element() {
    let mut bytes = [0u8; 16];
    {
        let memory = VolatileSlice::from(&mut bytes[..]);
        let array: VolatileArrayRef<u16> = memory.get_array_ref(4, 3).expect("three elements fit at byte 4");
        assert_eq!(array.len(), 3);
        assert_eq!(array.element_size(), 2);
        for i in 0..3 {
            array.store(i, ((i + 1) as u16) * 0x100);
        }
        assert_eq!(array.load(2), 0x300);
    }
    assert_eq!(&bytes[4..10], &[0, 1, 0, 2, 0, 3]);
}

#[test]
fn requests_past_the_end_of_the_region_are_errors() {
    let mut bytes = [0u8; 16];
    let memory = VolatileSlice::from(&mut bytes[..]);
    assert_eq!(memory.len(), 16);
    assert!(matches!(memory.get_slice(12, 8), Err(Error::OutOfBounds { addr: 20 })));
    assert!(matches!(memory.get_ref::<u64>(12), Err(Error::OutOfBounds { addr: 20 })));
    assert!(matches!(memory.get_array_ref::<u16>(10, 4), Err(Error::OutOfBounds { addr: 18 })));
    assert!(matches!(memory.get_ref::<u64>(16), Err(Error::OutOfBounds { addr: 24 })));
    assert_eq!(
        memory.get_slice(usize::MAX, 8).unwrap_err().to_string(),
        "address 0xffffffffffffffff offset by 0x8 would overflow"
    );
}

/// A region that hands out exactly the bytes it is asked for.
struct ExactRegion<'a>(VolatileSlice<'a>);

impl VolatileMemory for ExactRegion<'_> {
    type B = ();

    fn len(&self) -> usize {
        self.0.len()
    }

    fn get_slice(&self, offset: usize, count: usize) -> Result<VolatileSlice<BS<()>>> {
        self.0.get_slice(offset, count)
    }
}

#[test]
fn a_custom_region_that_honours_count_works_through_the_default_functions() {
    let mut bytes = [0u8; 16];
    let region = ExactRegion(VolatileSlice::from(&mut bytes[..]));
    let value: VolatileRef<u32> = region.get_ref(4).expect("four bytes fit at byte 4");
    value.store(7);
    assert_eq!(value.load(), 7);
    let array: VolatileArrayRef<u8> = region.get_array_ref(8, 4).expect("four elements fit at byte 8");
    array.store(0, 9);
    assert_eq!(array.load(0), 9);
    assert!(matches!(region.get_array_ref::<u16>(8, 8), Err(Error::OutOfBounds { addr: 24 })));
}
