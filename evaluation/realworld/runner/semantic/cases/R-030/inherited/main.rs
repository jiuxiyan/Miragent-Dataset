#![forbid(unsafe_code)]
use grid::Grid;
fn main() {
let mut g=Grid::<i32>::init(3,2,4);g[(1,0)]=8;assert_eq!(g[(1,0)],8);assert_eq!(g[(0,0)],4);assert_eq!(g.iter().copied().sum::<i32>(),28);
println!("checked");
}
