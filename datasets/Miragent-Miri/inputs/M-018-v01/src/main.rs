



fn main() {
    unsafe {
        let mut backing_value = 42;
        let root = &mut backing_value;
        let addr = root as *mut i32 as usize;
        let exposed_ptr = addr as *mut i32;

        let root2 = &mut *exposed_ptr;
        let _fool = root2 as *mut _;


        *exposed_ptr = 0;

        let _val = *root2;


    }
}
