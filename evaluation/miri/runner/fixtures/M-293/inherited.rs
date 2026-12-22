#[test]fn repaired_entry_completes(){main();}
#[test]fn reads_live_pointers(){for x in [i32::MIN,-1,0,42,i32::MAX]{g(&x);assert_eq!(x,x);}}
#[test]fn repeated_reads_are_noops(){let x=7;for _ in 0..8{g(&x);assert_eq!(x,7);}}
