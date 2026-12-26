use std::mem;

#[repr(C, usize)]
#[allow(unused)]
enum E {
    Var1(usize),
    Var2(usize),
}



fn main() {
    assert_eq!(mem::size_of::<E>(), 2 * mem::size_of::<usize>());



    let ptr = &42;
    let ptr = ptr as *const i32;
    let ptrs = [(ptr.with_addr(0), ptr)];

    let ints: [E; 1] = unsafe { mem::transmute(ptrs) };

    let discriminant = unsafe { (&raw const ints[0]).cast::<*const i32>().read() };

    let ptr = discriminant.with_addr(ptr.addr());

    let _val = unsafe { *ptr };
}
