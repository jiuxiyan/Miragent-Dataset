#![forbid(unsafe_code)]

use rand_core::block::{BlockRng, BlockRng64, BlockRngCore};
use rand_core::RngCore;

/// Artificial 8-byte-aligned backing store so the byte offset decides alignment.
#[repr(align(8))]
struct Aligned([u8; 96]);

struct Gen64 {
    ctr: u64,
}

impl BlockRngCore for Gen64 {
    type Item = u64;
    type Results = [u64; 2];

    fn generate(&mut self, results: &mut [u64; 2]) {
        for slot in results.iter_mut() {
            self.ctr = self.ctr.wrapping_add(1);
            *slot = self.ctr;
        }
    }
}

struct Gen32 {
    ctr: u32,
}

impl BlockRngCore for Gen32 {
    type Item = u32;
    type Results = [u32; 8];

    fn generate(&mut self, results: &mut [u32; 8]) {
        for slot in results.iter_mut() {
            self.ctr = self.ctr.wrapping_add(1);
            *slot = self.ctr;
        }
    }
}

fn main() {
    let mut rng = BlockRng::new(Gen32 { ctr: 0 });
    let mut small = [0u8; 3];
    rng.fill_bytes(&mut small[..]);
    let a = rng.next_u32();
    let b = rng.next_u32();
    let c = rng.try_fill_bytes(&mut small[..]).unwrap_or(());
    println!("{:?} {} {} {:?}", small, a, b, c);
}
