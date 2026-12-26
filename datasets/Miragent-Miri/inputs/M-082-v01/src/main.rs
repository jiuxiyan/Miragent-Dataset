


use std::thread::spawn;

#[derive(Copy, Clone)]
struct EvilSend<T>(pub T);

unsafe impl<T> Send for EvilSend<T> {}
unsafe impl<T> Sync for EvilSend<T> {}

fn main() {

    let first_thread = spawn(|| ());
    let t2 = spawn(|| ());
    let t3 = spawn(|| ());
    let t4 = spawn(|| ());
    first_thread.join().unwrap();
    t2.join().unwrap();
    t3.join().unwrap();
    t4.join().unwrap();


    let mut a;
    a = 0u32;
    let b = &mut a as *mut u32;
    let c = EvilSend(b);
    unsafe {
        let j1 = spawn(move || {
            let c = c;
            *c.0 = 32;
        });

        let j2 = spawn(move || {
            let c = c;
            *c.0 = 64;
        });

        j1.join().unwrap();
        j2.join().unwrap();
    }
}
