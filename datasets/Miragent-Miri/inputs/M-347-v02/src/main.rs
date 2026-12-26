







fn main() {
    let x = &mut [0u8; 3];
    let base_address = x as *mut _ as usize;

    let base_addr_aligned = if base_address % 2 == 0 { base_address } else { base_address + 1 };
    let u16_ptr;
    u16_ptr = base_addr_aligned as *mut u16;
    unsafe { *u16_ptr = 2 };
    println!("{:?}", x);
}
