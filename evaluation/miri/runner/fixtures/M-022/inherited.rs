#[test] fn repaired_entry_completes(){main();}
#[test] fn writes_both_distinct_targets_and_returns_one(){for pair in [(0,0),(9,8),(u32::MAX,u32::MAX-1)]{let(mut a,mut y)=pair;assert_eq!(foo(&mut a,&mut y),1);assert_eq!((a,y),(1,2));}}
#[test] fn repeated_calls_are_stable(){let(mut a,mut y)=(7,9);for _ in 0..6{assert_eq!(foo(&mut a,&mut y),1);assert_eq!((a,y),(1,2));}}
