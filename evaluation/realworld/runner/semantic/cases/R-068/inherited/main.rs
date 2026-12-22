#![forbid(unsafe_code)]
fn main() {
    let number = http::StatusCode::from_u16(204).unwrap();
    let post: http::Method = "POST".parse().unwrap();
    assert!(number.is_success());
    assert_eq!(post,http::Method::POST);
    println!("{} {}",number.as_u16(),post.as_str());
}
