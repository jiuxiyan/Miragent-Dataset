#[test] fn repaired_entry_completes(){main();}
#[test] fn accepts_and_preserves_pairs(){for pair in [(-1,0),(0,42),(i32::MAX,i32::MIN)]{let(a,b)=pair;foo((&a,&b));assert_eq!((a,b),pair);}}
#[test] fn repeated_valid_calls_are_noops(){let(a,b)=(7,9);for _ in 0..8{foo((&a,&b));assert_eq!((a,b),(7,9));}}
