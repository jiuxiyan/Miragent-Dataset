#[test] fn repaired_entry_completes(){main();}
#[test] fn stores_thirty_one(){for initial in [i32::MIN,-1,0,31,i32::MAX]{let mut x=initial;foo(&mut x);assert_eq!(x,31);}}
#[test] fn repeated_calls_are_idempotent(){let mut x=7;for _ in 0..8{foo(&mut x);assert_eq!(x,31);}}
