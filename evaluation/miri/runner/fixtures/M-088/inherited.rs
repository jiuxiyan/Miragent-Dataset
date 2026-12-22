#[test] fn repaired_entry_completes(){main();}
#[test] fn view_has_same_base_and_two_bytes(){for value in [0u16,1,0x1234,u16::MAX]{let atomic=std::sync::atomic::AtomicU16::new(value);let view=convert(&atomic);assert_eq!(view.len(),2);assert_eq!(view.as_ptr() as *const u8,&atomic as *const _ as *const u8);assert_eq!(unsafe{view.as_ptr().add(1)} as *const u8,unsafe{(&atomic as *const _ as *const u8).add(1)});}}
#[test] fn views_follow_each_allocation(){let a=std::sync::atomic::AtomicU16::new(0);let b=std::sync::atomic::AtomicU16::new(0);assert_ne!(convert(&a).as_ptr(),convert(&b).as_ptr());}
