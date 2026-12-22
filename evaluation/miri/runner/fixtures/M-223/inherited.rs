#[test]fn repaired_entry_completes(){main();}#[test]fn layout_is_four(){assert_eq!(std::mem::size_of::<E>(),4);}#[test]fn valid_variant_matches(){let x=E::V0;assert!(matches!(x,E::V0));}
