fn main(){let pinned:extern "C" fn()=f;std::hint::black_box(pinned);__miragent_original_main();}
