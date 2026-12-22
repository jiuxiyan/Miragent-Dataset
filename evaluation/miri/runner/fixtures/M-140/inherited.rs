#[test]fn repaired_entry_completes(){main();}#[test]fn direct_calls_complete(){for _ in 0..8{f();}}#[test]fn function_pointer_calls_complete(){let p:fn()=f;for _ in 0..8{p();}}
