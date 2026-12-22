#[test]fn repaired_entry_completes(){main();}#[test]fn repaired_entry_repeats(){for _ in 0..5{main();}}#[test]fn independent_ordered_effect(){let mut b=Box::new(0usize);*b=2;assert_eq!(*b,2);}
