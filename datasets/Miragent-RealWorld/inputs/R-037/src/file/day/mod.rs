use std::path::Path;

use {
    crate::bytes_helper::{ser_code_string, ser_date_string},
    serde::{Serialize, Serializer},
};

pub mod fq;

/// Parse all 32 bytes of a daily bar in a `*.day` file.
///
/// This type performs only the initial parsing of a `*.day` file,
/// so the date (`date`) and stock code (`code`) are both `u32`.
///
/// ## Notes
/// With the `serde` feature enabled, serialization uses these formats.
/// 1. `date` follows the `year-month-day` format.
/// 2. `code` is a six-digit stock code stored as a string.
#[derive(Debug, Clone, Copy, Serialize)]
pub struct Day {
    #[serde(serialize_with = "ser_date_string")]
    pub date: u32,
    #[serde(serialize_with = "ser_code_string")]
    pub code: u32,
    pub open: f32,
    pub high: f32,
    pub low: f32,
    pub close: f32,
    pub amount: f32,
    #[serde(serialize_with = "ser_vol")]
    pub vol: u32,
}

fn ser_vol<S>(vol: &u32, serializer: S) -> Result<S::Ok, S::Error>
where
    S: Serializer,
{
    serializer.serialize_f32(*vol as f32 / 100.)
}

impl Day {
    /// Read data from a `*.day` file. Each 32-byte record stores one daily bar
    /// with the following layout.
    ///
    /// | Byte range | Field           | Type | Conversion       |
    /// | ------------ | ------------ | -------- | ---------------- |
    /// | 00 ~ 03    | Date            | u32  | See below        |
    /// | 04 ~ 07    | Open            | u32  | Divide by 100    |
    /// | 08 ~ 11    | High            | u32  | Divide by 100    |
    /// | 12 ~ 15    | Low             | u32  | Divide by 100    |
    /// | 16 ~ 19    | Close           | u32  | Divide by 100    |
    /// | 20 ~ 23    | Turnover (yuan) | f32  | /                |
    /// | 24 ~ 27    | Volume (shares) | u32  | /                |
    /// | 28 ~ 31    | Reserved        | /    | /                |
    ///
    /// For example, split the date `20210810` into its components as follows.
    ///
    /// Year = 20210810/10000 = 2021
    ///
    /// Month = 20210810%10000/100 = 8
    ///
    /// Day = 20210810%10000%100 = 10
    pub fn from_bytes(code: u32, arr: &[u8]) -> Self {
        use crate::bytes_helper::{f32_from_le_bytes, u32_from_le_bytes};
        Self {
            date: u32_from_le_bytes(arr, 0),
            open: u32_from_le_bytes(arr, 4) as f32 / 100.,
            high: u32_from_le_bytes(arr, 8) as f32 / 100.,
            low: u32_from_le_bytes(arr, 12) as f32 / 100.,
            close: u32_from_le_bytes(arr, 16) as f32 / 100.,
            amount: f32_from_le_bytes(arr, 20),
            vol: u32_from_le_bytes(arr, 24),
            code,
        }
    }

    /// Read one entire `*.day` file **synchronously** and convert its contents to a Vec.
    pub fn from_file_into_vec<P: AsRef<Path>>(code: u32, p: P) -> crate::Result<Vec<Day>> {
        Ok(std::fs::read(p)?
            .chunks_exact(32)
            .map(|b| Self::from_bytes(code, b))
            .collect())
    }

    /// Date in `%Y-%m-%d` format
    pub fn date_string(&self) -> String {
        crate::bytes_helper::date_string(self.date)
    }

    /// Date in `[year, month, day]` format
    pub fn ymd_arr(&self) -> [u32; 3] {
        let x = self.date;
        [x / 10000, x % 10000 / 100, x % 10000 % 100]
    }

    /// Date in chrono format for serialization or date calculations
    pub fn ymd(&self) -> chrono::naive::NaiveDate {
        let [y, m, d] = self.ymd_arr();
        chrono::naive::NaiveDate::from_ymd_opt(y as i32, m, d).unwrap()
    }
}
