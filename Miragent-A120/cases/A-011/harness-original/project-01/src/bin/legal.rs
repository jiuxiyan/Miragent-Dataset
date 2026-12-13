#![forbid(unsafe_code)]
// B208 legal control: the first 4096-byte snip buffer is fully initialized (the preamble line is
// padded to exactly fill the buffer, ending in '\n' at index 4095), so no uninitialized byte is
// ever read on EITHER version. snip_preamble completes in one read and a csv record is parsed.
use std::io::Cursor;

use csv_sniffer::metadata::{Comment, Dialect, Escape, Header, Quote};

fn dialect() -> Dialect {
    Dialect {
        delimiter: b',',
        header: Header {
            has_header_row: true,
            num_preamble_rows: 1,
        },
        terminator: csv::Terminator::CRLF,
        quote: Quote::None,
        doublequote_escapes: true,
        escape: Escape::Disabled,
        comment: Comment::Disabled,
        flexible: false,
    }
}

fn main() {
    // Preamble: 4095 padding bytes + one '\n' fills the whole 4096-byte snip buffer (all init).
    let mut data = vec![b'x'; 4095];
    data.push(b'\n');
    data.extend_from_slice(b"header1,header2\n1,2\n");
    assert!(data.len() >= 4096, "first snip read must fill the entire buffer");
    let reader = Cursor::new(data);
    let mut csv_reader = dialect()
        .open_reader(reader)
        .expect("legal open_reader must succeed on both versions");
    let record = csv_reader
        .records()
        .next()
        .expect("at least one data record")
        .expect("record must parse");
    assert_eq!(record.len(), 2, "expected two fields in first data record");
    assert_eq!(record.get(0), Some("1"));
    assert_eq!(record.get(1), Some("2"));
    println!("legal control ok: first data record has {} fields", record.len());
}
