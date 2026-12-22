#[test] fn repaired_entry_completes(){main();}
#[test] fn stores_fifteen(){for initial in [i32::MIN,-1,0,15,i32::MAX]{let mut x=initial;callee(&mut x);assert_eq!(x,15);}}
#[test] fn repeated_calls_are_idempotent(){let mut x=7;for _ in 0..8{callee(&mut x);assert_eq!(x,15);}}
