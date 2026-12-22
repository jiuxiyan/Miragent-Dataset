#[test]fn repaired_entry_completes(){main();}#[test]fn repaired_entry_repeats(){for _ in 0..8{main();}}#[test]fn independent_valid_domain(){let x=9i32;let q=&x as*const i32;unsafe{deref_meta(&q)};}
