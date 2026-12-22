#![forbid(unsafe_code)]
// Evaluator-owned normal client. Controlled substitutions act only on returned data.
fn inspect<T: std::cmp::PartialEq + std::fmt::Debug>(n: u32, got: T, want: T, alternative: T) {
    let inject = std::env::args().nth(1).and_then(|x| x.parse::<u32>().ok()) == Some(n);
    let seen = if inject { alternative } else { got };
    if seen != want {
        eprintln!("mismatch\t{}\t{:?}", n, seen);
        std::process::exit(71);
    }
    println!("ok\t{}\t{:?}", n, seen);
}
macro_rules! observe {
    ($number:expr, $measured:expr, $reference:expr, $contrast:expr $(,)?) => {
        inspect($number, $measured, $reference, $contrast)
    };
}

fn main() {
    let mut doc = b"MS3D000000".to_vec();
    doc.extend_from_slice(&4i32.to_le_bytes());
    doc.extend_from_slice(&[0u8; 8]);
    doc.extend_from_slice(&24.0f32.to_le_bytes());
    doc.extend_from_slice(&2.5f32.to_le_bytes());
    doc.extend_from_slice(&60i32.to_le_bytes());
    doc.extend_from_slice(&0u16.to_le_bytes());
    for n in [1i32, 0, 0, 0, 0, 1, 1, 1] {
        doc.extend_from_slice(&n.to_le_bytes())
    }
    doc.extend_from_slice(&1.0f32.to_le_bytes());
    doc.extend_from_slice(&0i32.to_le_bytes());
    doc.extend_from_slice(&0.5f32.to_le_bytes());
    let model = ms3d::Model::from_bytes(&doc).unwrap();
    observe!(
        1,
        (
            model.header.version,
            model.vertices.len(),
            model.key_frame_data.total_frames,
            model.key_frame_data.current_time
        ),
        (4, 0, 60, 2.5),
        (4, 0, 24, 2.5)
    );
}
