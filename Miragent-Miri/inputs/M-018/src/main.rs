



fn main() {
    unsafe {
        let root = &mut 42;
        let addr = root as *mut i32 as usize;
        let exposed_ptr = addr as *mut i32;

        let root2 = &mut *exposed_ptr;
        let _fool = root2 as *mut _;


        *exposed_ptr = 0;

        let _val = *root2;


    }
}
