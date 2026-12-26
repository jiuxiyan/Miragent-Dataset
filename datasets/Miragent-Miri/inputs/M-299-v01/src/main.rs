

fn main() {

    let pair;
    pair = ((), 1);
    let x = &pair.0;
    let ptr = (&raw const *x).cast::<i32>().cast_mut();
    unsafe { ptr.write(0) };
}
