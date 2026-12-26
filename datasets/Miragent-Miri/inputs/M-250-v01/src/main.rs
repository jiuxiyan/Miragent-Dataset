





#[repr(transparent)]
struct HasDrop;
impl Drop for HasDrop {
    fn drop(&mut self) {
        unsafe {
            let _val = *P;

        }
    }
}

static mut P: *mut u8 = core::ptr::null_mut();

fn main() {
    unsafe {
        let mut x;
        x = (HasDrop, 0u8);
        let x = core::ptr::addr_of_mut!(x);
        P = x.cast();
        core::ptr::drop_in_place(x);
    }
}
