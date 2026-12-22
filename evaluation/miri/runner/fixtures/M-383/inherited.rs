#[test] fn repaired_entry_completes(){main();}
#[test] fn accepts_and_preserves_all_variants(){for mut value in [E::A,E::B,E::C]{let before=value as u32;cast(&value);assert_eq!(value as u32,before);}}
#[test] fn repeated_valid_casts_are_side_effect_free(){let value=E::B;for _ in 0..8{cast(&value);assert_eq!(value as u32,E::B as u32);}}
