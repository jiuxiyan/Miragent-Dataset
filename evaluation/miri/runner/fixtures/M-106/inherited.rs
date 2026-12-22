#[test] fn repaired_entry_completes(){main();}
#[test] fn returns_every_input_unchanged(){for value in [i32::MIN,-1,0,42,i32::MAX]{assert_eq!(callee(S(value)).0,value);}}
#[test] fn calls_are_independent(){assert_eq!((callee(S(7)).0,callee(S(9)).0),(7,9));}
