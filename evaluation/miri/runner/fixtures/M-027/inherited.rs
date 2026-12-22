#[test]fn repaired_entry_completes(){main();}
#[test]fn zeroes_distinct_x(){for pair in [(-1,0),(0,42),(i32::MAX,i32::MIN)]{let(mut x,y)=pair;inner(&mut x,&y);assert_eq!((x,y),(0,pair.1));}}
#[test]fn repeated_calls_preserve_y(){let(mut x,y)=(7,9);for _ in 0..8{x=7;inner(&mut x,&y);assert_eq!((x,y),(0,9));}}
