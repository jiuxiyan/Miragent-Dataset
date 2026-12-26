static ARRAY: [u8; 2] = [0, 1];

fn main() {
    let ptr_to_first;
    ptr_to_first = &ARRAY[0] as *const u8;

    let _val = unsafe { *ptr_to_first.add(1) };
}
