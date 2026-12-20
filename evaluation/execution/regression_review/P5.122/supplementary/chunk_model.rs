#![forbid(unsafe_code)]
// Model-based exercise of sized-chunks' public API: Chunk, InlineArray and SparseChunk against Vec models.
use sized_chunks::{Chunk, InlineArray, SparseChunk};
use std::fmt::Write as _;
use std::iter::FromIterator;
use typenum::{U16, U64, U8};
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

fn same(a: &[u32], b: &[u32], what: &str) {
    if a != b {
        panic!("{}: chunk {:?} vs model {:?}", what, a, b);
    }
}

fn views(c: &Chunk<u32, U8>, m: &[u32]) -> u64 {
    same(c.as_slice(), m, "as_slice");
    same(&c[..], m, "index full range");
    for (i, v) in m.iter().enumerate() {
        assert_eq!(c[i], *v, "index {}", i);
    }
    let iter: Vec<u32> = c.iter().copied().collect();
    let rev: Vec<u32> = c.iter().rev().copied().collect();
    let mut back: Vec<u32> = m.to_vec();
    back.reverse();
    same(&iter, m, "iter");
    same(&rev, &back, "iter rev");
    let clone = c.clone();
    same(clone.as_slice(), m, "clone");
    assert_eq!(c.len(), m.len(), "len");
    assert_eq!(c.is_empty(), m.is_empty(), "is_empty");
    assert_eq!(c.is_full(), m.len() == 8, "is_full");
    let mut text = String::new();
    write!(text, "{:?}", c).unwrap();
    let mut model = String::from("Chunk");
    write!(model, "{:?}", m).unwrap();
    assert_eq!(text, model, "Debug");
    let mut sum = 0u64;
    for v in m {
        sum = sum.wrapping_mul(31).wrapping_add(u64::from(*v) ^ 0x9e37);
    }
    sum
}

