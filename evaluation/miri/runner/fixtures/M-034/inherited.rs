#[test] fn repaired_entry_completes(){main();}
#[test] fn invokes_once_and_preserves_pair(){for pair in [(-1,7),(0,0),(42,i32::MAX)]{let mut first=pair.0;let count=std::cell::Cell::new(0);dealloc_while_running(Newtype(&mut first,pair.1),||count.set(count.get()+1));assert_eq!(count.get(),1);assert_eq!(first,pair.0);}}
#[test] fn callbacks_do_not_share_state(){let mut x=9;let count=std::cell::Cell::new(0);dealloc_while_running(Newtype(&mut x,3),||count.set(10));assert_eq!(count.get(),10);assert_eq!(x,9);}
