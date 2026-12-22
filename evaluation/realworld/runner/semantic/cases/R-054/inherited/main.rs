#![forbid(unsafe_code)]
use salsa::Setter;
#[salsa::input]
struct Item {
    value: u32,
}
#[salsa::tracked]
fn doubled(db: &dyn salsa::Database, x: Item) -> u32 {
    x.value(db) * 2
}
fn main() {
    let mut db = salsa::DatabaseImpl::default();
    let x = Item::new(&db, 11);
    let y = Item::new(&db, 4);
    assert_eq!(*doubled(&db, x), 22);
    assert_eq!(*doubled(&db, y), 8);
    x.set_value(&mut db).to(17);
    assert_eq!(*doubled(&db, x), 34);
    assert_eq!(*doubled(&db, y), 8);
    println!("{} {}", doubled(&db, x), doubled(&db, y));
}
