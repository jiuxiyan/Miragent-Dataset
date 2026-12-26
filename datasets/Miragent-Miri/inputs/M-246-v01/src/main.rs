








use std::mem::MaybeUninit;

fn main() {
    let uninit: MaybeUninit<i32>;
    uninit = MaybeUninit::uninit();
    let bad_ref: &i32 = unsafe { uninit.assume_init_ref() };
    let &(0 | _) = bad_ref;

}
