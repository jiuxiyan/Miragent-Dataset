#[test]fn repaired_entry_completes(){main();}
#[test]fn valid_trait_objects_complete(){for x in [i32::MIN,-1,0,42,i32::MAX]{let obj=Box::new(x)as Box<dyn T1>;obj.method1();}}
#[test]fn repeated_dispatch_completes(){for _ in 0..8{(Box::new(7)as Box<dyn T1>).method1();}}
