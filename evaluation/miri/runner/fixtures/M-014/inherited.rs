fn run(x: i32, y: i32) -> (i32, i32) { let mut x=x; let y=y; safe(&mut x,&y); (x,y) }
#[test] fn repaired_entry_completes() { main(); }
#[test] fn sets_x_and_preserves_y() {
    for pair in [(0,0),(-7,99),(i32::MIN,i32::MAX)] {
        assert_eq!(run(pair.0,pair.1), (1,pair.1));
    }
}
#[test] fn repeated_calls_are_independent() {
    for i in -4..5 { assert_eq!(run(i, i*10), (1,i*10)); }
}
