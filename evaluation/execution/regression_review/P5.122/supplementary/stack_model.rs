#![forbid(unsafe_code)]
// Model-based exercise of stack's Vector API: ArrayVec, SmallVec and (as a second reference) Vec against a Vec model,
// with a counting element type so that a leak or a double drop is visible.
use stack::{ArrayVec, SmallVec, Vector};
use std::fmt::Write as _;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::atomic::{AtomicIsize, Ordering};

static ALIVE: AtomicIsize = AtomicIsize::new(0);

#[derive(PartialEq, Eq, Debug)]
struct D(u32);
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

fn items<V: Vector<Item = D>>(v: &V) -> Vec<u32> {
    v.as_slice().iter().map(|d| d.0).collect()
}

fn model<V>(seed: u64, steps: usize, tag: &str) -> u64
where
    V: Vector<Item = D> + Clone + std::fmt::Debug + IntoIterator<Item = D> + FromIterator<D> + Extend<D> + std::ops::Deref<Target = [D]> + std::ops::DerefMut,
{
    assert_eq!(ALIVE.load(Ordering::SeqCst), 0);
    let mut r = Rng(seed | 1);
    let mut v = V::new();
    let mut m: Vec<u32> = Vec::new();
    let mut acc = 0u64;
    for _ in 0..steps {
        let len = m.len();
        match r.below(15) {
            0 if len < v.capacity() => {
                let x = r.next() as u32;
                v.push(D::new(x));
                m.push(x);
            }
            1 if len > 0 => assert_eq!(v.pop().unwrap().0, m.pop().unwrap(), "{} pop", tag),
            2 if len < v.capacity() => {
                let i = r.below(len as u64 + 1) as usize;
                let x = r.next() as u32;
                v.insert(i, D::new(x));
                m.insert(i, x);
            }
            3 if len > 0 => {
                let i = r.below(len as u64) as usize;
                assert_eq!(v.remove(i).0, m.remove(i), "{} remove", tag);
            }
            4 if len > 0 => {
                let i = r.below(len as u64) as usize;
                assert_eq!(v.swap_remove(i).0, m.swap_remove(i), "{} swap_remove", tag);
            }
            5 if len > 0 => {
                let n = r.below(len as u64) as usize;
                v.truncate(n);
                m.truncate(n);
            }
            6 if len > 0 => {
                let mask: Vec<bool> = (0..len).map(|_| r.below(2) == 0).collect();
                let mut k = 0;
                v.retain(|_| {
                    let keep = mask[k];
                    k += 1;
                    keep
                });
                let mut kept = Vec::new();
                for (keep, x) in mask.into_iter().zip(m.drain(..)) {
                    if keep {
                        kept.push(x);
                    }
                }
                m = kept;
            }
            7 => {
                assert_eq!(items(&v), m, "{} as_slice", tag);
                // ArrayVec and Vec format as the plain list; SmallVec wraps it (checked in `small`).
                if tag != "small" {
                    let text = format!("{:?}", v);
                    let model = format!("[{}]", m.iter().map(|x| format!("D({})", x)).collect::<Vec<_>>().join(", "));
                    assert_eq!(text, model, "{} Debug", tag);
                }
                let got: Vec<u32> = v.iter().map(|d| d.0).collect();
                assert_eq!(got, m, "{} iter", tag);
                let got: Vec<u32> = v.iter().rev().map(|d| d.0).collect();
                let mut back = m.clone();
                back.reverse();
                assert_eq!(got, back, "{} iter rev", tag);
                for (i, x) in m.iter().enumerate() {
                    assert_eq!(v[i].0, *x, "{} index", tag);
                    assert_eq!(v[..i].len(), i, "{} range index", tag);
                }
                for d in v.iter_mut() {
                    d.0 = d.0.wrapping_add(1);
                }
                for x in m.iter_mut() {
                    *x += 1;
                }
            }
            8 => {
                v.clear();
                m.clear();
            }
            9 if len + 3 <= v.capacity() => {
                let n = r.below(4) as usize;
                let xs: Vec<u32> = (0..n).map(|_| r.next() as u32).collect();
                v.extend(xs.iter().map(|x| D::new(*x)));
                m.extend_from_slice(&xs);
            }
            10 => {
                let moved: Vec<D> = v.into_iter().collect();
                assert_eq!(moved.len(), m.len(), "{} into_iter", tag);
                v = moved.into_iter().collect();
                assert_eq!(items(&v), m, "{} from_iter", tag);
            }
            11 => {
                let c = v.clone();
                assert_eq!(items(&c), m, "{} clone", tag);
                assert_eq!(ALIVE.load(Ordering::SeqCst) as usize, 2 * m.len(), "{} clone counted", tag);
                drop(c);
            }
            12 if len < v.capacity() => {
                let x = r.next() as u32;
                assert!(v.push_cap(D::new(x)).is_ok(), "{} push_cap", tag);
                m.push(x);
            }
            13 => {
                let x = r.next() as u32;
                let ret = v.push_cap(D::new(x));
                if len < v.capacity() {
                    assert!(ret.is_ok(), "{} push_cap room", tag);
                    m.push(x);
                } else {
                    assert_eq!(ret.err().map(|d| d.0), Some(x), "{} push_cap full", tag);
                }
            }
            _ => {
                // insert_cap: beyond the capacity the value comes back, a full vector loses its last
                // element, an index inside the length is inserted, and an index between the length and
                // the capacity is rejected by the bound of insert.
                let x = r.next() as u32;
                let cap = v.capacity();
                let i = r.below(cap as u64 + 1) as usize;
                if i >= cap {
                    assert_eq!(v.insert_cap(i, D::new(x)).map(|d| d.0), Some(x), "{} insert_cap beyond", tag);
                } else if len == cap {
                    assert_eq!(v.insert_cap(i, D::new(x)).map(|d| d.0), m.pop(), "{} insert_cap full", tag);
                    m.insert(i, x);
                } else if i <= len {
                    assert!(v.insert_cap(i, D::new(x)).is_none(), "{} insert_cap room", tag);
                    m.insert(i, x);
                } else {
                    assert!(catch_unwind(AssertUnwindSafe(|| { v.insert_cap(i, D::new(x)); })).is_err(), "{} insert_cap gap", tag);
                }
            }
        }
        assert_eq!(v.len(), m.len(), "{} len", tag);
        assert_eq!(v.is_empty(), m.is_empty(), "{} is_empty", tag);
        assert_eq!(items(&v), m, "{} contents", tag);
        assert_eq!(ALIVE.load(Ordering::SeqCst) as usize, m.len(), "{} live elements", tag);
        acc = acc.wrapping_mul(3).wrapping_add(m.len() as u64);
    }
    drop(v);
    assert_eq!(ALIVE.load(Ordering::SeqCst), 0, "{} drop", tag);
    m.iter().fold(acc, |a, x| a.wrapping_mul(5).wrapping_add(u64::from(*x)))
}

