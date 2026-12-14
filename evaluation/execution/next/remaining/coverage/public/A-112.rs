#![forbid(unsafe_code)]
use std::rc::Rc;
use thin_vec::ThinVec;

fn main() {
    let tag = Rc::new(());
    {
        let mut words = ThinVec::new();
        for word in ["elm", "lime", "pine"] {
            words.push((word, tag.clone()));
        }
        assert_eq!(words.len(), 3);
        assert_eq!(Rc::strong_count(&tag), 4);
        let last = words.pop().expect("nonempty");
        assert_eq!(last.0, "pine");
        assert_eq!(
            words.iter().map(|v| v.0).collect::<Vec<_>>(),
            ["elm", "lime"]
        );
        drop(last);
        assert_eq!(Rc::strong_count(&tag), 3);
    }
    assert_eq!(Rc::strong_count(&tag), 1);
    println!("last=pine remaining=2 owners=1");
}
