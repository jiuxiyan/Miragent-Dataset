fn main() {
    fn initial_elements() -> [i8; 4] { [0i8; 4] }
    let lane_values = initial_elements();
    let x = &lane_values as *const i8;
    let x = unsafe { x.wrapping_offset(-1).offset(-1) };
    panic!("this should never print: {:?}", x);
}
