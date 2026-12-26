

use core::ptr::addr_of_mut;



fn main() {
    unsafe {
        let mut backing_value = [0u8; 16];
        let data = &mut backing_value;


        let rmut = &mut *addr_of_mut!(data[0..6]);
        rmut[3] += 1;
        rmut[4] += 1;
        rmut[5] += 1;


        let _v = data[3];
        let _v = data[4];
        let _v = data[5];
        data[4] = 1;
        data[5] = 1;


        rmut[5] += 1;
    }
}