fn rejection() -> u64 {
    // The out-of-bounds insertion of the original target is rejected and leaves the vector intact.
    let mut v: ArrayVec<[u32; 4]> = ArrayVec::from([10u32, 20, 30, 40]);
    assert!(catch_unwind(AssertUnwindSafe(|| { v.insert(8, 99); })).is_err());
    assert_eq!(&v[..], &[10, 20, 30, 40]);
    assert!(catch_unwind(AssertUnwindSafe(|| { v.insert(5, 99); })).is_err());
    assert_eq!(v.len(), 4);
    assert_eq!(v.pop(), Some(40));
    v.insert(3, 44);
    assert_eq!(&v[..], &[10, 20, 30, 44]);
    assert!(catch_unwind(AssertUnwindSafe(|| { v.insert(5, 99); })).is_err());
    drop(v);
    let full: ArrayVec<[u32; 3]> = (1..=3u32).collect();
    assert_eq!(full.into_inner().ok(), Some([1, 2, 3]));
    let part: ArrayVec<[u32; 3]> = (1..=2u32).collect();
    let back = part.into_inner().err().unwrap();
    assert_eq!(&back[..], &[1, 2]);
    let mut z = ArrayVec::<[(); 4]>::new();
    for _ in 0..4 {
        z.push(());
    }
    assert_eq!(z.pop(), Some(()));
    assert_eq!(z.len(), 3);
    z.truncate(1);
    assert_eq!(z.len(), 1);
    0
}

