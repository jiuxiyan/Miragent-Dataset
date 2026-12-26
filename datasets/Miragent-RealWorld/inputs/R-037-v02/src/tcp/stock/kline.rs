use crate::tcp::{helper::DateTime, Tdx};

// ['Get stock quotes', 'Parameters: market code, stock code, e.g. 0,000001 or 1,600300',
// get_security_quotes, '0,000001']),          (2, ['Get bars', '''category -> bar interval  0
// 5 minutes  1 15 minutes  2 30 minutes  3 hourly  4 daily  5 weekly  6 monthly
//   7 1 minute
//   8 1-minute bars  9 daily bars
//   10 quarterly bars
//   11 yearly bars
//   market -> market code, 0 for Shenzhen and 1 for Shanghai
//   stockcode -> security code
//   start -> start of the requested range
//   count -> number of bars to request, at most 800
//
//   e.g. 9,0,000001,0,100''', get_security_bars, '9,0,000001,0,100']),
/// Query daily stock bars. Corresponds to hq.get_security_bars and GetSecurityBarsCmd in pytdx.
/// ## Notes
/// Editing fields directly leaves the outgoing bytes unchanged.
/// Use the corresponding methods to change the query.
/// For example, call [`Kline::code`] to change the stock code or [`Kline::count`] to change the number of bars.
#[derive(Debug, Clone)]
pub struct Kline<'d> {
    pub send: Box<[u8]>,
    pub market: u16,
    pub code: &'d str,
    pub category: u16,
    pub start: u16,
    pub count: u16,
    pub response: Vec<u8>,
    pub data: Vec<KlineData<'d>>,
}

/// The following defaults correspond to [`Kline::SEND`].
/// 1. category defaults to 9 (daily bars).
/// 2. code defaults to `000001`.
/// 3. count defaults to 3.
/// 4. KlineData.dt.hour defaults to 15.
#[rustfmt::skip]
impl<'d> Default for Kline<'d> {
    fn default() -> Self {
        Self { market: 0, code: "000001", category: 9, start: 0, count: 3,
               send:     { let mut v = [0; Self::LEN]; v.copy_from_slice(Self::SEND); v.into() },
               response: Vec::new(),
               data:     vec![KlineData::default(); 3], }
    }
}

impl<'d> Kline<'d> {
    /// 0 represents Shenzhen and 1 represents Shanghai.
    ///
    /// ## panic
    /// Panics if code is not exactly six bytes long.
    #[rustfmt::skip]
    pub fn new(market: u16, code: &'d str, category: u16, start: u16, count: u16) -> Self {
        Self { market, code, category, start, count,
               send: {
                   let mut arr = [0; Self::LEN];
                   arr.copy_from_slice(Self::SEND);
                   arr[12..14].copy_from_slice(&market.to_le_bytes());
                   arr[14..20].copy_from_slice(code.as_bytes());
                   arr[20..22].copy_from_slice(&category.to_le_bytes());
                   arr[24..26].copy_from_slice(&start.to_le_bytes());
                   arr[26..28].copy_from_slice(&count.to_le_bytes());
                   arr.into()
               },
               response: Vec::new(),
               data: vec![KlineData::default(); count as usize] }
    }

    /// Change the market.
    pub fn market(&mut self, market: u16) -> &mut Self {
        self.market = market;
        self.send[12..14].copy_from_slice(&market.to_le_bytes());
        self
    }

    /// Change the stock. An invalid code prevents a normal response.
    ///
    /// ## panic
    /// Panics if code is not exactly six bytes long.
    pub fn code(&mut self, code: &'d str) -> &mut Self {
        self.code = code;
        self.send[14..20].copy_from_slice(code.as_bytes());
        self
    }

    /// Change the bar interval.
    pub fn category(&mut self, category: u16) -> &mut Self {
        self.category = category;
        self.send[20..22].copy_from_slice(&category.to_le_bytes());
        self
    }

    /// Change the starting position.
    pub fn start(&mut self, start: u16) -> &mut Self {
        self.start = start;
        self.send[24..26].copy_from_slice(&start.to_le_bytes());
        self
    }

    /// Change the number of bars to request.
    ///
    /// This method calls [`Vec::resize_with`].
    /// 1. If the new count is larger than the previous count,
    ///    keep the existing entries in data and append default values.
    /// 2. If the new count is less than or equal to the previous count,
    ///    truncate data to the requested length.
    /// 3. In both cases, the length of the Vec in data matches the requested count.
    pub fn count(&mut self, count: u16) -> &mut Self {
        self.data.resize_with(count as usize, Default::default);
        self.count = count;
        self.send[26..28].copy_from_slice(&count.to_le_bytes());
        self
    }
}

