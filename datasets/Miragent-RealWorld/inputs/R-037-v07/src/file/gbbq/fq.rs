use super::Gbbq;
use crate::file::day::Day;

#[derive(serde::Deserialize, Debug, Clone)]
pub struct Factor {
    pub date: String,
    pub code: String,
    #[serde(rename(deserialize = "close"))]
    pub preclose: f64,
    pub factor: f64,
}

impl Factor {
    /// Calculate today's adjustment factor from the previous close, the closing (latest) price and the previous day's factor.
    #[inline]
    pub fn compute_factor(&self, close: f64) -> f64 {
        self.factor * (close / self.preclose)
    }
}

#[derive(Debug, Clone, Copy)]
pub struct Fq {
    pub code: u32,
    /// Year, month and day
    pub date: u32,
    pub factor: f64,
    pub close: f64,
    pub preclose: f64,
    pub trading: bool,
    pub xdxr: bool,
}

impl Fq {
    /// Calculate price adjustments starting on the listing date.
    ///
    /// ## Notes
    /// 1. The factor on the listing date is 1. Discard ex-dates before listing,
    ///    as for #000001# and #601975#.
    /// 2. Debug builds check the counts of trading days and ex-dates after parsing.
    pub fn new(days: impl ExactSizeIterator<Item = Day> + Clone, g1: &[Gbbq]) -> Option<Vec<Fq>> {
        let count = days.len();
        let mut fqs: Vec<Fq> = Vec::with_capacity(count + 128);
        let mut preclose = days.clone().next()?.close as f64;
        let mut factor = 1.;
        let mut gbbq = g1.iter();
        let mut xdxr = gbbq.next()?;
        let mut last = false;
        let mut first = 0usize;

        for (i, d) in days.enumerate() {
            while !last && d.date > xdxr.date {
                // A trading suspension or other delay can push the next trading day past the ex-date.
                if i == 0 {
                    // Keep the factor at 1 on the listing date.
                    first += 1;
                } else {
                    fqs.push(Self::_0(d, xdxr, preclose, &mut factor, false, true));
                }
                if let Some(x) = gbbq.next() {
                    xdxr = x;
                } else if !last {
                    last = true;
                }
            }
            if d.date == xdxr.date {
                // A trading day that falls on an ex-date.
                fqs.push(Self::_0(d, xdxr, preclose, &mut factor, true, true));
                if let Some(x) = gbbq.next() {
                    xdxr = x;
                } else if !last {
                    last = true;
                }
            } else if d.date < xdxr.date || last {
                // A trading day before the next ex-date or on the last ex-date.
                fqs.push(Self::_0(d, xdxr, preclose, &mut factor, true, false));
            }
            preclose = d.close as f64;
        }

        // Check both conditions to verify that all data was parsed correctly.
        debug_assert_eq!(
            count,
            fqs.iter().filter(|f| f.trading).count(),
            "{} \u{4ea4}\u{6613}\u{65e5}\u{5929}\u{6570}\u{4e0d}\u{6b63}\u{786e}", // Unexpected number of trading days.
            g1[0].code
        );
        debug_assert_eq!(
            if g1.last().unwrap().date <= fqs.last().unwrap().date {
                g1.len()
            } else {
                // The latest date in gbbq is later than the latest date in the day file.
                g1.iter()
                    .take_while(|g| g.date <= fqs.last().unwrap().date)
                    .count()
            },
            fqs.iter().filter(|f| f.xdxr).count() + first,
            "{} \u{9664}\u{6743}\u{9664}\u{606f}\u{65e5}\u{5929}\u{6570}\u{4e0d}\u{6b63}\u{786e}\u{ff1a}\nleft: {:?}\nright: {:?}", // Unexpected number of ex-rights and ex-dividend dates.
            g1[0].code,
            g1,
            fqs.iter().filter(|f| f.xdxr).collect::<Vec<_>>()
        );

        Some(fqs)
    }

    pub fn concat(
        days: impl ExactSizeIterator<Item = Day> + Clone,
        g1: &[Gbbq],
        mut preclose: f64,
        mut factor: f64,
    ) -> Option<Vec<Fq>> {
        let count = days.len();
        let mut fqs: Vec<Fq> = Vec::with_capacity(count + 128);
        let mut gbbq = g1.iter();
        let mut xdxr = gbbq.next()?;
        let mut last = false;

        for d in days {
            while !last && d.date > xdxr.date {
                // A trading suspension or other delay can push the next trading day past the ex-date.
                // fqs.push(Self::_0(d, xdxr, preclose, &mut factor, false, true));
                if let Some(x) = gbbq.next() {
                    xdxr = x;
                } else if !last {
                    last = true;
                }
            }
            if d.date == xdxr.date {
                // A trading day that falls on an ex-date.
                fqs.push(Self::_0(d, xdxr, preclose, &mut factor, true, true));
                if let Some(x) = gbbq.next() {
                    xdxr = x;
                } else if !last {
                    last = true;
                }
            } else if d.date < xdxr.date || last {
                // A trading day before the next ex-date or on the last ex-date.
                fqs.push(Self::_0(d, xdxr, preclose, &mut factor, true, false));
            }
            preclose = d.close as f64;
        }

        // Check both conditions to verify that all data was parsed correctly.
        debug_assert_eq!(
            count,
            fqs.iter().filter(|f| f.trading).count(),
            "{} \u{4ea4}\u{6613}\u{65e5}\u{5929}\u{6570}\u{4e0d}\u{6b63}\u{786e}", // Unexpected number of trading days.
            g1[0].code
        );
        debug_assert_eq!(
            g1.iter()
                .filter(
                    |g| g.date >= fqs.first().unwrap().date && g.date <= fqs.last().unwrap().date
                )
                .count(),
            fqs.iter().filter(|f| f.xdxr).count(),
            "{} \u{9664}\u{6743}\u{9664}\u{606f}\u{65e5}\u{5929}\u{6570}\u{4e0d}\u{6b63}\u{786e}\u{ff1a}\nleft: {:?}\nright: {:?}", // Unexpected number of ex-rights and ex-dividend dates.
            g1[0].code,
            g1,
            fqs.iter().filter(|f| f.xdxr).collect::<Vec<_>>()
        );

        Some(fqs)
    }

    pub fn no_gbbq(days: impl ExactSizeIterator<Item = Day> + Clone) -> Option<Vec<Fq>> {
        let mut preclose = days.clone().next()?.close as f64;
        let mut factor = 1.;
        Some(
            days.map(|d| {
                let close = d.close as f64;
                factor *= close / preclose;
                let fq = Self {
                    close,
                    factor,
                    preclose,
                    trading: true,
                    xdxr: false,
                    code: d.code,
                    date: d.date,
                };
                preclose = close;
                fq
            })
            .collect(),
        )
    }

    #[inline]
    fn _0(d: Day, g: &Gbbq, preclose: f64, factor: &mut f64, trading: bool, xdxr: bool) -> Self {
        let [preclose, close, pct] = g.compute_pre_pct(d.close, preclose, xdxr);
        *factor *= pct;
        // println!("d.date: {},factor: {},d.close: {}preclose: {},pct: {}trading: {},xdxr: {}",
        //          d.date, factor, d.close, preclose, pct, trading, xdxr);
        Self {
            close,
            preclose,
            trading,
            xdxr,
            code: d.code,
            date: d.date,
            factor: *factor,
        }
    }
}
