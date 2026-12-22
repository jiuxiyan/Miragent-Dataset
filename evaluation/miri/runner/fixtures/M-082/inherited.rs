#[test]fn repaired_entry_completes(){main();}#[test]fn repaired_entry_repeats(){for _ in 0..5{main();}}#[test]fn independent_ordered_effect(){for _ in 0..4{std::thread::spawn(||()).join().unwrap();}}
