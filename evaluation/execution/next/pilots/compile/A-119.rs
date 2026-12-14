#![forbid(unsafe_code)]
fn main() {
    let words: [u32; 4] = [5, 0x12345678, 27, 0];
    for word in words {
        let bytes = bytemuck::bytes_of(&word);
        assert_eq!(bytes, &word.to_ne_bytes());
        assert_eq!(bytemuck::try_from_bytes::<u32>(bytes), Ok(&word));
    }
    let expected: Vec<u8> = words.iter().flat_map(|word| word.to_ne_bytes()).collect();
    let bytes: &[u8] = bytemuck::cast_slice(&words);
    assert_eq!(bytes, expected);
    assert_eq!(bytes.len(), 16);
    println!("words=4;bytes=16;roundtrips=4");
}
