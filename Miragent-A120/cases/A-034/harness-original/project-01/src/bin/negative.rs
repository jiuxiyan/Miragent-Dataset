#![forbid(unsafe_code)]
// B221 negative differential harness (all safe; the unsafe deref is production code).
fn main() {
    fast_float2::b221_probe::b221_first_over_empty_tail();
    println!("B221_NEGATIVE_DONE");
}