impl<'a> Tdx for Kline<'a> {
    type Item = [KlineData<'a>];

    /// The 38 request bytes for the last three daily bars of #sz000001#.
                 
                                                                          
           
    const SEND: &'static [u8] = &[
        0x0c, 0x01, 0x08, 0x64, 0x01, 0x01, 0x1c, 0x00, 0x1c, 0x00, 0x2d, 0x05, 0x00, 0x00, 0x30,
        0x30, 0x30, 0x30, 0x30, 0x31, 0x09, 0x00, 0x01, 0x00, 0x00, 0x00, 0x03, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    ];
    const TAG: &'static str = "\u{65e5}\u{7ebf}"; // Daily price bars.

    fn send(&mut self) -> &[u8] {
        &self.send
    }

    #[rustfmt::skip]
    fn parse(&mut self, v: Vec<u8>) {
        use crate::{
            tcp::helper::{datetime, price, vol_amount},
            bytes_helper::{u16_from_le_bytes, u32_from_le_bytes}
        };

        let (count, mut pos, mut base) = (u16_from_le_bytes(&v, 0), 2, 0);
        debug_assert_eq!(count, self.count);
        for item in self.data.iter_mut() {
            let dt = datetime(&v[pos..pos + 4], self.category);
            pos += 4;
            let open = price(&v, &mut pos);
            let close = price(&v, &mut pos);

            *item = KlineData { dt, code: self.code,
                                open:   { base += open; base as f64 / 1000. },
                                close:  real_price(close, base),
                                high:   real_price(price(&v, &mut pos), base),
                                low:    real_price(price(&v, &mut pos), base),
                                vol:    { pos += 4; vol_amount(u32_from_le_bytes(&v, pos - 4) as i32) },
                                amount: { pos += 4; vol_amount(u32_from_le_bytes(&v, pos - 4) as i32) }};

            base += close;
        }
        self.response = v;
    }

    fn result(&self) -> &Self::Item {
        &self.data
    }
}

#[derive(Debug, Default, Clone, serde::Serialize)]
pub struct KlineData<'d> {
    pub dt: DateTime,
    pub code: &'d str,
    pub open: f64,
    pub close: f64,
    pub high: f64,
    pub low: f64,
    /// Volume in shares
    pub vol: f64,
    /// Turnover in yuan
    pub amount: f64,
}

// impl<'d> KlineData<'d> {
//     pub fn parse(v: &'d [u8], mut pos: usize, mut base: i32, code: &'d str, category: u16)
//                  -> (usize, i32, KlineData<'d>) {
//         use crate::{
//             bytes_helper::u32_from_le_bytes,
//             tcp::helper::{datetime, price, vol_amount},
//         };
//         let dt = datetime(&v[pos..pos + 4], category);
//         pos += 4;
//         let open = price(&v, &mut pos);
//         let close = price(&v, &mut pos);
//
//         #[rustfmt::skip]
//         let kline = Self { dt, code,
//                            open: { base += open; base as f64 / 1000.  },
//                            close: real_price(close, base),
//                            high: real_price(price(&v, &mut pos), base),
//                            low: real_price(price(&v, &mut pos), base),
//                            vol: { pos += 4; vol_amount(u32_from_le_bytes(&v, pos - 4) as
// i32) },                            amount: { pos += 4; vol_amount(u32_from_le_bytes(&v, pos
// - 4) as i32) } };
//
//         base += close;
//         (pos, base, kline)
//     }
// }

#[inline]
fn real_price(p: i32, base: i32) -> f64 {
    (p + base) as f64 / 1000.
}

       
                     
                                               
                                                    
                                                                
                                          
 

       
                                        
                                                   
 

       
            
                                   
                   
                                                                                                 
                                                                                                 
                                                                                                 
                                                                                                 
                         
      
               
                   
                          
                           
                         
                        
                         
                          
              
                           
                       
                         
                        
                       
                           
                                 
          
                   
                          
                           
                         
                        
                         
                          
              
                           
                       
                         
                        
                       
                           
                                 
          
                   
                          
                           
                         
                        
                         
                          
              
                           
                        
                         
                        
                       
                           
                                 
          
      
                   
                                       
 
