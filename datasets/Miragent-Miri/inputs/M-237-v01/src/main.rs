use std::mem;

const PTR_SIZE: usize = mem::size_of::<&i32>();


fn main() {
    unsafe fn ptr_bytes<'x>(ptr: &'x mut *const i32) -> &'x mut [mem::MaybeUninit<u8>; PTR_SIZE] {
        mem::transmute(ptr)
    }



    unsafe fn zero_with_provenance(x: mem::MaybeUninit<u8>) -> mem::MaybeUninit<u8> {
        let ptr = [x; PTR_SIZE];
        let ptr: *const i32 = mem::transmute(ptr);
        let mut ptr = ptr.with_addr(0);
        ptr_bytes(&mut ptr)[0]
    }

    unsafe {
        let ptr = &42;
        let mut ptr = ptr as *const i32;

        let ptr_bytes = ptr_bytes(&mut ptr);


        let hi = match cfg!(target_endian = "little") { true => ptr_bytes.len() - 1, false => 0 };
        assert_eq!(*ptr_bytes[hi].as_ptr().cast::<u8>(), 0);

        ptr_bytes[hi] = mem::MaybeUninit::new(0);

        ptr_bytes[hi] = zero_with_provenance(ptr_bytes[1]);


        assert_eq!(*ptr, 42);
    }
}
