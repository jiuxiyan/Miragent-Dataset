#[test]fn repaired_entry_completes(){main();}#[test]fn bool_refs_roundtrip(){for x in [false,true]{let r=&x;assert_eq!(*r,x);}}#[test]fn distinct_values(){let a=false;let b=true;assert_ne!(*&a,*&b);}
