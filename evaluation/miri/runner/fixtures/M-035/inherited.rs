#[test] fn repaired_entry_completes(){main();}
#[test] fn accepts_none_and_preserves_some(){foo(None);for value in [i32::MIN,-1,0,42,i32::MAX]{let x=value;foo(Some(&x));assert_eq!(x,value);}}
#[test] fn repeated_calls_are_noops(){let x=7;for _ in 0..8{foo(Some(&x));foo(None);assert_eq!(x,7);}}
