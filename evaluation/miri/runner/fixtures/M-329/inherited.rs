#[test]fn repaired_entry_completes(){main();}
#[test]fn writes_previous_byte_on_distinct_orig(){for initial in [0u8,7,255]{let mut data=[initial,9];let mut orig=3u8;unsafe{access_after_sub_1(&mut data[1],&mut orig)};assert_eq!(data,[42,9]);assert_eq!(orig,3);}}
#[test]fn repeated_calls_are_stable(){let mut data=[0u8,1];let mut orig=2;for _ in 0..6{unsafe{access_after_sub_1(&mut data[1],&mut orig)};assert_eq!(data,[42,1]);}}
