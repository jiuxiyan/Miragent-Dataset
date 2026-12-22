fn run(x: i32, y: i32) -> (i32, i32) { let x=x; let mut y=y; safe(&x,&mut y); (x,y) }
#[test] fn repaired_entry_completes() { main(); }
#[test] fn preserves_x_and_sets_y() {
    for pair in [(0,0),(-7,99),(i32::MIN,i32::MAX)] {
        assert_eq!(run(pair.0,pair.1), (pair.0,2));
    }
}
#[test] fn repeated_calls_are_independent() {
    for i in -4..5 { assert_eq!(run(i, i*10), (i,2)); }
}
