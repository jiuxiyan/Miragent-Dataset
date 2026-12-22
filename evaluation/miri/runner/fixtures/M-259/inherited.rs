#[test]fn repaired_entry_completes(){main();}
#[test]fn distinct_live_pointers_are_preserved(){for pair in [(1u8,2u8),(7,9),(254,255)]{let(a,b)=pair;unsafe{deref(&a,&b);}assert_eq!((a,b),pair);}}
#[test]fn repeated_distinct_calls_are_noops(){let(a,b)=(3u8,4u8);for _ in 0..8{unsafe{deref(&a,&b);}assert_eq!((a,b),(3,4));}}
