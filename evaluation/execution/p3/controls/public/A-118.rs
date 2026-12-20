#![forbid(unsafe_code)]
use rand_core::block::{BlockRng, BlockRngCore};
use rand_core::RngCore;

struct Counter(u32);

impl BlockRngCore for Counter {
    type Item = u32;
    type Results = [u32; 8];

    fn generate(&mut self, block: &mut Self::Results) {
        for word in block {
            self.0 += 1;
            *word = self.0;
        }
    }
}

fn main() {
    let base = 0x12345600;
    let mut rng = BlockRng::new(Counter(base));
    let mut first = [0u8; 3];
    rng.fill_bytes(&mut first);
    assert_eq!(first, [1, 0x56, 0x34]);
    assert_eq!(rng.index(), 1);
    assert_eq!(rng.next_u32(), base + 2);
    assert_eq!(rng.next_u32(), base + 3);

    let mut next = [0u8; 3];
    rng.try_fill_bytes(&mut next)
        .expect("three-byte request should succeed");
    assert_eq!(next, [4, 0x56, 0x34]);
    assert_eq!(rng.index(), 4);
    let after = rng.next_u32();
    assert_eq!(after, base + 5);
    assert_eq!(rng.index(), 5);
    println!("first={first:?} result=Ok(()) next={next:?} after={after:08x} position=5");
}
