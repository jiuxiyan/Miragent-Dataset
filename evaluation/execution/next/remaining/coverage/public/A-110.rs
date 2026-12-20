#![forbid(unsafe_code)]
use stable_vec::InlineStableVec;
use std::rc::Rc;

fn main() {
    let tag = Rc::new(());
    {
        let mut data = InlineStableVec::new();
        for (index, value) in [14_u32, 26, 19].iter().copied().enumerate() {
            assert_eq!(data.push((value, tag.clone())), index);
        }
        assert_eq!(data.num_elements(), 3);
        assert_eq!(data.get(1).map(|v| v.0), Some(26));
        let views: Vec<_> = data.iter().map(|(i, v)| (i, v.0)).collect();
        assert_eq!(views, [(0, 14), (1, 26), (2, 19)]);
        assert_eq!(Rc::strong_count(&tag), 4);
    }
    assert_eq!(Rc::strong_count(&tag), 1);
    println!("elements=3 middle=26 owners=1");
}
