#[test]fn repaired_entry_completes(){main();}#[test]fn repaired_entry_repeats(){for _ in 0..8{main();}}#[test]fn independent_valid_domain(){let v=[7u16,8];assert_eq!(unsafe{*v.as_ptr().add(1)},8);}
