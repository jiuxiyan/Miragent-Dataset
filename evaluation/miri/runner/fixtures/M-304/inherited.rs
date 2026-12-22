#[test]fn repaired_entry_completes(){main();}
#[test]fn preserves_valid_pointers(){for initial in [-1,0,42]{let mut x=initial;callee(&mut x);assert_eq!(x,initial);}}
#[test]fn repeated_reads_are_noops(){let mut x=7;for _ in 0..8{callee(&mut x);assert_eq!(x,7);}}
