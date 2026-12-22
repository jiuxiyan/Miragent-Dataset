#[test]fn repaired_entry_completes(){main();}#[test]fn repeated_entries(){for _ in 0..5{main();}}#[test]fn independent_valid_domain(){let x=[7u32,8];let r=unsafe{&*x.as_ptr()};assert_eq!(*r,7);}
