#![forbid(unsafe_code)]
use partial_sort::PartialSort;
fn main() {
let mut a=[6,4,9,4,2,7];a.partial_sort(2,|x,y|y.cmp(x));assert_eq!(&a[..2],&[9,7]);a.sort();assert_eq!(a,[2,4,4,6,7,9]);
println!("checked");
}
