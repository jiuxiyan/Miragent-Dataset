#[test] fn repaired_entry_completes(){main();}
#[test] fn writes_reference_and_returns_original_pointer(){for initial in [-1,0,9]{let mut protected=initial;let mut data=[10,20];let base=data.as_mut_ptr();let got=the_other_function(&mut protected,base);assert_eq!(protected,42);assert_eq!(got,base);unsafe{assert_eq!(*got,10);}}}
#[test] fn repeated_calls_track_each_allocation(){let(mut a,mut b)=(1,2);let mut x=[3,4];let mut y=[5,6];assert_eq!(the_other_function(&mut a,x.as_mut_ptr()),x.as_mut_ptr());assert_eq!(the_other_function(&mut b,y.as_mut_ptr()),y.as_mut_ptr());assert_eq!((a,b),(42,42));}
