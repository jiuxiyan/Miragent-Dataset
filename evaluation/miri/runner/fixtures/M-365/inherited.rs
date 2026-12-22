#[test]fn repaired_entry_completes(){main();}#[test]fn initialized_bytes(){let v:Vec<u8>=(0..10).collect();assert_eq!(v[5],5);}#[test]fn repeatable(){for _ in 0..8{main();}}
