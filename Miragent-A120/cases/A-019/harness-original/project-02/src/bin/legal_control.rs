#![forbid(unsafe_code)]
// B248 r14 reorder RUSTSEC-2021-0050 legal control (identical on both arms).
// reorder_index is a safe public function whose implementation is
// byte-identical on reorder 1.0.3 and 1.1.0; fed an in-range permutation it
// performs the in-place reorder with no out-of-bounds or uninitialized access,
// so it compiles and runs cleanly (rc0) under default Miri on both versions.
// The assertion pins the deterministic reorder result.
fn main() {
    let mut arr = [50i32, 40, 70, 60, 90];
    let mut idx = [3u32, 0, 4, 1, 2];
    reorder::reorder_index(&mut arr, &mut idx);
    assert_eq!(arr, [40, 60, 90, 50, 70]);
    println!("reorder legal control clean: {:?}", arr);
}
