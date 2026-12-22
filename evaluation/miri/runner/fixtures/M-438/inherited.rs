#[test]fn repaired_entry_completes(){main();}#[test]fn unit_is_zst(){assert_eq!(std::mem::size_of::<()>(),0);assert_eq!(std::mem::align_of::<()>(),1);}#[test]fn repeats(){for _ in 0..10{main();}}
