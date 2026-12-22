#[test]fn repaired_entry_completes(){main();}#[test]fn initialized_pattern_repeats(){for _ in 0..10{main();}}#[test]fn alternatives_are_total(){for x in [0i32,1,-1]{let &(0|_)=&x;assert_eq!(x,x);}}
