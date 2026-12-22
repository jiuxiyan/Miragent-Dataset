fn main(){__miragent_original_main();for n in [i32::MIN,-19,0,42,i32::MAX]{let s=std::cell::Cell::new(n);f(s.as_ptr());assert_eq!(s.get(),n);}}
