mod key;
pub use key::KEY;
mod fq;
pub use fq::*;

use crate::{bytes_helper::*, Result};

use std::collections::HashMap;
pub type StockGbbq<'a> = HashMap<u32, Vec<Gbbq<'a>>>;

/// Share capital changes (gbbq) file.
///
/// ## Notes
/// With the `serde` feature enabled, serialization
/// uses the `year-month-day` format for `date`.
#[derive(Debug, Clone, serde::Serialize)]
pub struct Gbbq<'a> {
    pub market: u8,
    /// Six-digit stock code
    pub code: &'a str,
    /// Date
    #[serde(serialize_with = "ser_date_string")]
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
    ///
    /// Run `cargo run --example gbbq_category_unique` to find the first record in each category.
    ///
                 
                                 
                                              
       
                   
                                                        
                                                                                         
                                                   
         
           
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

impl<'a> Gbbq<'a> {
    #[inline]
    pub fn from_chunk(chunk: &'a [u8]) -> Gbbq<'a> {
        Self {
            market: u8_from_le_bytes(chunk, 0),
            code: unsafe { std::str::from_utf8_unchecked(chunk.get_unchecked(1..7)) },
            date: u32_from_le_bytes(chunk, 8),
            category: u8_from_le_bytes(chunk, 12),
            fh_qltp: f32_from_le_bytes(chunk, 13),
            pgj_qzgb: f32_from_le_bytes(chunk, 17),
            sg_hltp: f32_from_le_bytes(chunk, 21),
            pg_hzgb: f32_from_le_bytes(chunk, 25),
        }
    }

    // Convert the original encrypted binary data to [`Gbbq`].
    pub fn iter(bytes: &mut [u8]) -> impl Iterator<Item = Gbbq<'_>> {
        bytes.chunks_exact_mut(29).map(parse).map(Gbbq::from_chunk)
        // bytes.chunks_exact_mut(29).map(parse).map(Gbbq::from_chunk_mut)
    }

    // Convert decrypted binary data to [`Gbbq`].
    pub fn iter_deciphered(bytes: &'a [u8]) -> impl Iterator<Item = Gbbq<'a>> {
        bytes.chunks_exact(29).map(Self::from_chunk)
    }

    #[inline]
    pub fn compute_pre_pct(&self, close: f32, mut preclose: f64, flag: bool) -> [f64; 3] {
        if flag {
            fn adjusted_value(preclose: f64, adjustment: f64, factor: f64, weight: f64) -> f64 { preclose * 10. - adjustment + factor * weight }
            preclose = (adjusted_value(preclose, self.fh_qltp as f64, self.pg_hzgb as f64, self.pgj_qzgb as f64))
                / (10. + self.pg_hzgb as f64 + self.sg_hltp as f64)
        }

        let close = close as f64;
        [preclose, close, close / preclose]
    }

    /// Extract all dividend and bonus share records (category = 1) from the `gbbq` file
    /// into a HashMap keyed by stock code.
    pub fn filter_hashmap(gbbq: impl Iterator<Item = Self>) -> StockGbbq<'a> {
        // TODO: Make 128 and 5000 constants.
        let mut code = 0;
        let mut vec = Vec::with_capacity(128); // Even the stock with the most changes has fewer than 100 records.
        let mut hm = HashMap::with_capacity(5000); // There are currently over 4,000 A-shares.
        gbbq.filter(|g| {
            g.code
                .chars()
                .take(1)
                .map(|c| c == '6' || c == '0' || c == '3') // gbbq also includes codes outside the A-share market.
                .next()
                .unwrap_or(false)
                && g.category == 1 // Keep only A-shares and dividend-related events.
        })
        .map(|g| {
            let c = g.code.parse().unwrap();
            if c != code {
                hm.insert(code, vec.clone()); // TODO: Optimize this clone.
                code = c;
                vec.clear();
                vec.push(g);
            } else {
                vec.push(g);
            }
        })
        .last();
        hm.insert(code, vec); // Insert the last stock.
        hm.remove(&0);
        hm
    }
}

pub struct Gbbqs {
    data: Vec<u8>,
    /// Number of share capital change records, already parsed when reading the `gbbq` file.
    /// The first four bytes of the file store this count.
    ///
    /// The length of `gbbq` in bytes is `4 + count * 29`.
    pub count: usize,
    /// Whether the data has been decrypted.
    pub parsed: bool,
}

