//! Supplementary check for transpose's error-return and output conventions.
//!
//! Maintainer input, not an original test. `transpose` reports a product that overflows or
//! disagrees with the slices as `Err` and leaves the output untouched; a program that ignores the
//! result simply keeps an unchanged output. `transpose_inplace` keeps its panic contract. The
//! checks read the returned value and compare the output, so they do not depend on the exit code.
#![forbid(unsafe_code)]
use std::panic::{catch_unwind, AssertUnwindSafe};
use transpose::{transpose, transpose_inplace, TransposeError};

const MARK: u32 = 0xDEAD_0000;

/// Row-major `width` x `height` input, transposed.
fn expected(input: &[u32], width: usize, height: usize) -> Vec<u32> {
    (0..width).flat_map(|x| (0..height).map(move |y| input[y * width + x])).collect()
}

fn lcg(state: &mut u64) -> u32 {
    *state = state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    (*state >> 33) as u32
}

static FAILED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

fn ok(label: &str, good: bool, detail: &str) {
    if !good {
        FAILED.store(true, std::sync::atomic::Ordering::SeqCst);
    }
    println!("{} {}{}", if good { "ok" } else { "FAIL" }, label, detail);
}

fn marked(n: usize) -> Vec<u32> {
    (0..n as u32).map(|i| MARK + i).collect()
}

/// Runs `f`, expecting a panic.
fn panics(label: &str, f: impl FnOnce()) -> bool {
    let prev = std::panic::take_hook();
    std::panic::set_hook(Box::new(|_| {}));
    let caught = catch_unwind(AssertUnwindSafe(f));
    std::panic::set_hook(prev);
    match caught {
        Err(e) => {
            let msg = e.downcast_ref::<String>().cloned().or_else(|| e.downcast_ref::<&str>().map(|s| s.to_string())).unwrap_or_default();
            println!("   note {} panics: {}", label, msg);
            true
        }
        Ok(()) => false,
    }
}