fn unwinding() -> u64 {
    // Elements of a vector that is dropped while a panic unwinds are dropped exactly once.
    for count in 1..6 {
        let result = catch_unwind(AssertUnwindSafe(|| {
            let mut v = ArrayVec::<[D; 8]>::new();
            for i in 0..count {
                v.push(D::new(i));
            }
            assert_eq!(ALIVE.load(Ordering::SeqCst), count as isize);
            panic!("unwind");
        }));
        assert!(result.is_err());
        assert_eq!(ALIVE.load(Ordering::SeqCst), 0, "drop during unwind");
    }
    let mut s = SmallVec::<[D; 4]>::new();
    for i in 0..10 {
        s.push(D::new(i));
    }
    assert!(s.is_spilled());
    assert_eq!(ALIVE.load(Ordering::SeqCst), 10);
    assert!(catch_unwind(AssertUnwindSafe(|| { s.insert(20, D::new(99)); })).is_err());
    assert_eq!(s.len(), 10);
    drop(s);
    assert_eq!(ALIVE.load(Ordering::SeqCst), 0);
    0
}

fn small() -> u64 {
    let mut s = SmallVec::<[u32; 4]>::new();
    assert!(!s.is_spilled());
    for i in 0..4u32 {
        s.push(i);
    }
    assert!(!s.is_spilled());
    s.push(4);
    assert!(s.is_spilled());
    assert_eq!(&s[..], &[0, 1, 2, 3, 4]);
    s.spill();
    assert!(s.is_spilled());
    for i in 5..40u32 {
        s.push(i);
    }
    let expect: Vec<u32> = (0..40).collect();
    assert_eq!(&s[..], &expect[..]);
    assert_eq!(s.pop(), Some(39));
    assert_eq!(s.remove(0), 0);
    assert_eq!(&s[..], &expect[1..39]);
    let mut t = SmallVec::<[u32; 4]>::new();
    t.extend([5u32, 6, 7]);
    assert_eq!(&t[..], &[5, 6, 7]);
    assert_eq!(t.clone().len(), 3);
    assert_eq!(format!("{:?}", t), "SmallVec { is_spilled: false, capacity: 4, data: [5, 6, 7] }");
    t.reserve(10);
    assert!(t.is_spilled());
    let moved: Vec<u32> = s.into_iter().collect();
    assert_eq!(moved, expect[1..39].to_vec());
    let u: SmallVec<[u32; 4]> = vec![9u32, 8, 7].into_iter().collect();
    assert!(u.is_spilled() || u.len() == 3);
    assert_eq!(&u[..], &[9, 8, 7]);
    7
}

fn main() {
    let mut out = String::new();
    for seed in 1..16u64 {
        let a = model::<ArrayVec<[D; 8]>>(seed * 7919, 500, "array");
        let b = model::<SmallVec<[D; 4]>>(seed * 104_729, 500, "small");
        let c = model::<Vec<D>>(seed * 1_047_293, 500, "vec");
        writeln!(out, "{} {} {} {} {}", a, b, c, rejection(), unwinding()).unwrap();
    }
    writeln!(out, "{} {}", small(), ALIVE.load(Ordering::SeqCst)).unwrap();
    print!("{}", out);
}
