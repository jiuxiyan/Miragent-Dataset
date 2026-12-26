
#![feature(allocator_api)]


use std::alloc::Layout;
use std::ptr::NonNull;

#[allow(unused)]
struct MyAlloc(usize, usize);

unsafe impl std::alloc::Allocator for MyAlloc {
    fn allocate(&self, _layout: Layout) -> Result<NonNull<[u8]>, std::alloc::AllocError> {
        unimplemented!()
    }

    unsafe fn deallocate(&self, _ptr: NonNull<u8>, _layout: Layout) {
        unimplemented!()
    }
}

#[repr(C)]
struct MyBox<T> {
    ptr: NonNull<T>,
    alloc: MyAlloc,
}

fn main() {
    let _owner_needs_drop = core::mem::needs_drop::<MyBox<u8>>();
    let b = MyBox { ptr: NonNull::<i32>::dangling(), alloc: MyAlloc(0, 0) };
    let _b: Box<i32, MyAlloc> = unsafe {
        std::mem::transmute(b)
    };
}
