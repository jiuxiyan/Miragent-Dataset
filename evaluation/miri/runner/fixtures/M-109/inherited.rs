#[test] fn repaired_entry_completes(){main();}
#[test] fn preserves_distinct_pointee(){for pair in [(0,1),(-7,9),(i32::MIN,i32::MAX)]{let mut observed=S(pair.1);change_arg(S(pair.0),&mut observed);assert_eq!(observed.0,pair.1);}}
#[test] fn repeated_reads_leave_value(){let mut observed=S(77);for n in -4..5{change_arg(S(n),&mut observed);assert_eq!(observed.0,77);}}
