#[test] fn repaired_entry_completes(){main();}
#[test] fn exposes_same_live_cell_storage(){for initial in [-1,0,42]{let cell=std::cell::UnsafeCell::new(initial);let raw=cell.get();let r=unsafe{unsafe_cell_get(&cell)};assert_eq!(r as *mut i32,raw);assert_eq!(*r,initial);*r=9;assert_eq!(unsafe{*cell.get()},9);}}
#[test] fn generic_values_round_trip(){let cell=std::cell::UnsafeCell::new((1u8,2u16));let r=unsafe{unsafe_cell_get(&cell)};r.1=7;assert_eq!(unsafe{*cell.get()},(1,7));}
