#[test] fn repaired_entry_completes(){main();}
#[test] fn invokes_callback_once_and_preserves_referent(){for initial in [-1,0,42]{let mut value=initial;let count=std::cell::Cell::new(0);dealloc_while_running(Newtype(&mut value),||count.set(count.get()+1));assert_eq!(count.get(),1);assert_eq!(value,initial);}}
#[test] fn independent_callbacks_each_run(){let(mut a,mut b)=(1,2);let count=std::cell::Cell::new(0);dealloc_while_running(Newtype(&mut a),||count.set(count.get()+1));dealloc_while_running(Newtype(&mut b),||count.set(count.get()+1));assert_eq!(count.get(),2);}
