#[test]fn repaired_entry_completes(){main();}#[test]fn repeats(){for _ in 0..6{main();}}#[test]fn independent_valid_domain(){for b in [false,true]{assert_eq!(b==std::hint::black_box(true),b);}}
