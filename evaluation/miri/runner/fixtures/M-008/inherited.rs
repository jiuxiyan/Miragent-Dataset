#[test]fn repaired_entry_completes(){main();}#[test]fn repeated_entries(){for _ in 0..5{main();}}#[test]fn independent_valid_domain(){let x=42i32;let b=Box::new(x);assert_eq!((*b,x),(42,42));}
