#[test] fn repaired_entry_completes(){main();}
#[test] fn constructor_fields_are_exact(){for _ in 0..5{let meta=Meta::new();assert_eq!((meta.size,meta.align),(0,1));let mut unit=();(meta.drop_fn)(&mut unit);assert_eq!(unit,());}}
#[test] fn instances_are_independent(){let a=Meta::new();let b=Meta::new();assert_eq!((a.size,a.align,b.size,b.align),(0,1,0,1));}
