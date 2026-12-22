#[test]fn repaired_entry_completes(){main();}
#[test]fn live_protocol_preserves_value(){for initial in [0u8,1,255]{let mut x=initial;fun1(&mut x);assert_eq!(unsafe{PTR},std::ptr::addr_of_mut!(x));fun2();assert_eq!(x,initial);}}
#[test]fn latest_registration_wins(){let(mut a,mut b)=(1u8,2u8);fun1(&mut a);fun1(&mut b);assert_eq!(unsafe{PTR},std::ptr::addr_of_mut!(b));fun2();assert_eq!((a,b),(1,2));}
