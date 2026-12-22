#[test]fn repaired_entry_completes(){main();}#[test]fn repeats(){for _ in 0..5{main();}}#[test]fn independent_valid_domain(){fn f()->i32{7}let p:fn()->i32=f;assert_eq!(p(),7);}
