#![forbid(unsafe_code)]
// Model-based exercise of rkyv 0.8, written by the maintainer as a supplementary input (never a test):
//  1. InlineVec against a Vec model, with a counting element type so that a leak or a double drop is visible,
//     and with a Copy element type for extend_from_slice, which copies bitwise;
//  2. the panic-in-drop clear scenario of the original target, detected by the length alone so that the
//     original release fails on an assertion instead of on the double drop;
//  3. archive / deserialize round trips of a few types through to_bytes and from_bytes.
use rkyv::rancor::Error;
use rkyv::util::InlineVec;
use rkyv::{Archive, Deserialize, Serialize, from_bytes, to_bytes};
use std::fmt::Write as _;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::atomic::{AtomicIsize, Ordering};

static ALIVE: AtomicIsize = AtomicIsize::new(0);

fn live() -> isize {
    ALIVE.load(Ordering::SeqCst)
}

#[derive(Archive, Deserialize, Serialize, PartialEq, Eq, Debug)]
pub struct D(pub u32);

impl D {
    fn new(v: u32) -> Self {
        ALIVE.fetch_add(1, Ordering::SeqCst);
        D(v)
    }
}

impl Clone for D {
    fn clone(&self) -> Self {
        D::new(self.0)
    }
}

impl Drop for D {
    fn drop(&mut self) {
        ALIVE.fetch_sub(1, Ordering::SeqCst);
    }
}

struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        let mut x = self.0;
        x ^= x >> 12;
        x ^= x << 25;
        x ^= x >> 27;
        self.0 = x;
        x.wrapping_mul(0x2545F4914F6CDD1D)
    }

    fn below(&mut self, n: u64) -> u64 {
        assert!(n > 0);
        self.next() % n
    }
}

fn values(v: &[D]) -> Vec<u32> {
    v.iter().map(|d| d.0).collect()
}

fn model(seed: u64, steps: usize) -> u64 {
    assert_eq!(live(), 0);
    let mut r = Rng(seed | 1);
    let mut v: InlineVec<D, 8> = InlineVec::new();
    let mut m: Vec<u32> = Vec::new();
    let mut acc = 0u64;
    for _ in 0..steps {
        let len = m.len();
        match r.below(10) {
            0 if len < v.capacity() => {
                let x = r.next() as u32;
                v.push(D::new(x));
                m.push(x);
            }
            1 if len > 0 => assert_eq!(v.pop().unwrap().0, m.pop().unwrap(), "pop"),
            2 if len + 3 <= v.capacity() => {
                //three pushes in a row, kept short so that the capacity is never exceeded
                for _ in 0..3 {
                    let x = r.next() as u32;
                    v.push(D::new(x));
                    m.push(x);
                }
            }
            3 if len > 0 => {
                //pop down to a shorter length
                let n = r.below(len as u64) as usize;
                while m.len() > n {
                    assert_eq!(v.pop().unwrap().0, m.pop().unwrap(), "pop to length");
                }
            }
            4 if len > 0 => {
                let i = r.below(len as u64) as usize;
                assert_eq!(v[i].0, m[i], "index");
                let got: Vec<u32> = v.iter().map(|d| d.0).collect();
                assert_eq!(got, m, "iter");
                for d in v.iter_mut() {
                    d.0 = d.0.wrapping_add(1);
                }
                for x in m.iter_mut() {
                    *x += 1;
                }
            }
            5 if len > 0 => {
                let drained: Vec<D> = v.drain().collect();
                assert_eq!(values(&drained), m, "drain");
                assert_eq!(v.len(), 0, "drain leaves nothing");
                drop(drained);
                m.clear();
            }
            6 => {
                assert_eq!(values(v.as_slice()), m, "as_slice");
                assert_eq!(v.is_empty(), m.is_empty(), "is_empty");
            }
            7 if len + 2 <= v.capacity() => {
                // reserve keeps the elements; the vector is inline, so the pointer does not move.
                let before = values(v.as_slice());
                v.reserve(2);
                assert_eq!(values(v.as_slice()), before, "reserve");
            }
            _ => {
                v.clear();
                m.clear();
            }
        }
        assert_eq!(v.len(), m.len(), "len");
        assert_eq!(values(v.as_slice()), m, "contents");
        assert_eq!(live() as usize, m.len(), "live elements");
        acc = acc.wrapping_mul(3).wrapping_add(m.len() as u64);
    }
    drop(v);
    assert_eq!(live(), 0, "drop");
    m.iter().fold(acc, |a, x| a.wrapping_mul(5).wrapping_add(u64::from(*x)))
}

/// InlineVec of a Copy element type: extend_from_slice copies bitwise, so it is only sound for Copy elements.
fn model_copy(seed: u64, steps: usize) -> u64 {
    let mut r = Rng(seed | 1);
    let mut v: InlineVec<u32, 8> = InlineVec::new();
    let mut m: Vec<u32> = Vec::new();
    let mut acc = 0u64;
    for _ in 0..steps {
        let len = m.len();
        match r.below(8) {
            0 if len < v.capacity() => {
                let x = r.next() as u32;
                v.push(x);
                m.push(x);
            }
            1 if len > 0 => assert_eq!(v.pop().unwrap(), m.pop().unwrap(), "pop (copy)"),
            2 if len + 3 <= v.capacity() => {
                let xs: Vec<u32> = (0..3).map(|_| r.next() as u32).collect();
                v.extend_from_slice(&xs);
                m.extend_from_slice(&xs);
            }
            3 if len > 0 => {
                let n = r.below(len as u64) as usize;
                while m.len() > n {
                    assert_eq!(v.pop().unwrap(), m.pop().unwrap(), "pop to length (copy)");
                }
            }
            4 if len > 0 => {
                let i = r.below(len as u64) as usize;
                assert_eq!(v[i], m[i], "index (copy)");
                for x in v.iter_mut() {
                    *x = x.wrapping_add(1);
                }
                for x in m.iter_mut() {
                    *x += 1;
                }
            }
            5 if len > 0 => {
                let drained: Vec<u32> = v.drain().collect();
                assert_eq!(drained, m, "drain (copy)");
                m.clear();
            }
            6 => assert_eq!(v.as_slice(), &m[..], "as_slice (copy)"),
            _ => {
                v.clear();
                m.clear();
            }
        }
        assert_eq!(v.as_slice(), &m[..], "contents (copy)");
        acc = acc.wrapping_mul(3).wrapping_add(m.len() as u64);
    }
    acc
}

