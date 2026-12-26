



pub fn main() {
    let mut x: u32; x = 0;

    let ref1 = &mut x;

    let int = ref1 as *mut u32 as usize;
    let wild = int as *mut u32;


    unsafe { wild.write(41) };



    let _y = x;


    unsafe { wild.write(0) };
}
