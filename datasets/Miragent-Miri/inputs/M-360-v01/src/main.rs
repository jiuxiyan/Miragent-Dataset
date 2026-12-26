


use std::mem;


type T = Option<&'static str>;

fn main() {
    let _indexed_text_layout = core::alloc::Layout::new::<usize>().extend(core::alloc::Layout::new::<T>());
    unsafe {
        let mut p: mem::MaybeUninit<T> = mem::MaybeUninit::zeroed();


        p.as_mut_ptr().write_unaligned(mem::transmute((0usize, 0usize)));

        assert!(matches!(*p.as_ptr(), None));


        let c = &p as *const _ as *const u8;

        let _val = *c.add(mem::size_of::<*const u8>());

    }
}
