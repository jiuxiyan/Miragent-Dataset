#![forbid(unsafe_code)]
use rand_core::block::{BlockRng, BlockRngCore};
use rand_core::RngCore;
struct Stream(u32);
impl BlockRngCore for Stream {
    type Item = u32;
    type Results = [u32; 16];
    fn generate(&mut self, block: &mut Self::Results) {
        for slot in block.iter_mut() {
            *slot = self.0;
            self.0 += 5;
        }
    }
}
fn main() {
    let mut stream = BlockRng::new(Stream(0x2345_0341));
    let mut word = 0x2345_0341_u32;
    let mut position = 0;
    for len in [4usize, 8, 4, 12] {
        let mut expected = Vec::new();
        for _ in 0..len/4 {
            expected.extend_from_slice(&word.to_le_bytes());
            word += 5;
            position+=1;
        }
        let mut dst = vec![0u8; len];
        assert!(stream.try_fill_bytes(&mut dst).is_ok());
        assert_eq!(dst, expected);
        assert_eq!(stream.index(), position);
        assert_eq!(stream.next_u32(), word);
        word += 5;
        position += 1;
        assert_eq!(stream.index(), position);
    }
    println!("verified");
}
