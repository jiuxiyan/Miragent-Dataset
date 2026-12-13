#![forbid(unsafe_code)]
// Sole per-arm delta: bra 0.1.1 renamed the public struct GreedyBufReader ->
// GreedyAccessReader. This one-line alias lets the byte-identical src/bin/*.rs
// exercise the same type on both arms; no logic lives here.
pub type Reader<R> = bra::GreedyBufReader<R>;