fn chunk_model(seed: u64, steps: usize) -> u64 {
    let mut r = Rng(seed | 1);
    let mut c = Chunk::<u32, U8>::new();
    let mut m: Vec<u32> = Vec::new();
    let mut acc = 0u64;
    for _ in 0..steps {
        let len = m.len();
        match r.below(16) {
            0 if len < 8 => {
                let v = r.next() as u32;
                c.push_back(v);
                m.push(v);
            }
            1 if len < 8 => {
                let v = r.next() as u32;
                c.push_front(v);
                m.insert(0, v);
            }
            2 if len > 0 => assert_eq!(c.pop_front(), m.remove(0), "pop_front"),
            3 if len > 0 => assert_eq!(c.pop_back(), m.pop().unwrap(), "pop_back"),
            4 if len < 8 => {
                let i = r.below(len as u64 + 1) as usize;
                let v = r.next() as u32;
                c.insert(i, v);
                m.insert(i, v);
            }
            5 if len > 0 => {
                let i = r.below(len as u64) as usize;
                assert_eq!(c.remove(i), m.remove(i), "remove");
            }
            6 if len > 0 => {
                let i = r.below(len as u64) as usize;
                let v = r.next() as u32;
                assert_eq!(c.set(i, v), m[i], "set");
                m[i] = v;
            }
            7 if len > 0 => {
                let i = r.below(len as u64) as usize;
                c.drop_left(i);
                m.drain(..i);
            }
            8 if len > 0 => {
                let i = r.below(len as u64) as usize;
                c.drop_right(i);
                m.truncate(i);
            }
            9 if len > 1 => {
                let i = r.below(len as u64 - 1) as usize + 1;
                let mut right = c.split_off(i);
                let tail: Vec<u32> = m.split_off(i);
                same(&right, &tail, "split_off");
                c.append(&mut right);
                m.extend_from_slice(&tail);
                same(&right, &[], "append leaves the other chunk empty");
                assert!(right.is_empty());
            }
            10 if len < 8 => {
                let n = r.below((8 - len) as u64 + 1) as usize;
                let values: Vec<u32> = (0..n).map(|_| r.next() as u32).collect();
                let i = r.below(len as u64 + 1) as usize;
                c.insert_from(i, values.iter().copied());
                m.splice(i..i, values.iter().copied());
            }
            11 if len < 8 => {
                let mut other = Chunk::<u32, U8>::from_iter((0..5).map(|_| r.next() as u32));
                let mut om: Vec<u32> = other.iter().copied().collect();
                let n = (r.below(6) as usize).min(8 - len);
                if r.below(2) == 0 {
                    c.drain_from_front(&mut other, n);
                    let head: Vec<u32> = om.drain(..n).collect();
                    m.extend_from_slice(&head);
                } else {
                    c.drain_from_back(&mut other, n);
                    let tail: Vec<u32> = om.split_off(om.len() - n);
                    let mut next = tail;
                    next.extend_from_slice(&m);
                    m = next;
                }
                same(&other, &om, "drain_from_* leaves the source");
            }
            12 if len > 0 => {
                let n = r.below(len as u64 + 1) as usize;
                if r.below(2) == 0 {
                    let front = Chunk::from_front(&mut c, n);
                    let head: Vec<u32> = m.drain(..n).collect();
                    same(&front, &head, "from_front");
                } else {
                    let back = Chunk::from_back(&mut c, n);
                    let tail: Vec<u32> = m.split_off(m.len() - n);
                    same(&back, &tail, "from_back");
                }
            }
            13 => {
                let n = r.below(4) as usize;
                let mut src = (0..10).map(|_| r.next() as u32);
                let taken = Chunk::<u32, U8>::collect_from(&mut src, n);
                assert_eq!(taken.len(), n, "collect_from");
                for v in taken {
                    acc = acc.wrapping_add(u64::from(v));
                }
            }
            14 if len > 0 => {
                let drained: Vec<u32> = c.drain().collect();
                same(&drained, &m, "drain");
                m.clear();
                assert!(c.is_empty());
            }
            _ => {
                c.clear();
                m.clear();
            }
        }
        views(&c, &m);
    }
    // Ordered insertion and mutable access.
    let mut sorted = Chunk::<u32, U8>::new();
    let mut sm: Vec<u32> = Vec::new();
    for _ in 0..8 {
        let v = r.below(16) as u32;
        sorted.insert_ordered(v);
        let pos = sm.iter().position(|x| *x >= v).unwrap_or(sm.len());
        sm.insert(pos, v);
    }
    same(&sorted, &sm, "insert_ordered");
    for x in sorted.as_mut_slice().iter_mut() {
        *x = x.wrapping_add(1);
    }
    for x in sm.iter_mut() {
        *x += 1;
    }
    same(&sorted, &sm, "as_mut_slice");
    for v in sorted {
        acc = acc.wrapping_mul(7).wrapping_add(u64::from(v));
    }
    let unit = Chunk::<u32, U8>::unit(7);
    let pair = Chunk::<u32, U8>::pair(1, 2);
    assert_eq!(&unit[..], &[7]);
    assert_eq!(&pair[..], &[1, 2]);
    let drained = Chunk::<u32, U8>::drain_from(&mut pair.clone());
    assert_eq!(&drained[..], &[1, 2]);
    acc
}

fn wide_model() -> u64 {
    // Capacity 64: fill from both ends so that push_back and push_front both copy.
    let mut c = Chunk::<u32, U64>::new();
    let mut m: Vec<u32> = Vec::new();
    for i in 0..40u32 {
        c.push_back(i);
        m.push(i);
    }
    for _ in 0..30 {
        assert_eq!(c.pop_front(), m.remove(0));
    }
    for i in 100..130u32 {
        c.push_front(i);
        m.insert(0, i);
    }
    same(&c, &m, "push_front after pops");
    for _ in 0..30 {
        assert_eq!(c.pop_back(), m.pop().unwrap());
    }
    for i in 200..230u32 {
        c.push_back(i);
        m.push(i);
    }
    same(&c, &m, "push_back after pops from the back");
    for _ in 0..200 {
        let i = m.len() / 2;
        assert_eq!(c.remove(i), m.remove(i));
        if !m.is_empty() {
            let first = m[0];
            c.insert(0, first);
            m.insert(0, first);
        }
        same(&c, &m, "wide remove/insert");
    }
    while !m.is_empty() {
        assert_eq!(c.remove(0), m.remove(0));
    }
    let mut z = Chunk::<(), U8>::new();
    for _ in 0..4 {
        z.push_back(());
        z.push_front(());
        let () = z.pop_front();
    }
    assert_eq!(z.len(), 4);
    for _ in 0..4 {
        z.push_front(());
    }
    assert_eq!(z.len(), 8);
    assert!(z.is_full());
    z.clear();
    assert!(z.is_empty());
    same(&c, &m, "wide");
    m.iter().fold(0u64, |acc, v| acc.wrapping_mul(31).wrapping_add(u64::from(*v)))
}

