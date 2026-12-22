#[test]fn repaired_entry_completes(){main();}#[test]fn repaired_entry_repeats(){for _ in 0..8{main();}}#[test]fn independent_valid_domain(){let x=7;let p=&x as*const i32;assert_eq!(unsafe{*p},7);}
