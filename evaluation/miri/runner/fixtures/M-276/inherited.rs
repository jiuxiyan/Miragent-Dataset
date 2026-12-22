#[test]fn repaired_entry_completes(){main();}
#[test]fn preserves_slices(){for mut data in [[0,1,2],[-1,7,9]]{let before=data;let mut t=Thing{sli:&mut data};inner(&mut t);assert_eq!(t.sli,&before);}}
#[test]fn repeated_calls_are_noops(){let mut data=[4,5,6];let mut t=Thing{sli:&mut data};for _ in 0..6{inner(&mut t);assert_eq!(t.sli,&[4,5,6]);}}
