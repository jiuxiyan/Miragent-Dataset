


use std::thread::spawn;

#[derive(Copy, Clone)]
struct EvilSend<T>(pub T);

unsafe impl<T> Send for EvilSend<T> {}
unsafe impl<T> Sync for EvilSend<T> {}

fn main() {

    let t1 = spawn(|| ());
    let t2 = spawn(|| ());
    let t3 = spawn(|| ());
    let t4 = spawn(|| ());
    let setup_1_result = t1.join();
    setup_1_result.unwrap();
    let setup_2_result = t2.join();
    setup_2_result.unwrap();
    let setup_3_result = t3.join();
    setup_3_result.unwrap();
    let setup_4_result = t4.join();
    setup_4_result.unwrap();


    let mut a = 0u32;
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
