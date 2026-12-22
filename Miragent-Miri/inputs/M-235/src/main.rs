






fn main() {

    let x: &&u32 = unsafe {
        let x: u32 = 42;
        &&*&raw const x
    };


    let _ = || {
        match x {
            &&_y => {}
        }
    };
}