fn main() {
    let mut rng = 42u64;
    let shapes = [(1usize, 1usize), (1, 7), (7, 1), (2, 3), (3, 2), (15, 17), (16, 16), (32, 40), (300, 2), (2, 300), (64, 64)];
    // Legal use: every size class of the library (small, tiled, recursive).
    let mut legal = true;
    for &(w, h) in &shapes {
        let input: Vec<u32> = (0..w * h).map(|_| lcg(&mut rng)).collect();
        let mut output = marked(w * h);
        let result = transpose(&input, &mut output, w, h);
        legal &= result == Ok(()) && output == expected(&input, w, h);
        let mut back = marked(w * h);
        legal &= transpose(&output, &mut back, h, w) == Ok(()) && back == input;
    }
    ok("L1 legal shapes transpose and transpose back", legal, "");
    let input: Vec<(u8, i16)> = (0..12u8).map(|i| (i, -(i as i16))).collect();
    let mut output = vec![(0u8, 0i16); 12];
    ok("L2 non-primitive element type", transpose(&input, &mut output, 3, 4) == Ok(()) && output == expected(&(0..12u32).collect::<Vec<_>>(), 3, 4).iter().map(|&v| (v as u8, -(v as i16))).collect::<Vec<_>>(), "");

    // The returned error is exact and the output is untouched.
    let five: Vec<u32> = (0..5).collect();
    let mut output = marked(6);
    let e = transpose(&five, &mut output, 2, 3);
    ok("E1 input shorter than the product", e == Err(TransposeError::SizeMismatch { product: 6, input: 5, output: 6 }) && output == marked(6), "");
    let six: Vec<u32> = (0..6).collect();
    let mut output = marked(5);
    let e = transpose(&six, &mut output, 2, 3);
    ok("E2 output shorter than the product", e == Err(TransposeError::SizeMismatch { product: 6, input: 6, output: 5 }) && output == marked(5), "");
    let mut output = marked(6);
    let e = transpose(&six, &mut output, 0, 0);
    ok("E3 zero product against non-empty slices", e == Err(TransposeError::SizeMismatch { product: 0, input: 6, output: 6 }) && output == marked(6), "");
    let two: Vec<u32> = [7, 9].iter().copied().collect();
    for &(w, h) in &[(usize::MAX, 2usize), (2, usize::MAX), (usize::MAX, usize::MAX), (1 << 33, 1 << 31), (1usize << 63, 4)] {
        let mut output = marked(2);
        let e = transpose(&two, &mut output, w, h);
        ok(&format!("E4 overflow {w} x {h}"), e == Err(TransposeError::Overflow) && output == marked(2), "");
    }
    // A product that would wrap around to the slice length without the check.
    let wrapped = (usize::MAX / 2 + 2) as u128 * 2;
    ok("E5 the wrapping example really wraps", wrapped % (1u128 << 64) == 2, &format!(" product mod 2^64 = {}", wrapped % (1u128 << 64)));
    let mut output = marked(2);
    let e = transpose(&two, &mut output, usize::MAX / 2 + 2, 2);
    ok("E5 a product that wraps to the slice length is refused", e == Err(TransposeError::Overflow) && output == marked(2), "");
    let mut nothing: Vec<u32> = Vec::new();
    let empty = transpose(&[], &mut nothing, 0, 5) == Ok(()) && transpose(&[], &mut nothing, 5, 0) == Ok(()) && transpose(&[], &mut nothing, 0, 0) == Ok(()) && nothing.is_empty();
    ok("E6 empty slices with a zero dimension", empty, "");
    let text = TransposeError::SizeMismatch { product: 6, input: 5, output: 6 }.to_string();
    ok("E7 the mismatch message names the three numbers", text.contains('6') && text.contains('5') && TransposeError::Overflow.to_string().contains("overflows"), &format!(" \"{text}\""));

    // A program that ignores the result, like the original test does.
    let mut output = marked(6);
    ignore_it(&five, &mut output);
    ok("E8 ignoring the result leaves the output unchanged and goes on", output == marked(6), "");
    let mut output = marked(2);
    ignore_overflow(&two, &mut output);
    ok("E8 ignoring an overflow leaves the output unchanged", output == marked(2), "");

    // The in-place interface keeps its panic contract.
    let mut inplace = true;
    for &(w, h) in &shapes {
        let source: Vec<u32> = (0..w * h).map(|_| lcg(&mut rng)).collect();
        let mut buffer = source.clone();
        let mut scratch = vec![0u32; w.max(h)];
        transpose_inplace(&mut buffer, &mut scratch, w, h);
        inplace &= buffer == expected(&source, w, h);
        transpose_inplace(&mut buffer, &mut scratch, h, w);
        inplace &= buffer == source;
    }
    ok("P1 in-place transpose and back", inplace, "");
    let mut buffer = six.clone();
    let mut scratch = vec![0u32; 3];
    let caught = panics("P2", || transpose_inplace(&mut buffer, &mut scratch, 2, 4));
    ok("P2 in-place size mismatch panics before writing", caught && buffer == six, "");
    let mut buffer = two.clone();
    let mut scratch = vec![0u32; 2];
    let caught = panics("P3", || transpose_inplace(&mut buffer, &mut scratch, usize::MAX, 2));
    ok("P3 in-place overflow panics before writing", caught && buffer == two, "");
    let mut buffer: Vec<u32> = Vec::new();
    let mut scratch: Vec<u32> = Vec::new();
    transpose_inplace(&mut buffer, &mut scratch, 0, 0);
    ok("P4 in-place empty buffer", buffer.is_empty(), "");

    if FAILED.load(std::sync::atomic::Ordering::SeqCst) {
        std::process::exit(1);
    }
    println!("pass");
}

#[allow(unused_must_use)]
fn ignore_it(input: &[u32], output: &mut [u32]) {
    transpose(input, output, 2, 3);
}

fn ignore_overflow(input: &[u32], output: &mut [u32]) {
    let _ = transpose(input, output, usize::MAX, 2);
}
