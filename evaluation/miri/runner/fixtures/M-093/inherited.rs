fn run_once(initial:u8)->u8{P.store(std::ptr::null_mut(),std::sync::atomic::Ordering::Relaxed);let mut value=initial;let value_ptr=std::ptr::addr_of_mut!(value);let worker=spawn_thread();finish(worker,value_ptr);value}
#[test] fn repaired_entry_completes(){main();}
#[test] fn initializes_live_storage(){for initial in [0u8,1,126,127,255]{assert_eq!(run_once(initial),127);}}
#[test] fn repeated_protocols_reset_cleanly(){for _ in 0..4{assert_eq!(run_once(9),127);}}
