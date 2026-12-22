#![forbid(unsafe_code)]
fn main() {
    let method:rocket_http::Method = "PUT".parse().unwrap();
    assert_eq!(method,rocket_http::Method::Put);
    assert_ne!(method,rocket_http::Method::Get);
    println!("{}",method);
}
