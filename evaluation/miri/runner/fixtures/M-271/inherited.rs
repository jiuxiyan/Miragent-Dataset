#[test]fn repaired_entry_completes(){main();}
#[test]fn preserves_valid_mut_refs(){for initial in [i32::MIN,-1,0,42,i32::MAX]{let mut x=initial;foo(&mut x);assert_eq!(x,initial);}}
#[test]fn repeated_calls_are_noops(){let mut x=7;for _ in 0..8{foo(&mut x);assert_eq!(x,7);}}
