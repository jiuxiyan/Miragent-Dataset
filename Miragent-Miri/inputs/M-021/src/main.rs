



fn main() {
    unsafe {
        let root = &mut 42;
        let addr = root as *mut i32 as usize;
        let exposed_ptr = addr as *mut i32;

        let root2 = &mut *exposed_ptr;

        *root2 = 42;




        let _val = *exposed_ptr;





        *root2 = 3;


    }
}
