

fn main() {
    let (initial_value, next_value): (i32, i32) = (0, 1);
    unsafe {
        let mut x = initial_value;
        let ptr = std::ptr::addr_of_mut!(x);
        let frozen = &*ptr;
        let _val = *frozen;
        x = next_value;
        let _val = *frozen;


        let _val = x;
    }
}
