// Preservation tests for M-345.





#[test]
fn keep_boundary_bytes_with_extreme_neighbor() {
    let low = S { x: 0, y: u32::MAX };
    let high = S { x: u8::MAX, y: 0 };
    __miragent_observe(
        "obs1",
        (unsafe { foo(&low) }, unsafe { foo(&high) }),
        (0, 255),
        (255, 0),
    );
}



#[test]
fn keep_reads_the_addressed_element() {
    #[repr(C)]
    struct Outer {
        lead: u32,
        inner: S,
    }
    let pair = [
        Outer { lead: 0xAABBCCDD, inner: S { x: 3, y: 5 } },
        Outer { lead: 0x11223344, inner: S { x: 200, y: 7 } },
    ];
    __miragent_observe(
        "obs2",
        (unsafe { foo(&pair[0].inner) }, unsafe { foo(&pair[1].inner) }),
        (3, 200),
        (221, 68),
    );
}


#[test]
fn keep_value_is_untouched_by_the_read() {
    let value = S { x: 7, y: 0x11223344 };
    let got = unsafe { foo(&value) };
    __miragent_observe(
        "obs3",
        (got, value.x, value.y),
        (7, 7, 287454020),
        (7, 8, 287454020),
    );
}
