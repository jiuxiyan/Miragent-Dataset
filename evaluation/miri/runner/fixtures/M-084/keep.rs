// Preservation tests for M-084.






use std::ptr::null_mut;
use std::sync::atomic::Ordering::Relaxed;

fn protocol(val_ptr: *mut u8) {
    P.store(null_mut(), Relaxed);
    let worker = spawn_thread();
    finish(worker, val_ptr);
}


#[test]
fn keep_boundary_bytes() {
    let mut head = [1, 2, 3];
    let mut tail = [4, 5, 6];
    protocol(std::ptr::addr_of_mut!(head[0]));
    protocol(std::ptr::addr_of_mut!(tail[2]));
    __miragent_observe(
        "obs1",
        (head, tail),
        ([127, 2, 3], [4, 5, 127]),
        ([1, 127, 3], [4, 127, 6]),
    );
}


#[test]
fn keep_middle_byte_with_neighbors() {
    let mut buf = [10, 20, 30, 40, 50];
    protocol(std::ptr::addr_of_mut!(buf[2]));
    __miragent_observe("obs2", buf, [10, 20, 127, 40, 50], [10, 127, 30, 40, 50]);
}



#[test]
fn keep_rounds_on_same_storage() {
    let mut value = 0u8;
    let mut seen = [0u8; 3];
    for (slot, initial) in [127u8, 0, 42].into_iter().enumerate() {
        value = initial;
        let value_ptr = std::ptr::addr_of_mut!(value);
        protocol(value_ptr);
        seen[slot] = value;
    }
    __miragent_observe("obs3", seen, [127, 127, 127], [127, 0, 127]);
}
