fn run(x:i32,y:i32)->(i32,i32){let x=x;let mut y=std::cell::Cell::new(y);safe(&x,&mut y);(x,y.get())}
#[test] fn repaired_entry_completes(){main();}
#[test] fn sets_cell_and_preserves_x(){for pair in [(0,0),(-7,9),(i32::MIN,i32::MAX)]{assert_eq!(run(pair.0,pair.1),(pair.0,1));}}
#[test] fn repeated_calls_are_independent(){for n in -4..5{assert_eq!(run(n,n*10),(n,1));}}
