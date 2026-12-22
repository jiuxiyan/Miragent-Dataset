#[test] fn repaired_entry_completes(){main();}
#[test] fn returns_same_aligned_i32(){for value in [i32::MIN,-1,0,42,i32::MAX]{let x=value;let r=unsafe{raw_to_ref(&x)};assert_eq!(*r,value);assert_eq!(r as *const i32,&x as *const i32);}}
#[test] fn works_for_other_aligned_types(){let x=0x1122334455667788u64;let r=unsafe{raw_to_ref(&x)};assert_eq!(*r,x);assert_eq!(r as *const u64,&x);}
