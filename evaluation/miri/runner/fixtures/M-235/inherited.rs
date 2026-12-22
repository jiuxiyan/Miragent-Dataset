#[test]fn repaired_entry_completes(){main();}#[test]fn live_capture_repeats(){for _ in 0..8{main();}}#[test]fn nested_refs(){let x=42;assert_eq!(**&&x,42);}
