#[test]fn repaired_entry_completes(){main();}#[test]fn valid_arguments(){for x in [0u32,1,42,i32::MAX as u32]{f(x);}}#[test]fn signatures(){let _f:fn(u32)=f;let _g:fn(i32)=g;}
