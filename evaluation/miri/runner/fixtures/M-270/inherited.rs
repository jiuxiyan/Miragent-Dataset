fn set17(x:&mut i32){*x=17;}fn add3(x:&mut i32){*x+=3;}
#[test] fn repaired_entry_completes(){main();}
#[test] fn forwards_same_reference(){for initial in [-1,0,42]{let mut x=initial;inner(&mut x,set17);assert_eq!(x,17);}}
#[test] fn invokes_once(){let mut x=10;inner(&mut x,add3);assert_eq!(x,13);}
