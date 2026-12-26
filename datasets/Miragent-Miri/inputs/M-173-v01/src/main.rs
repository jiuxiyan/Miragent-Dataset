use core::ptr;

fn main() {
    unsafe {
        let base = ptr::without_provenance::<()>(10);
        let unit = &*base;
        let p1;
        p1 = unit as *const ();

        let base = ptr::without_provenance::<()>(11);
        let unit = &*base;
        let p2 = unit as *const ();



        let _ = p1.byte_offset_from(p1);


        let _ = p1.byte_offset_from(p2);
    }
}
