#![forbid(unsafe_code)]
// B248 r28 legal control (identical bytes on both arms, must be rc0 on both).
// Confines itself to what is sound in every release: reference owners (no allocation to
// free, no Unique retag on move), map / try_map targets that are Send and Sync, and the
// Send-only / Send+Sync surfaces only where their own constructor bound permits it.
fn main() {
    use reffers::{ARef, ARefs, ARefss};

    let arr = [31u32, 32, 33];

    // --- ARef: single-threaded owner erasure ---
    let whole: ARef<[u32]> = ARef::from(&arr[..]);
    assert_eq!(whole.len(), 3);
    let mid: ARef<u32> = whole.map(|s| &s[1]);
    assert_eq!(*mid, 32);
    let n = 34u32;
    let one: ARef<u32> = ARef::from(&n);
    assert_eq!(*one, 34);
    let tried: Result<ARef<u32>, ()> = ARef::from(&arr[..]).try_map(|s| s.get(9).ok_or(()));
    assert!(tried.is_err());
    let ok: Result<ARef<u32>, ()> = ARef::from(&arr[..]).try_map(|s| s.get(2).ok_or(()));
    assert_eq!(ok.map(|v| *v).unwrap_or(0), 33);

    // --- ARefs: Send-only erasure, target is Send ---
    let s: ARefs<[u32]> = ARefs::from(&arr[..]);
    let s2: ARefs<u32> = s.map(|x| &x[0]);
    assert_eq!(*s2, 31);
    let s_tried: Result<ARefs<u32>, ()> = ARefs::from(&arr[..]).try_map(|x| Ok(&x[1]));
    assert_eq!(s_tried.map(|v| *v).unwrap_or(0), 32);
    let text = String::from("reffers");
    let s_str: ARefs<str> = ARefs::from(&text as &str);
    assert_eq!(&*s_str, "reffers");

    // --- ARefss: Send + Sync erasure, target is Send + Sync ---
    let ss: ARefss<[u32]> = ARefss::from(&arr[..]);
    let ss2: ARefss<u32> = ss.map(|x| &x[2]);
    assert_eq!(*ss2, 33);
    let ss_tried: Result<ARefss<u32>, ()> = ARefss::from(&arr[..]).try_map(|x| Ok(&x[0]));
    assert_eq!(ss_tried.map(|v| *v).unwrap_or(0), 31);

    // --- downgrades: ARefss -> ARefs -> ARef ---
    let down_s: ARefs<u32> = ss2.into_arefs();
    let down_a: ARef<u32> = down_s.into_aref();
    assert_eq!(*down_a, 33);

    // --- cross-thread use that is genuinely sound: target is a plain u32 ---
    let shared: ARefss<u32> = ARefss::from(&arr[..]).map(|x| &x[1]);
    std::thread::scope(|sc| {
        let r = &shared;
        sc.spawn(move || {
            assert_eq!(**r, 32);
        });
        assert_eq!(**&shared, 32);
    });
    let moved: ARefs<u32> = ARefs::from(&arr[..]).map(|x| &x[2]);
    std::thread::scope(|sc| {
        sc.spawn(move || assert_eq!(*moved, 33));
    });

    println!("reffers legal control clean: 8");
}
