#[test] fn repaired_entry_completes(){main();}
#[test] fn selects_second_and_preserves_tuple(){for pair in [(0,1),(-7,9),(i32::MIN,i32::MAX)]{let mut value=pair;assert_eq!(*foo(&mut value),pair.1);assert_eq!(value,pair);}}
#[test] fn repeated_borrows_are_stable(){let mut value=(4,5);for _ in 0..8{assert_eq!(*foo(&mut value),5);assert_eq!(value,(4,5));}}
