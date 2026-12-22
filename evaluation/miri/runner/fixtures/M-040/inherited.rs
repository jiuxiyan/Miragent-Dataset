#[test] fn repaired_entry_completes(){main();}
#[test] fn sequential_helpers_have_documented_effects(){for initial in [0u8,1,42,255]{let mut value=initial;let p=SendPtr(&mut value);thread_1(p);assert_eq!(value,initial);thread_2(p);assert_eq!(value,5);}}
#[test] fn independent_pointers_do_not_mix(){let(mut a,mut b)=(1u8,2u8);thread_2(SendPtr(&mut a));thread_2(SendPtr(&mut b));assert_eq!((a,b),(5,5));}
