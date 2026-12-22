#[test]fn repaired_entry_completes(){main();}#[test]fn valid_variant(){let e=E::V1;assert!(matches!(e,E::V1));}#[test]fn layout(){assert_eq!(std::mem::size_of::<E>(),4);}
