unsafe fn run(initial:i32,y:i32)->i32{let raw=Box::into_raw(Box::new(initial));let boxed=Box::from_raw(raw);let got=test(boxed,&y);assert_eq!(*raw,5);drop(Box::from_raw(raw));got}
#[test] fn repaired_entry_completes(){main();}
#[test] fn writes_box_and_returns_distinct_y(){for pair in [(-1,0),(0,42),(99,i32::MIN)]{assert_eq!(unsafe{run(pair.0,pair.1)},pair.1);}}
#[test] fn calls_use_independent_allocations(){assert_eq!(unsafe{(run(1,7),run(2,9))},(7,9));}
