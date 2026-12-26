use crate::tcp::Tdx;

/// Get share capital changes for a single stock. Corresponds to hq.get_xdxr_info and GetXdXrInfo in pytdx.
#[derive(Debug, Clone)]
pub struct Xdxr<'d> {
    pub send: Box<[u8]>,
    pub market: u16,
    pub code: &'d str,
    pub response: Vec<u8>,
    pub count: Option<usize>,
    pub data: Vec<XdxrData>,
}

impl<'d> Default for Xdxr<'d> {
    fn default() -> Self {
        Self {
            send: {
                let mut arr = [0; Self::LEN];
                arr.copy_from_slice(Self::SEND);
                arr.into()
            },
            market: 0,
            code: "000001",
            response: Vec::new(),
            count: None,
            data: Vec::new(),
        }
    }
}

impl<'a> Tdx for Xdxr<'a> {
    type Item = [XdxrData];

    // market=0; code="000001"
    const SEND: &'static [u8] = &[
        0x0c, 0x1f, 0x18, 0x76, 0x00, 0x01, 0x0b, 0x00, 0x0b, 0x00, 0x0f, 0x00, 0x01, 0x00, 0x00,
        0x30, 0x30, 0x30, 0x30, 0x30, 0x31,
    ];
    const TAG: &'static str = "\u{9664}\u{6743}\u{9664}\u{606f}"; // Ex-rights and ex-dividend events.

    fn send(&mut self) -> &[u8] {
        &self.send
    }

    fn parse(&mut self, v: Vec<u8>) {
        if v.len() < 11 {
            return;
        }
        let count = crate::bytes_helper::u16_from_le_bytes(&v, 9) as usize;
        let old = self.count.replace(count);
        if old.is_some() {
            self.data.resize_with(count, XdxrData::default);
            self.data
                .iter_mut()
                .zip(v[11..].chunks_exact(29).map(XdxrData::parse))
                .map(|(d, x)| *d = x)
                .last();
        } else {
            self.data = Vec::with_capacity(count);
            v[11..]
                .chunks_exact(29)
                .map(XdxrData::parse)
                .map(|x| self.data.push(x))
                .last();
        };
        self.response = v;
    }

    fn result(&self) -> &Self::Item {
        &self.data
    }
}

#[derive(Debug, Clone, Default)]
pub struct XdxrData {
    pub market: u8,
    /// Six-digit stock code
    pub code: String,
    /// Date
    pub date: u32,
    /// Event type
    ///
    /// |   | Category                                               |    | Category                                                    |
    /// | - | ------------------------------ | -- | --------------------------------------- |
    /// | 1 | Ex-rights and ex-dividend events                        | 8  | Listing of newly issued shares                               |
    /// | 2 | Listing of bonus and rights shares                      | 9  | Listing of transferred rights shares                         |
    /// | 3 | Listing of previously non-tradable shares               | 10 | Listing of convertible bonds                                 |
    /// | 4 | Unknown change in share capital                         | 11 | Stock split or reverse split (`songgu` gives the ratio)       |
    /// | 5 | Change in share capital                                 | 12 | Reverse split of non-tradable shares (`songgu` gives the ratio) |
    /// | 6 | New share issue (meaning of `peigujia` and `songgu` unknown) | 13 | Call warrants (`songgu` gives quantity, `hongli` gives strike price) |
    /// | 7 | Share buyback                                           | 14 | Put warrants (`songgu` gives quantity, `hongli` gives strike price) |
    pub category: u8,
    /// Cash dividend (yuan per 10 shares) | Shares in circulation before the change
    pub fh_qltp: f32,
    /// Rights subscription price (yuan per share) | Total shares before the change
    pub pgj_qzgb: f32,
    /// Bonus or converted shares per 10 shares | Shares in circulation after the change
    pub sg_hltp: f32,
    /// Rights shares per 10 shares | Total shares after the change
    pub pg_hzgb: f32,
}

impl XdxrData {
    /// Parsing layout
    ///
    /// | Offset | 0      | 1-7  | 7 | 8-12             | 13       | 13-29          |
    /// | ---- | ---- | ---- | - | ---------------- | ---- | -------- |
    /// | Type   | u8     | &str | / | [`DateTime`][DT] | u8       | /              |
    /// | Field  | Market | Code | / | Date             | Category | Four data sets |
    ///
    /// [DT]: crate::tcp::helper::DateTime
    /// ## Notes
    /// `bytes` is a slice of length 29.
    pub fn parse(bytes: &[u8]) -> XdxrData {
        use crate::bytes_helper::{f32_from_le_bytes, u32_from_le_bytes, u8_from_le_bytes};
        fn f32_(b: &[u8], p: usize) -> f32 {
            let tmp = u32_from_le_bytes(b, p);
            if tmp == 0 {
                0.
            } else {
                crate::tcp::helper::vol_amount(tmp as i32) as f32
            }
        }
        let market = u8_from_le_bytes(bytes, 0);
        let code = unsafe { std::str::from_utf8_unchecked(&bytes[1..7]) }.into();
        let date = crate::tcp::helper::datetime(&bytes[8..12], 9).to_u32();
        let category = u8_from_le_bytes(bytes, 12);
        let (fh_qltp, pgj_qzgb, sg_hltp, pg_hzgb) = match category {
            1 | 11..=14 => (
                f32_from_le_bytes(bytes, 13),
                f32_from_le_bytes(bytes, 17),
                f32_from_le_bytes(bytes, 21),
                f32_from_le_bytes(bytes, 25),
            ),
            _ => (
                f32_(bytes, 13),
                f32_(bytes, 17),
                f32_(bytes, 21),
                f32_(bytes, 25),
            ),
        };
        Self {
            market,
            code,
            date,
            category,
            fh_qltp,
            pgj_qzgb,
            sg_hltp,
            pg_hzgb,
        }
    }
}

       
                                        
                                                  
 

       
                     
                           
                  
                                   
                       
                    
                     
                       
                     
                     
      
                                   
                                                                                                 
                                                                                           
       
                             
 
