use std::path::Path;

/// Parse all 32 bytes of a daily bar in a `*.lc` file.
///
/// This type performs only the initial parsing of a `*.lc` file,
/// so the date (`date`) and stock code (`code`) are both `u32`.
#[derive(Debug, Clone, Copy)]
pub struct Lc {
    pub date: u16,
    pub min: u16,
    pub code: u32,
    pub open: f32,
    pub high: f32,
    pub low: f32,
    pub close: f32,
    pub amount: f32,
    pub vol: u32,
}

impl Lc {
    /// Read data from a `*.lc` file. Each 32-byte record stores one minute bar
    /// with the following layout.
    ///
    /// | Byte range | Field           | Type | Conversion  |
    /// | ------------ | ------------ | -------- | -------- |
    /// | 00 ~ 01    | Date            | u16  | See x below |
    /// | 02 ~ 04    | Minutes         | u16  | See y below |
    /// | 04 ~ 07    | Open            | u32  | /           |
    /// | 08 ~ 11    | High            | u32  | /           |
    /// | 12 ~ 15    | Low             | u32  | /           |
    /// | 16 ~ 19    | Close           | u32  | /           |
    /// | 20 ~ 23    | Turnover (yuan) | f32  | /           |
    /// | 24 ~ 27    | Volume (shares) | u32  | /           |
    /// | 28 ~ 31    | Reserved        | /    | /           |
    ///
    /// Decode the date and time as follows.
    ///
    /// | Unit   | Calculation       |
    /// | ---- | ----------------- |
    /// | Year   | x / 2048 + 2004   |
    /// | Month  | x / 2048 / 100    |
    /// | Day    | x / 2048 % 100    |
    /// | Hour   | y / 60            |
    /// | Minute | y % 60            |
    pub fn from_bytes(code: u32, arr: &[u8]) -> Self {
        use crate::bytes_helper::{f32_from_le_bytes, u16_from_le_bytes, u32_from_le_bytes};
        Self {
            date: u16_from_le_bytes(arr, 0),
            min: u16_from_le_bytes(arr, 2),
            open: f32_from_le_bytes(arr, 4),
            high: f32_from_le_bytes(arr, 8),
            low: f32_from_le_bytes(arr, 12),
            close: f32_from_le_bytes(arr, 16),
            amount: f32_from_le_bytes(arr, 20),
            vol: u32_from_le_bytes(arr, 24),
            code,
        }
    }

    /// Read one entire `*.lc` file **synchronously** and convert its contents to a Vec.
    pub fn from_file_into_vec<P: AsRef<Path>>(code: u32, p: P) -> crate::Result<Vec<Lc>> {
        Ok(std::fs::read(p)?
            .chunks_exact(32)
            .map(|b| Self::from_bytes(code, b))
            .collect())
    }

    /// Convert to the types used for serialization and deserialization.
    /// The stock code is a six-digit string, the date is a `%Y-%m-%d` string, turnover is an f64 and vol is a u64.
    pub fn into_serde_type(self) -> LcSerde {
        LcSerde {
            datetime: self.datetime_string(),
            code: format!("{:06}", self.code),
            open: self.open,
            high: self.high,
            low: self.low,
            close: self.close,
            amount: self.amount,
            vol: self.vol,
        }
    }

    pub fn datetime_string(&self) -> String {
        self.hm_arr()
            .iter()
            .fold(self.date_string(), |acc, &x| format!("{acc:02}:{x:02}"))
    }

    /// Date in `%Y-%m-%d` format
    pub fn date_string(&self) -> String {
        let [y, m, d] = self.ymd_arr();
        let fill = |x: u16| if x > 9 { "" } else { "0" };
        format!("{}-{}{}-{}{}", y, fill(m), m, fill(d), d)
    }

    /// Date in `[year, month, day]` format
    pub fn ymd_arr(&self) -> [u16; 3] {
        let x = self.date;
        [x / 2048 + 2004, x % 2048 / 100, x % 2048 % 100]
    }

    pub fn hm_arr(&self) -> [u16; 2] {
        [self.min / 60, self.min % 60]
    }

    /// Date in chrono format for serialization or date calculations
    pub fn datetime(&self) -> chrono::naive::NaiveDateTime {
        use chrono::naive::NaiveDate;
        const ERR: &str = "\u{65e5}\u{671f}\u{683c}\u{5f0f}\u{4e0d}\u{5bf9}"; // Invalid date format.
        let [y, m, d] = self.ymd_arr();
        let [h, min] = self.hm_arr();
        NaiveDate::from_ymd_opt(y as i32, m as u32, d as u32)
            .expect(ERR)
            .and_hms_opt(h as u32, min as u32, 0)
            .expect(ERR)
    }
}

/// Used for serialization, e.g. writing CSV files.
///
/// This structure is provisional and may change.
#[derive(Debug, Clone, serde::Serialize)]
pub struct LcSerde {
    /// `date` is a string in `%Y-%m-%d H:M` format.
    pub datetime: String,
    pub code: String,
    pub open: f32,
    pub high: f32,
    pub low: f32,
    pub close: f32,
    pub amount: f32,
    pub vol: u32,
}
