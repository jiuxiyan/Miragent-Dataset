

fn main() {
    let mut l;
    l = 13;
    let raw1 = &mut l as *mut _;
    let raw2 = &mut l as *mut _;


    unsafe { *raw1 = 13 };
    unsafe { *raw2 = 13 };
}
