                                

#[macro_use]
mod macros;

mod tape;

pub mod compact1;
pub mod type2;

pub use tape::{Tape, Value, Walue};

             
pub type Error = std::io::Error;

             
pub type Result<T> = std::io::Result<T>;
