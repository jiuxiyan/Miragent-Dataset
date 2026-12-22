#[test]fn repaired_entry_completes(){main();}#[test]fn layout_and_fields(){assert_eq!(std::mem::size_of::<S>(),4);let s=S(7,900);assert_eq!((s.0,s.1),(7,900));}#[test]fn zero_fields(){main();}
