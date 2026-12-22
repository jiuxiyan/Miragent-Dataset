#[test]fn repaired_entry_completes(){main();}
#[test]fn accepts_witness_42_and_any_distinct_y(){for y in [i32::MIN,-1,0,42,i32::MAX]{callee(S(42),S(y));}}
#[test]fn repeated_calls_complete(){for _ in 0..8{callee(S(42),S(7));}}
