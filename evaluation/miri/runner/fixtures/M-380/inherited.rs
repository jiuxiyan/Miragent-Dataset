#[test] fn repaired_entry_completes(){main();}
#[test] fn accepts_and_preserves_valid_chars(){for mut value in ['\0','0','A','λ',char::MAX]{let before=value;switch_int(&value);assert_eq!(value,before);}}
#[test] fn both_match_arms_complete(){let zero='0';let other='x';for _ in 0..6{switch_int(&zero);switch_int(&other);assert_eq!((zero,other),('0','x'));}}
