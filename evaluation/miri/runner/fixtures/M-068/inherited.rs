#[test]fn repaired_entry_completes(){main();}
#[test]fn live_registration_is_stable(){for initial in [-1,0,42]{let mut x=initial;fill(&mut x);assert_eq!(unsafe{LEAK},&mut x as *mut i32 as usize);evil();assert_eq!(x,initial);}}
#[test]fn latest_live_value_wins(){let(mut a,mut b)=(1,2);fill(&mut a);fill(&mut b);assert_eq!(unsafe{LEAK},&mut b as *mut i32 as usize);evil();assert_eq!((a,b),(1,2));}