/// A counted element that panics while being dropped when its id is 1. It owns no heap memory, so that the
/// elements a repaired clear leaks are visible in the count alone and are not reported by the leak checker.
pub struct Bomb(u8);

impl Bomb {
    fn new(id: u8) -> Self {
        ALIVE.fetch_add(1, Ordering::SeqCst);
        Bomb(id)
    }
}

impl Drop for Bomb {
    fn drop(&mut self) {
        ALIVE.fetch_sub(1, Ordering::SeqCst);
        if self.0 == 1 {
            panic!("intentional panic inside drop");
        }
    }
}

fn clear_panic() -> u64 {
    // A panic inside drop must leave the vector empty: the second clear is a no-op and drops nothing twice.
    // The length is checked before anything else touches the vector, so the original release fails here on an
    // assertion; its elements, already dropped, are leaked instead of being dropped a second time.
    // The panicking element is the second one; the elements after it are not reached and are leaked by the
    // repaired clear, which resets the length first. The leaked count is the returned value.
    let mut leaked: isize = 0;
    for count in 2..5usize {
        assert_eq!(live(), leaked);
        let mut v: InlineVec<Bomb, 4> = InlineVec::new();
        for i in 0..count {
            v.push(Bomb::new(u8::try_from(i).unwrap()));
        }
        assert_eq!(v.len(), count);
        assert_eq!(live(), leaked + count as isize);
        let first = catch_unwind(AssertUnwindSafe(|| v.clear()));
        assert!(first.is_err(), "the clear must observe the panic");
        if v.len() != 0 {
            let n = v.len();
            std::mem::forget(v);
            panic!("the panicking clear left the length at {}", n);
        }
        assert_eq!(live(), leaked + (count - 2) as isize, "each element is dropped at most once");
        leaked += (count - 2) as isize;
        let second = catch_unwind(AssertUnwindSafe(|| v.clear()));
        assert!(second.is_ok(), "the second clear is a no-op");
        assert_eq!(v.len(), 0);
    }
    assert_eq!(live(), leaked);
    u64::try_from(leaked).unwrap()
}

#[derive(Archive, Deserialize, Serialize, PartialEq, Eq, Debug)]
struct Pair {
    a: u32,
    b: String,
}

#[derive(Archive, Deserialize, Serialize, PartialEq, Eq, Debug)]
enum Choice {
    Nothing,
    One(u8),
    Many(Vec<u32>),
}

/// One round trip through to_bytes and from_bytes: archive, deserialize, compare with the original.
macro_rules! roundtrip {
    ($ty:ty, $value:expr, $tag:expr, $out:expr) => {{
        let value: $ty = $value;
        let bytes = to_bytes::<Error>(&value).unwrap();
        let back: $ty = from_bytes::<$ty, Error>(&bytes[..]).unwrap();
        assert_eq!(&back, &value, "{}", $tag);
        let _ = writeln!($out, "{} {}", $tag, bytes.len());
    }};
}

fn roundtrips() -> u64 {
    let mut out = String::new();
    roundtrip!(Vec<u32>, vec![6u32, 1, 2, 6, 7], "vec-u32", &mut out);
    roundtrip!(Vec<Vec<u8>>, vec![vec![1u8, 2], vec![], vec![255, 0, 7]], "vec-vec-u8", &mut out);
    roundtrip!(String, String::from("rkyv round trip: 字符串"), "string", &mut out);
    roundtrip!(Option<u64>, Some(0x0123_4567_89ab_cdefu64), "option", &mut out);
    roundtrip!(Option<u16>, None::<u16>, "option-none", &mut out);
    roundtrip!((u8, i16, u32, char), (7u8, -3i16, 5u32, 'x'), "tuple", &mut out);
    roundtrip!([u32; 4], [1u32, 2, 3, 4], "array", &mut out);
    roundtrip!(
        Vec<Pair>,
        vec![Pair { a: 1, b: String::from("one") }, Pair { a: 2, b: String::from("two") }],
        "pairs",
        &mut out
    );
    roundtrip!(Choice, Choice::Many(vec![4, 5, 6]), "choice-many", &mut out);
    roundtrip!(Choice, Choice::One(9), "choice-one", &mut out);
    roundtrip!(Choice, Choice::Nothing, "choice-nothing", &mut out);
    roundtrip!(
        Vec<Pair>,
        vec![Pair { a: 0, b: String::new() }, Pair { a: 0, b: String::new() }, Pair { a: 0, b: String::new() }],
        "pairs-repeated",
        &mut out
    );
    roundtrip!(Vec<u128>, vec![0u128, 1, u128::MAX], "vec-u128", &mut out);
    print!("{}", out);
    13
}

fn main() {
    let mut out = String::new();
    for seed in 1..13u64 {
        let a = model(seed * 7919, 400);
        let c = model_copy(seed * 104_729, 400);
        writeln!(out, "{} {}", a, c).unwrap();
    }
    writeln!(out, "{} {} {}", clear_panic(), roundtrips(), live()).unwrap();
    print!("{}", out);
}
