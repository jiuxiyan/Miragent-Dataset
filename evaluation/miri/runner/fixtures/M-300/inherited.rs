#[test] fn repaired_entry_completes(){main();}
#[test] fn writes_documented_offsets_on_distinct_allocations(){for seed in [0u8,7,200]{let mut x=[seed,1,2,3];let before=x;let mut y=[9,8,7,6];unsafe{stuff(&mut x[0],y.as_mut_ptr())};assert_eq!(x,before);assert_eq!(y,[9,42,7,42]);}}
#[test] fn repeated_calls_are_stable(){let mut x=[4,5,6,7];let mut y=[0;4];for _ in 0..5{unsafe{stuff(&mut x[0],y.as_mut_ptr())};assert_eq!(y,[0,42,0,42]);}}
