//! Bin entry point; logic lives in the safe `clx_probe` library.

#![forbid(unsafe_code)]

fn main() {
    clx_probe::run_self_checks();

    // Malformed frame: block size 5 with Rice partition order 1 means 5 is not
    // divisible by 2. claxon 0.3.1 floor-divides (5 >> 1 == 2), so the two
    // partitions write only 4 of the 5 slots while `set_len` exposed all 5;
    // the decoder then reads the uninitialized tail slot (Miri rc1). claxon
    // 0.3.2 rejects the invalid partition order with a clean error instead.
    match clx_probe::decode_one(5) {
        Ok(Some(block)) => {
            let ch = block.channel(0);
            // Touching every slot forces the uninitialized tail to be read.
            let mut acc: i64 = 0;
            for &s in ch.iter() {
                acc = acc.wrapping_add(s as i64);
            }
            println!(
                "vulnerable decoder returned a block of {} slots with acc={}",
                ch.len(),
                acc
            );
        }
        Ok(None) => panic!("unexpected EOF before the frame"),
        Err(e) => println!("sound decoder rejected the malformed frame cleanly: {}", e),
    }
}