impl Gbbqs {
    pub fn from_file(p: impl AsRef<std::path::Path>) -> Result<Self> {
        let vec = std::fs::read(p)?;
        let count = u32_from_le_bytes(&vec[..4], 0) as usize;
        Ok(Self {
            data: vec,
            count,
            parsed: false,
        })
    }

    /// Produce a `Vec` of [`Gbbq`] records.
    ///
    /// Notes
    /// 1. Before the first call, [`Gbbqs::get_data`] and [`Gbbqs::get_data_mut`]
    ///    return the original encrypted bytes.
    /// 2. After the first call, [`Gbbqs::get_data`] and [`Gbbqs::get_data_mut`]
    ///    return the decrypted bytes.
    pub fn to_vec(&mut self) -> Vec<Gbbq<'_>> {
        if self.parsed {
            self.data[4..]
                .chunks_exact(29)
                .map(Gbbq::from_chunk)
                .collect()
        } else {
            let res = self.data[4..]
                .chunks_exact_mut(29)
                .map(parse)
                .map(Gbbq::from_chunk)
                // .map(Gbbq::from_chunk_mut)
                .collect();
            self.parsed = true;
            res
        }
    }

    /// Get a shared reference to the binary data in the `gbbq` file.
    /// 1. Before [`Gbbqs::to_vec`] runs, [`Gbbqs::get_data`] returns the original encrypted data.
    /// 2. After one call to [`Gbbqs::to_vec`], [`Gbbqs::get_data`] returns the encrypted bytes.
    /// 3. The returned slice excludes the first four bytes,
    ///    which store only the number of records in the `gbbq` file.
    ///    Use `.count` to get that number.
    pub fn get_data(&self) -> &[u8] {
        &self.data[4..]
    }

    /// Get an exclusive reference to the binary data in the `gbbq` file.
    /// This differs from [`Gbbqs::get_data`] only in the type of reference.
    pub fn get_data_mut(&mut self) -> &mut [u8] {
        &mut self.data[4..]
    }
}

/// Parse the encrypted data in groups of 29 bytes, one group at a time.
///
/// References
/// 1. [pytdx, `pytdx.reader.gbbq_reader`]
/// 2. [CSDN, Decrypting TongdaXin share capital change files (gbbq)]
/// 3. [Sina Blog, TongdaXin corporate action files]
///
///
                                                                                                   
                                                                                                                            
                                                                                                                                                               
///
/// TODO: Change item to `&mut [u8]` and add an item field to `GbbqRaw`.
pub fn parse(encrypt: &mut [u8]) -> &[u8] {
    let mut pos = 0usize;
    for i in (0usize..24).step_by(8) {
        let mut eax = u32_from_le_bytes(KEY, 0x44);
        let mut ebx = u32_from_le_bytes(encrypt, pos);
        let mut num = eax ^ ebx;
        let mut numold = u32_from_le_bytes(encrypt, pos + 4);
        for j in (4usize..68).step_by(4).rev() {
            ebx = (num & 0xff0000) >> 16;
            eax = u32_from_le_bytes(KEY, ebx as usize * 4 + 0x448);
            ebx = num >> 24;
            let mut eax_add = u32_from_le_bytes(KEY, ebx as usize * 4 + 0x48);
            eax = eax.overflowing_add(eax_add).0;
            ebx = (num & 0xff00) >> 8;
            let mut eax_xor = u32_from_le_bytes(KEY, ebx as usize * 4 + 0x848);
            eax ^= eax_xor;
            ebx = num & 0xff;
            eax_add = u32_from_le_bytes(KEY, ebx as usize * 4 + 0xc48);
            eax = eax.overflowing_add(eax_add).0;
            eax_xor = u32_from_le_bytes(KEY, j);
            eax ^= eax_xor;
            ebx = num;
            num = numold ^ eax;
            numold = ebx;
        }
        numold ^= u32_from_le_bytes(KEY, 0);
        unsafe { (encrypt.get_unchecked_mut(i..i + 4)).swap_with_slice(&mut numold.to_le_bytes()) };
        unsafe {
            (encrypt.get_unchecked_mut(i + 4..i + 8)).swap_with_slice(&mut num.to_le_bytes())
        };
        pos += 8;
    }
    encrypt
}
