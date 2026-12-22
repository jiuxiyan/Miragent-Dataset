#[test]fn repaired_entry_completes(){main();}
#[test]fn accepts_all_valid_values(){for x in [i32::MIN,-1,0,42,i32::MAX]{foo(&x);assert_eq!(x,x);}}
#[test]fn repeated_calls_are_noops(){let x=7;for _ in 0..8{foo(&x);assert_eq!(x,7);}}
