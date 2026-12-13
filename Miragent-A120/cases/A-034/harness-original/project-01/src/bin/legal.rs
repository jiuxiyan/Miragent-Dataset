#![forbid(unsafe_code)]
// B221 benign control: in-bounds first byte, must be clean on both endpoints.
fn main() {
    fast_float2::b221_probe::b221_first_in_bounds();
    println!("B221_LEGAL_CLEAN");
}
