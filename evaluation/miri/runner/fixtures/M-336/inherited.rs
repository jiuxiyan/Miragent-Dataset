#[test] fn repaired_entry_completes(){main();}
#[test] fn writes_m_and_preserves_other(){for pair in [(0u8,1u8),(7,9),(255,128)]{let(mut m,other)=pair;write_to_mut(&mut m,&other);assert_eq!((m,other),(42,pair.1));}}
#[test] fn repeated_calls_are_stable(){let(mut m,other)=(0u8,77u8);for _ in 0..7{write_to_mut(&mut m,&other);assert_eq!((m,other),(42,77));}}
