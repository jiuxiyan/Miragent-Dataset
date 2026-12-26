


use std::mem;


#[allow(unused)]
enum E {
    None,
    Some(&'static (), &'static (), usize),
}

fn main() {
    unsafe {
        let mut p: mem::MaybeUninit<E> = mem::MaybeUninit::zeroed();


        p.as_mut_ptr().write_unaligned(mem::transmute((0usize, 0usize, 0usize)));

        assert!(matches!(*p.as_ptr(), E::None));



        let c = &p as *const _ as *const u8;
        let padding_offset = mem::size_of::<&'static ()>();

        let _val = *c.add(padding_offset);

    }
}
