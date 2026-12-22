#[test] fn repaired_entry_completes(){main();}
#[test] fn returns_some_second_field(){for pair in [(0,1),(-7,9),(i32::MIN,i32::MAX)]{let mut value=pair;assert_eq!(foo(&mut value).copied(),Some(pair.1));assert_eq!(value,pair);}}
#[test] fn never_returns_none_on_valid_input(){let mut value=(4,5);for _ in 0..8{assert_eq!(foo(&mut value),Some(&5));}}
