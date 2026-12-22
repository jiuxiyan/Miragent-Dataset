#[test] fn repaired_entry_completes(){main();}
#[test] fn zeroes_x_and_preserves_distinct_y(){for pair in [(1,2),(-7,99),(i32::MAX,i32::MIN)]{let(mut x,y)=pair;inner(&mut x,&y);assert_eq!((x,y),(0,pair.1));}}
#[test] fn repeated_calls_do_not_touch_y(){let(mut x,y)=(8,44);for _ in 0..6{x=8;inner(&mut x,&y);assert_eq!((x,y),(0,44));}}
