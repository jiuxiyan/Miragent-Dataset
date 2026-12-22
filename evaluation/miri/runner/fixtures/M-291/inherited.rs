#[test] fn repaired_entry_completes(){main();}
#[test] fn preserves_distinct_inputs(){for pair in [(-1,0),(0,42),(i32::MAX,i32::MIN)]{let(mut x,mut y)=pair;inner(&mut x,&mut y);assert_eq!((x,y),pair);}}
#[test] fn repeated_calls_are_side_effect_free(){let(mut x,mut y)=(7,9);for _ in 0..8{inner(&mut x,&mut y);assert_eq!((x,y),(7,9));}}
