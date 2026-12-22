// Preservation tests for M-364.






#[test]
fn keep_all_values_at_both_end_fragments() {
    let source = 0u16;
    let last = std::mem::size_of::<*const ()>() - 1;
    let mut matched = 0usize;
    for val in 0..=255u8 {
        let first = unsafe { byte_with_provenance(val, &source, 0).assume_init() };
        let end = unsafe { byte_with_provenance(val, &source, last).assume_init() };
        if first == val && end == val {
            matched += 1;
        }
    }
    __miragent_observe("obs1", matched, 256, 255);
}


#[test]
fn keep_every_fragment_of_one_value() {
    let source = 7i32;
    let mut fragments = [0u8; std::mem::size_of::<*const ()>()];
    for (idx, slot) in fragments.iter_mut().enumerate() {
        *slot = unsafe { byte_with_provenance(0xa5, &source, idx).assume_init() };
    }
    __miragent_observe("obs2", fragments, [0xa5u8; 8], [0xa5, 0xa5, 0xa5, 0xa5, 0xa5, 0xa5, 0xa5, 0]);
}


#[test]
fn keep_high_bit_values_keep_their_bits() {
    let source = 0u64;
    let first = unsafe { byte_with_provenance(0x80, &source, 3).assume_init() };
    let second = unsafe { byte_with_provenance(0xfe, &source, 1).assume_init() };
    let third = unsafe { byte_with_provenance(0xc3, &source, 6).assume_init() };
    __miragent_observe("obs3", (first, second, third), (0x80, 0xfe, 0xc3), (0xff, 0xff, 0xff));
}
