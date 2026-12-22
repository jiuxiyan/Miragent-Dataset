#[test]fn repaired_entry_completes(){main();}#[test]fn reinitialized_value_repeats(){for _ in 0..10{main();}}#[test]fn ordinary_reinit(){let mut x=0;x=42;assert_eq!(x,42);}
