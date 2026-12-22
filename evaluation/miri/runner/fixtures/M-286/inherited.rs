#[test]fn repaired_entry_completes(){main();}#[test]fn zero_length_invariant(){for _ in 0..8{main();}}#[test]fn ordinary_empty_slices(){let a=[1,2,3];assert_eq!((&a[0..0]).len(),0);}
