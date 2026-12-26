




use std::ptr::NonNull;

fn main() {
    unsafe {
        let ptr;
        ptr = NonNull::<i32>::dangling();
        drop(Box::from_raw(ptr.as_ptr()));
    }
}
