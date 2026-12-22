fn set_17(raw:*mut i32){unsafe{*raw=17;}} fn add_3(raw:*mut i32){unsafe{*raw+=3;}}
#[test] fn repaired_entry_completes(){main();}
#[test] fn forwards_pointer_to_callback(){for initial in [-1,0,42]{let mut x=initial;inner(&mut x,set_17);assert_eq!(x,17);}}
#[test] fn invokes_callback_once(){let mut x=10;inner(&mut x,add_3);assert_eq!(x,13);}
