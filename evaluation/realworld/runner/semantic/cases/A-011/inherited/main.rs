#![forbid(unsafe_code)]
use std::io::Cursor;use csv_sniffer::Sniffer;
fn main() {
let t=b"city;code\nRome;12\nParis;14\nLondon;18\nTokyo;22\n";let m=Sniffer::new().sniff_reader(Cursor::new(t)).unwrap();assert_eq!(m.num_fields,2);assert_eq!(m.dialect.delimiter,b';');
println!("checked");
}
