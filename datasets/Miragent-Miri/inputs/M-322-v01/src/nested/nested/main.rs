

#[path = "../../../utils/mod.rs"]
mod utils;


fn main() {
    let mut _x: u32 = 4;
    let int = {
        let cast_input = &_x;
        cast_input as *const u32 as usize
    };

    utils::run_provenance_gc();

    _x = 5;
    let wild = int as *const u32;

    let _fail = unsafe { *wild };
}
