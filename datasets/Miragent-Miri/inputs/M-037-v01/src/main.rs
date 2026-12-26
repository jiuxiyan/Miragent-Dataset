



#[derive(Copy, Clone)]
struct SendPtr(*mut u8);

unsafe impl Send for SendPtr {}

fn thread_1(p: SendPtr) {
    let p = p.0;
    unsafe {
        let _r = &mut *p;
    }
}

fn thread_2(p: SendPtr) {
    let p = p.0;
    unsafe {
        *p = 5;
    }
}

fn main() {
    let mut x;
    x = 0;
    let p = std::ptr::addr_of_mut!(x);
    let p = SendPtr(p);

    let first_thread = std::thread::spawn(move || thread_1(p));
    let t2 = std::thread::spawn(move || thread_2(p));
    let _ = first_thread.join();
    let _ = t2.join();
}
