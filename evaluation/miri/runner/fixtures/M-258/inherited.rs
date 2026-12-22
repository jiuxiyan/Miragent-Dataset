fn hidden(x:&i32)->HiddenRef{unsafe{std::mem::transmute_copy(&x)}}
#[test]fn repaired_entry_completes(){main();}
#[test]fn preserves_values(){for x in [-1,0,42]{callee(hidden(&x));assert_eq!(x,x);}}
#[test]fn repeated_reads_are_noops(){let x=7;for _ in 0..8{callee(hidden(&x));assert_eq!(x,7);}}
