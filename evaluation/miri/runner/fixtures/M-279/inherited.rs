#[test] fn repaired_entry_completes(){main();}
#[test] fn preserves_valid_pointees(){for initial in [i32::MIN,-1,0,42,i32::MAX]{let mut x=initial;callee(&mut x);assert_eq!(x,initial);}}
#[test] fn repeated_reads_are_side_effect_free(){let mut x=77;for _ in 0..8{callee(&mut x);assert_eq!(x,77);}}
