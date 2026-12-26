#[derive(Debug)]                            
pub struct LogEntry {
    pub offset: u64,
    pub data: Vec<u8>,
}