fn drop_model() -> u64 {
    // A counting element type: no element may be leaked or dropped twice by any operation.
    assert_eq!(ALIVE.load(Ordering::SeqCst), 0);
    let mut r = Rng(0x51ed);
    let mut c = Chunk::<D, U8>::new();
    let mut m: Vec<u32> = Vec::new();
    for _ in 0..400 {
        let len = m.len();
        match r.below(10) {
            0 if len < 8 => {
                let v = r.next() as u32;
                c.push_back(D::new(v));
                m.push(v);
            }
            1 if len < 8 => {
                let v = r.next() as u32;
                c.push_front(D::new(v));
                m.insert(0, v);
            }
            2 if len > 0 => assert_eq!(c.pop_front().0, m.remove(0)),
            3 if len > 0 => assert_eq!(c.pop_back().0, m.pop().unwrap()),
            4 if len < 8 => {
                let i = r.below(len as u64 + 1) as usize;
                let v = r.next() as u32;
                c.insert(i, D::new(v));
                m.insert(i, v);
            }
            5 if len > 0 => {
                let i = r.below(len as u64) as usize;
                assert_eq!(c.remove(i).0, m.remove(i));
            }
            6 if len > 1 => {
                let i = r.below(len as u64 - 1) as usize + 1;
                let right = c.split_off(i);
                let tail: Vec<u32> = m.split_off(i);
                let got: Vec<u32> = right.iter().map(|d| d.0).collect();
                assert_eq!(got, tail);
                drop(right);
            }
            7 if len < 8 => {
                let n = r.below((8 - len) as u64 + 1) as usize;
                let values: Vec<u32> = (0..n).map(|_| r.next() as u32).collect();
                let i = r.below(len as u64 + 1) as usize;
                c.insert_from(i, values.iter().map(|v| D::new(*v)));
                m.splice(i..i, values.iter().copied());
            }
            8 if len > 0 => {
                let i = r.below(len as u64) as usize;
                c.drop_left(i);
                m.drain(..i);
            }
            _ => {
                let kept = c.clone();
                let got: Vec<u32> = kept.iter().map(|d| d.0).collect();
                assert_eq!(got, m);
                drop(kept);
                assert_eq!(ALIVE.load(Ordering::SeqCst) as usize, m.len(), "clone dropped exactly its own elements");
            }
        }
        assert_eq!(ALIVE.load(Ordering::SeqCst) as usize, m.len(), "live elements");
        let got: Vec<u32> = c.iter().map(|d| d.0).collect();
        assert_eq!(got, m);
    }
    c.clear();
    assert_eq!(ALIVE.load(Ordering::SeqCst), 0, "clear drops everything");
    m.iter().fold(0u64, |a, v| a.wrapping_mul(3).wrapping_add(u64::from(*v)))
}

