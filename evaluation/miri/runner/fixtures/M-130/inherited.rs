#[test]fn repaired_entry_completes(){main();}#[test]fn repeated_valid_calls(){for x in [-1.0f32,0.0,42.0]{assert_eq!(({fn f(x:f32)->f32{x}f})(x),x);}}
