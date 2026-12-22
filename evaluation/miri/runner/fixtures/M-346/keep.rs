// Preservation tests for M-346.





#[test]
fn keep_invariants_of_type_layout() {
    __miragent_observe(
        "obs1",
        (
            std::mem::align_of::<Aligned>(),
            std::mem::size_of::<Aligned>(),
            std::mem::offset_of!(Aligned, packed.x),
            std::mem::align_of::<Packed>(),
        ),
        (16, 32, 16, 1),
        (1, 17, 16, 1),
    );
}


#[test]
fn keep_reads_nested_x_among_distinct_bytes() {
    let value = Aligned {
        _pad: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
        packed: Packed { _pad: [21, 22, 23, 24, 25], x: 26 },
    };
    __miragent_observe("obs2", unsafe { foo(&value) }, 26, 25);
}


#[test]
fn keep_selects_pointed_element_of_array() {
    let mut mem = [Aligned { _pad: [0; 11], packed: Packed { _pad: [0; 5], x: 5 } }; 4];
    mem[2].packed = Packed { _pad: [9; 5], x: 200 };
    __miragent_observe("obs3", unsafe { foo(&mem[2]) }, 200, 5);
}
