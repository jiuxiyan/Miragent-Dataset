pub fn show(label: &str, result: &std::result::Result<Vec<u8>, lz4_flex::block::DecompressError>) {
    match result {
        Ok(bytes) => println!("{label}: Ok len={} bytes={:02x?}", bytes.len(), bytes),
        Err(err) => println!("{label}: Err {err:?}"),
    }
}

pub fn show_into(label: &str, output: &[u8], written: &std::result::Result<usize, lz4_flex::block::DecompressError>) {
    match written {
        Ok(n) => println!("{label}: Ok written={n} prefix={:02x?}", &output[..(*n).min(output.len())]),
        Err(err) => println!("{label}: Err {err:?}"),
    }
}
