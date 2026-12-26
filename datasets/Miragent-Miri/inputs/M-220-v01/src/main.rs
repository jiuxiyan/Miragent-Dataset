











fn main() {

    let x: &(&u32, &u32) = unsafe {
        let (a, b) = (21, 37);
        let ra = &*&raw const a;
        let rb = &*&raw const b;
        &(ra, rb)
    };


    let _ = || {
        match x {
            (&_y, _) => {}
        }
    };
}
