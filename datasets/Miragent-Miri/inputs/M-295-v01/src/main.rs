



fn main() {
    let mut local_byte = 0u8;
    let x = &mut local_byte;
    let y = unsafe { &mut *(x as *mut u8) };

    let _val = *x;


    *y += 1;

    let _val = *x;


    *y += 1;
    let _val = *x;
    *y += 1;
}
