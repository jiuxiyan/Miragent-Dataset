#[test] fn repaired_entry_completes(){main();}
#[test] fn tuple_contains_second_field(){for pair in [(0,1),(-7,9),(i32::MIN,i32::MAX)]{let mut value=pair;let(r,)=foo(&mut value);assert_eq!(*r,pair.1);assert_eq!(value,pair);}}
#[test] fn repeated_borrows_are_stable(){let mut value=(4,5);for _ in 0..8{let(r,)=foo(&mut value);assert_eq!(*r,5);}}
