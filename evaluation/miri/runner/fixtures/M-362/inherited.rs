fn set17(addr:usize){unsafe{*(addr as *mut i32)=17;}}fn add3(addr:usize){unsafe{*(addr as *mut i32)+=3;}}
#[test] fn repaired_entry_completes(){main();}
#[test] fn forwards_exposed_address(){for initial in [-1,0,42]{let mut x=initial;inner(&mut x,set17);assert_eq!(x,17);}}
#[test] fn invokes_once(){let mut x=10;inner(&mut x,add3);assert_eq!(x,13);}
