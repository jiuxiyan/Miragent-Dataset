#[test]fn repaired_entry_completes(){main();}#[test]fn declared_abi_callable(){let g:extern "C" fn()=f;g();}#[test]fn repeats(){for _ in 0..6{f();}}
