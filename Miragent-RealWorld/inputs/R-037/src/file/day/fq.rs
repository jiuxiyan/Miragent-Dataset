use crate::{
    file::gbbq::{Factor, Fq, Gbbq},
    Error::Custom,
    Result,
};
use std::path::Path;

/// Volume is measured in lots here. TongdaXin and exchange data use individual shares.
#[derive(Debug, Clone, serde::Serialize)]
pub struct Day {
    pub date: String,
    pub code: String,
    pub open: f32,
    pub high: f32,
    pub low: f32,
    pub close: f32,
    pub amount: f32,
    pub vol: f32,
    pub preclose: f64,
    pub factor: f64,
}

impl Day {
    pub fn new(code: u32, p: impl AsRef<Path>, gbbqs: Option<&[Gbbq]>) -> Result<Vec<Self>> {
        let raw = std::fs::read(p)?;
        let days = raw
            .chunks_exact(32)
            .map(|b| super::Day::from_bytes(code, b));
        let fq = gbbqs
            .map(|g| Fq::new(days.clone(), g))
            .unwrap_or(Fq::no_gbbq(days.clone()))
            .ok_or(Custom("\u{590d}\u{6743}\u{5931}\u{8d25}"))? // Price adjustment failed.
            .into_iter()
            .filter(|d| d.trading);
        Ok(days
            .zip(fq)
            .map(|(d, f)| Self {
                date: crate::bytes_helper::date_string(d.date),
                code: format!("{:06}", d.code),
                open: d.open,
                high: d.high,
                low: d.low,
                close: d.close,
                amount: d.amount,
                vol: d.vol as f32 / 100.,
                preclose: f.preclose,
                factor: f.factor,
            })
            .collect())
    }

    pub fn concat(
        code: u32,
        p: impl AsRef<Path>,
        gbbqs: Option<&[Gbbq]>,
        f: Option<&Factor>,
    ) -> Result<Vec<Self>> {
        let raw = std::fs::read(p)?;
        let days = raw
            .chunks_exact(32)
            .map(|b| super::Day::from_bytes(code, b));
        let (preclose, factor) = f.map(|f| (f.preclose, f.factor)).unwrap_or((
            days.clone()
                .next()
                .ok_or(Custom("\u{521d}\u{59cb}\u{5316}\u{524d}\u{6536}\u{76d8}\u{4ef7}\u{5931}\u{8d25}"))? // Could not initialize the previous closing price.
                .close as f64,
            1.,
        ));
        let fq = gbbqs
            .map(|g| Fq::concat(days.clone(), g, preclose, factor))
            .unwrap_or(Fq::no_gbbq(days.clone()))
            .ok_or(Custom("\u{590d}\u{6743}\u{5931}\u{8d25}"))? // Price adjustment failed.
            .into_iter()
            .filter(|d| d.trading);
        Ok(days
            .zip(fq)
            .map(|(d, f)| Self {
                date: crate::bytes_helper::date_string(d.date),
                code: format!("{:06}", d.code),
                open: d.open,
                high: d.high,
                low: d.low,
                close: d.close,
                amount: d.amount,
                vol: d.vol as f32 / 100.,
                preclose: f.preclose,
                factor: f.factor,
            })
            .collect())
    }
}
