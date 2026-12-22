use std::usize;

#[derive(Debug, Clone, Copy)]
pub enum NumLog {
    None,
    Title(&'static str),
    S(&'static str),
    Key(&'static str),
    SIS(&'static str, i64, &'static str),
    SI(&'static str, i64),
    I(i64),
    F(&'static str, f64),
}

impl NumLog {
    pub fn get_title(&self) -> &'static str {
        match self {
            NumLog::None | NumLog::I(_) => "",
            NumLog::Key(s)
            | NumLog::Title(s)
            | NumLog::S(s)
            | NumLog::SI(s, _)
            | NumLog::SIS(s, _, _)
            | NumLog::F(s, _) => s,
        }
    }
}

impl Default for NumLog {
    fn default() -> Self {
        NumLog::None
    }
}

impl std::fmt::Display for NumLog {
    fn fmt(&self, format: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            NumLog::None => write!(format, ""),
            NumLog::Title(s) => write!(format, "{s}; "),
            NumLog::S(s) => write!(format, "{s}"),
            NumLog::Key(s) => write!(format, "{s}: "),
            NumLog::SIS(s1, i, s2) => write!(format, "{s1}{i}{s2} "),
            NumLog::I(i) => write!(format, "{i}, "),
            NumLog::SI(s, v) => write!(format, "{s}: {v}, "),
            NumLog::F(s, v) => write!(format, "{s}: {v:.2}, "),
        }
    }
}

#[derive(Debug, Clone, Copy)]
pub struct NumLogs<const L: usize> {
    num_log: [NumLog; L],
    index: usize,
}

impl<const L: usize> Default for NumLogs<L> {
    fn default() -> Self {
        Self {
            num_log: [NumLog::default(); L],
            index: 0,
        }
    }
}

impl<const L: usize> NumLogs<L> {
    pub fn new(title: &'static str) -> Self {
        let mut r = [Default::default(); L];
        r[0] = NumLog::Title(title);
        return Self {
            num_log: r,
            index: 1,
        };
    }

    pub fn get_title(&self) -> &'static str {
        self.num_log[0].get_title()
    }

    pub fn is_empty(&self) -> bool {
        self.index == 1
    }

    pub fn len(&self) -> usize {
        self.index
    }

    pub fn clear(&mut self) {
        self.index = 1;
    }

    pub fn add_s(&mut self, s: &'static str) -> &mut Self {
        self.num_log[self.index] = NumLog::S(s);
        self.index += 1;
        self
    }

    pub fn add_s_arr<const ARR_LEN: usize>(&mut self, s_arr: [&'static str; ARR_LEN]) -> &mut Self {
        for ele in s_arr {
            self.add_s(ele);
        }
        self
    }

    pub fn add_key(&mut self, s: &'static str) -> &mut Self {
        self.num_log[self.index] = NumLog::Key(s);
        self.index += 1;
        self
    }

    pub fn add_sis(&mut self, s: &'static str, i: impl NumTrait, s2: &'static str) -> &mut Self {
        self.num_log[self.index] = NumLog::SIS(s, i.num(), s2);
        self.index += 1;
        self
    }

    pub fn add_i(&mut self, i: impl NumTrait) -> &mut Self {
        self.num_log[self.index] = NumLog::I(i.num());
        self.index += 1;
        self
    }

    pub fn add_si(&mut self, s: &'static str, i: impl NumTrait) -> &mut Self {
        self.num_log[self.index] = NumLog::SI(s, i.num());
        self.index += 1;
        self
    }

    pub fn add_f(&mut self, s: &'static str, f: f64) -> &mut Self {
        self.num_log[self.index] = NumLog::F(s, f);
        self.index += 1;
        self
    }
}

impl<const L: usize> std::fmt::Display for NumLogs<L> {
    fn fmt(&self, format: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let mut s = String::new();
        let mut is_s = false;
        for i in 0..self.index {
            if let NumLog::S(_) = &self.num_log[i] {
                is_s = true;
            } else if is_s {
                is_s = false;
                s.push_str(", ");
            }
            s.push_str(&self.num_log[i].to_string());
        }
        write!(format, "{}", s.trim_end_matches(", "))?;
        Ok(())
    }
}

pub trait NumTrait {
    fn num(self) -> i64;
}

impl NumTrait for i64 {
    fn num(self) -> i64 {
        self
    }
}

impl NumTrait for i128 {
    fn num(self) -> i64 {
        self as i64
    }
}

impl NumTrait for i32 {
    fn num(self) -> i64 {
        self as i64
    }
}

impl NumTrait for usize {
    fn num(self) -> i64 {
        self as i64
    }
}

       
           
                                                      
            
                               
                      
                        
                           
                       
                 
                 
                 
                                   
                                       
 
