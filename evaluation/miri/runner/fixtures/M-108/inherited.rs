#[test]fn repaired_entry_completes(){main();}
#[test]fn accepts_owned_values(){for x in [i32::MIN,-1,0,42,i32::MAX]{change_arg(S(x));}}
#[test]fn repeated_calls_complete(){for _ in 0..8{change_arg(S(7));}}
