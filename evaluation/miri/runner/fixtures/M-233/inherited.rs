#[test]fn repaired_entry_completes(){main();}#[test]fn repeats(){for _ in 0..6{main();}}#[test]fn independent_valid_domain(){let x=7i32;let a=[&x as*const i32];let b=a;assert_eq!(unsafe{*b[0]},7);}
