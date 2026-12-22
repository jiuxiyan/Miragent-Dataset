#[test] fn repaired_entry_completes(){main();}
#[test] fn aliases_live_storage(){for initial in [i32::MIN,-1,0,42,i32::MAX]{let mut x=initial;let p=&mut x as *mut i32;let r=unsafe{make_ref(p)};assert_eq!(*r,initial);assert_eq!(r as *mut i32,p);*r=17;assert_eq!(x,17);}}
#[test] fn independent_pointers_stay_independent(){let(mut a,mut b)=(1,2);unsafe{*make_ref(&mut a)=3;*make_ref(&mut b)=4;}assert_eq!((a,b),(3,4));}
