#![forbid(unsafe_code)]
use ouroboros::self_referencing;
#[self_referencing]
struct Book {
    text: String,
    #[borrows(text)]
    word: &'this str,
}

fn main() {
let b=BookBuilder{text:"oak pine".to_string(),word_builder:|s|s.split_whitespace().last().unwrap()}.build();assert_eq!(*b.borrow_word(),"pine");let v=b.into_heads();assert_eq!(v.text,"oak pine");
println!("checked");
}
