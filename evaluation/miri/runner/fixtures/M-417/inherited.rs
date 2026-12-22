#[test]fn repaired_entry_completes(){main();}#[test]fn initialized_pointer_calls(){main();}#[test]fn union_layout(){assert_eq!(std::mem::size_of::<MyUninit>(),std::mem::size_of::<fn()>());}
