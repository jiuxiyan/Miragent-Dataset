



#[repr(align(256))]
#[derive(Debug)]
struct MuchAlign;

fn main() {

    let mut rounds = 0..20;
    while rounds.next().is_some() {
        let buf = [0u32; 256];




        let mut ptr = &MuchAlign as &dyn std::fmt::Debug;

        unsafe {
            (&mut ptr as *mut _ as *mut *const u8).write(&buf as *const _ as *const u8);
        }

        let _ptr = &*ptr;
    }
}