fn inline_model(seed: u64) -> u64 {
    fn run<A, T>(seed: u64, to: fn(A) -> u64, from: fn(u64) -> A) -> u64
    where
        A: Copy + PartialEq + std::fmt::Debug,
    {
        let cap = InlineArray::<A, T>::CAPACITY;
        assert!(cap > 1, "capacity {}", cap);
        let mut r = Rng(seed | 1);
        let mut a = InlineArray::<A, T>::new();
        let mut m: Vec<u64> = Vec::new();
        for _ in 0..600 {
            let len = m.len();
            match r.below(5) {
                0 if len < cap => {
                    let v = r.next() & 0xff;
                    a.push(from(v));
                    m.push(v);
                }
                1 if len > 0 => assert_eq!(to(a.pop().unwrap()), m.pop().unwrap()),
                2 if len < cap => {
                    let i = r.below(len as u64 + 1) as usize;
                    let v = r.next() & 0xff;
                    a.insert(i, from(v));
                    m.insert(i, v);
                }
                3 if len > 0 => {
                    let i = r.below(len as u64) as usize;
                    assert_eq!(to(a.remove(i).unwrap()), m.remove(i));
                }
                _ => {
                    a.clear();
                    m.clear();
                }
            }
            assert_eq!(a.len(), m.len());
            assert_eq!(a.is_empty(), m.is_empty());
            assert_eq!(a.is_full(), m.len() == cap);
            let got: Vec<u64> = a.iter().map(|x| to(*x)).collect();
            assert_eq!(got, m, "{}", std::any::type_name::<A>());
        }
        m.iter().fold(0u64, |acc, v| acc.wrapping_mul(5).wrapping_add(*v))
    }
    let mut acc = 0u64;
    acc ^= run::<u32, [u8; 40]>(seed, |x| u64::from(x), |v| v as u32);
    acc ^= run::<u16, u128>(seed.wrapping_add(3), |x| u64::from(x), |v| v as u16);
    acc ^= run::<u64, [u32; 8]>(seed.wrapping_add(5), |x| x, |v| v);
    acc ^= run::<u8, [u8; 24]>(seed.wrapping_add(9), |x| u64::from(x), |v| v as u8);
    acc ^= run::<u128, [u64; 6]>(seed.wrapping_add(11), |x| x as u64, |v| u128::from(v));
    acc ^= run::<usize, [usize; 4]>(seed.wrapping_add(13), |x| x as u64, |v| v as usize);
    // A one-element array (the original release cannot evaluate the capacity of a zero-sized element type).
    let mut one = InlineArray::<u64, [u8; 16]>::new();
    assert_eq!(InlineArray::<u64, [u8; 16]>::CAPACITY, 1);
    one.push(4);
    assert!(one.is_full());
    assert_eq!(one.pop(), Some(4));
    acc
}

fn sparse_model(seed: u64) -> u64 {
    let mut r = Rng(seed | 1);
    let mut s = SparseChunk::<u32, U16>::new();
    let mut m: Vec<Option<u32>> = vec![None; 16];
    for _ in 0..500 {
        let i = r.below(16) as usize;
        match r.below(5) {
            0 => {
                let v = r.next() as u32;
                assert_eq!(s.insert(i, v), m[i].replace(v));
            }
            1 => assert_eq!(s.remove(i), m[i].take()),
            2 => {
                assert_eq!(s.get(i), m[i].as_ref());
                if let Some(x) = m[i] {
                    assert_eq!(s.get(i), Some(&x));
                }
            }
            3 => match r.below(3) {
                0 => {
                    let _ = s.pop();
                    if let Some(p) = (0..16).find(|k| m[*k].is_some()) {
                        m[p] = None;
                    }
                }
                _ => {
                    let old = std::mem::replace(&mut s, SparseChunk::new());
                    let all: Vec<u32> = old.drain().collect();
                    let want: Vec<u32> = m.iter().flatten().copied().collect();
                    assert_eq!(all, want, "drain");
                    for x in m.iter_mut() {
                        *x = None;
                    }
                }
            },
            _ => {
                let got: Vec<(usize, u32)> = s.entries().map(|(k, v)| (k, *v)).collect();
                let want: Vec<(usize, u32)> = m.iter().enumerate().filter_map(|(k, v)| v.map(|v| (k, v))).collect();
                assert_eq!(got, want);
                let indices: Vec<usize> = s.indices().collect();
                assert_eq!(indices, want.iter().map(|(k, _)| *k).collect::<Vec<_>>());
                assert_eq!(s.len(), want.len() as u32 as usize);
                for v in s.iter_mut() {
                    *v = v.wrapping_add(1);
                }
                for x in m.iter_mut().flatten() {
                    *x += 1;
                }
            }
        }
    }
    s.iter().fold(0u64, |acc, v| acc.wrapping_mul(11).wrapping_add(u64::from(*v)))
}

fn main() {
    let mut out = String::new();
    for seed in 1..12u64 {
        let a = chunk_model(seed * 0x9e37_79b9, 700);
        let b = drop_model();
        let d = inline_model(seed * 7919);
        let e = sparse_model(seed * 104_729);
        writeln!(out, "{} {} {} {}", a, b, d, e).unwrap();
    }
    writeln!(out, "{} {}", wide_model(), ALIVE.load(Ordering::SeqCst)).unwrap();
    print!("{}", out);
}
