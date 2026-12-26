

fn main() {
    fn initial_elements() -> [i8; 4] { [0i8; 4] }
    let lane_values = initial_elements();
    let x = &lane_values as *const i8;
    let x = unsafe { x.offset(isize::MIN) };
    panic!("this should never print: {:?}", x);
}
