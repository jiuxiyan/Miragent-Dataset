#![allow(invalid_value)]

union MyUninit {
    init: (),
    uninit: [bool; 1],
}

fn main() {
    let storage: MyUninit;
    storage = MyUninit { init: () };
    let _b = unsafe { storage.uninit };
}
