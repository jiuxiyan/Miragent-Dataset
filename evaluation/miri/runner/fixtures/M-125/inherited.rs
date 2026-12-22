fn run(initial:i32,byte:u8){let mut out=S(initial,[byte;128]);let result=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||docall(&mut out)));assert!(result.is_err());assert_eq!(out.0,initial);assert_eq!(out.1,[byte;128]);}
#[test] fn repaired_entry_completes(){main();}
#[test] fn panic_preserves_all_out_bytes(){for pair in [(0,0u8),(42,7),(-1,255)]{run(pair.0,pair.1);}}
#[test] fn repeated_unwinds_do_not_publish_ret(){for _ in 0..5{run(9,3);}}
