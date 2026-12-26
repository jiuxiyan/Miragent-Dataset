



fn main() {
    unsafe {
        let mut backing_value = 42;
        let root = &mut backing_value;
        let addr = root as *mut i32 as usize;
        let exposed_ptr = addr as *mut i32;

        let root2 = &mut *exposed_ptr;

        *root2 = 42;




        let _val = *exposed_ptr;





        *root2 = 3;


    }
}
