#[test]fn repaired_entry_completes(){main();}#[test]fn aggregate_copy_repeats(){for _ in 0..10{main();}}#[test]fn payload_shape(){assert_eq!(std::mem::size_of::<([u8;1],)>(),1);}
