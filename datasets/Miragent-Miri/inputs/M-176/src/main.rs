

fn main() {

    unsafe {
        let _val = (1 as *mut u8).offset(1);
    }
}
