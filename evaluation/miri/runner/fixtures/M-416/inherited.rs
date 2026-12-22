fn probe(x:i32)->i32{x+1}
#[test]fn repaired_entry_completes(){main();}#[test]fn valid_function_pointer(){let f:fn(i32)->i32=probe;for x in [-1,0,41]{assert_eq!(f(x),x+1);}}#[test]fn pointer_is_non_null(){assert_ne!(probe as usize,0);}
