use crate::bytes_helper::u16_from_le_bytes;
use log::trace;
use std::{
    io::{BufReader, Read, Result, Write},
    net::{SocketAddr, TcpStream},
    time::Duration,
};

#[macro_use]
            
                     

mod basic;
pub use basic::*;

pub mod helper;
pub mod ip;

pub mod stock;

/// Buffer data read from a TcpStream.
pub type BufTcp = BufReader<TcpStream>;

/// A wrapper around a TCP connection.
#[derive(Debug)]
pub struct Tcp {
    stream: TcpStream,
    buffer: BufTcp,
    recv: [u8; RECV_SIZE],
}

impl Tcp {
    /// Three test packets have been sent.
    pub fn new() -> Result<Self> {
        let (stream, buffer, recv) = tcpstream()?;
        let mut tcp = Self {
            stream,
            buffer,
            recv,
        };
        send_packs(&mut tcp, false)?;
        Ok(tcp)
    }

    /// Three test packets have been sent.
    pub fn new_with_ip(ip: &SocketAddr) -> Result<Self> {
        let (stream, buffer, recv) = tcpstream_ip(ip)?;
        let mut tcp = Self {
            stream,
            buffer,
            recv,
        };
        send_packs(&mut tcp, false)?;
        Ok(tcp)
    }

    /// Send and receive bytes. Parse the received bytes separately, as in [`Tdx::parse`].
    ///
    /// Return the numbers of bytes sent and read.
    ///
    /// The read count measures only the bytes read so far.
    /// Each response starts with a 16-byte read, so the second tuple element should be 16.
    pub fn send_recv(&mut self, send: &[u8]) -> Result<(usize, usize)> {
        Ok((self.stream.write(send)?, self.buffer.read(&mut self.recv)?))
    }

    pub fn into_inner(self) -> (TcpStream, BufTcp, [u8; RECV_SIZE]) {
        (self.stream, self.buffer, self.recv)
    }

    pub fn get_ref(&self) -> (&TcpStream, &BufTcp, &[u8]) {
        (&self.stream, &self.buffer, &self.recv)
    }

    pub fn get_ref_recv(&self) -> &[u8] {
        &self.recv
    }
}

pub trait Tdx {
    /// Bytes to send. Each request consists of two parts.
    /// 1. Fixed default bytes, usually in the first half.
    /// 2. Query-specific bytes, usually in the second half.
    ///
    /// [`Tdx::SEND`] provides a valid default request that yields a parseable response,
    /// though the data may vary between responses.
    /// For example, the same daily bar request sent after the close may yield different data on the next trading day.
    ///
    /// Incorrect request bytes will elicit no response.
    /// For example, if a read timeout is set, an unanswered request returns a
    /// [`WouldBlock` error][`std::io::ErrorKind::WouldBlock`].
    ///
    /// See the `SEND` documentation in each implementation of the Tdx trait for the byte layout.
    const SEND: &'static [u8];
    /// Describe the purpose of this TCP connection for logging.
    const TAG: &'static str;
    /// Request length in bytes. Each request type has a known length, defaulting to the length of [`Tdx::SEND`].
    const LEN: usize = Self::SEND.len();
    type Item: ?Sized;

    /// Actual bytes to send.
    fn send(&mut self) -> &[u8];

    /// Response bytes. The response length is unknown in advance.
    fn recv(&mut self, tcp: &mut Tcp) -> Result<Vec<u8>> {
        send_recv_decompress(tcp, self.send(), Self::TAG)
    }

    /// Parse the response bytes.
    fn parse(&mut self, response: Vec<u8>);

    /// Read and parse the response bytes and return the parsed data.
    fn recv_parsed(&mut self, tcp: &mut Tcp) -> Result<&Self::Item> {
        let response = self.recv(tcp)?;
        self.parse(response);
        Ok(self.result())
    }

    /// The parsed result may be a reference or an owned value.
    fn result(&self) -> &Self::Item;
}

/// This function performs three steps.
/// 1. Receive the response bytes and check the payload length in debug builds.
/// 2. Use the compressed and uncompressed lengths in the response to decompress the data.
/// 3. Consume the buffered bytes so the next read gets fresh data, then return the payload.
///
/// The payload contains the useful information in the response.
pub fn send_recv_decompress(tcp: &mut Tcp, send: &[u8], tag: &str) -> Result<Vec<u8>> {
    let (mut buf, deflate_size, inflate_size) = send_recv(tcp, send, tag)?;

    if deflate_size != inflate_size {
        buf = miniz_oxide::inflate::decompress_to_vec_zlib(&buf).unwrap();
        trace!("\u{89e3}\u{538b}\u{540e}\u{6570}\u{636e}\u{ff1a}\n{:?}\n", buf); // Decompressed data.
        debug_assert_eq!(buf.len(), inflate_size as usize);
    } else {
        trace!("\u{65e0}\u{9700}\u{89e3}\u{538b}\n"); // No decompression needed.
    };

    Ok(buf)
}

// Only the first 16 bytes (TCP_RECV_SIZE) have been read,
// so consume the remaining bytes in the internal buffer.
// Otherwise the next read will return unread bytes from this response.
// Without BufReader, read the rest of the bytes manually.
// Write::flush does nothing on TcpStream, so there is no need to call it.
pub fn send_recv(tcp: &mut Tcp, send: &[u8], tag: &str) -> Result<(Vec<u8>, u16, u16)> {
    tcp.send_recv(send)?;
    trace!("{}\nsend: {:?}\nrecv[16B]: {:?}", tag, send, tcp);

    let deflate_size = u16_from_le_bytes(&tcp.recv, 12); // Compressed length in the response
    let mut buf = vec![0; deflate_size as usize];
    tcp.buffer.read_exact(&mut buf)?;

    let inflate_size = u16_from_le_bytes(&tcp.recv, 14); // Uncompressed length in the response
    #[rustfmt::skip]
    trace!("\n\u{89e3}\u{538b}\u{524d}\u{ff1a}#{:?}# -> {}\u{ff0c}\u{89e3}\u{538b}\u{540e}\u{ff1a}#{:?}# -> {}\n\u{5269}\u{4f59}\u{6570}\u{636e}\u{ff08}\u{5373}\u{89e3}\u{538b}\u{524d}\u{ff09}\u{ff1a}{:x?}\n", // Compare compressed and decompressed data and show the remaining input.
           &tcp.recv[12..14], deflate_size, &tcp.recv[14..16], inflate_size, buf);

    Ok((buf, deflate_size, inflate_size))
}

/// Default timeout.
pub const TIMEOUT: Duration = Duration::from_millis(100);

/// Open a TCP stream with a 100 ms timeout.
/// TODO: Use a fixed address, a random one or the fastest one?
pub fn tcpstream() -> Result<(TcpStream, BufTcp, [u8; RECV_SIZE])> {
    tcpstream_ip(&ip::STOCK_IP[0])
}

/// Open a TCP stream with a 100 ms timeout.
pub fn tcpstream_ip(ip: &SocketAddr) -> Result<(TcpStream, BufTcp, [u8; RECV_SIZE])> {
    let stream = TcpStream::connect_timeout(ip, TIMEOUT)?;
    stream.set_read_timeout(Some(TIMEOUT))?;
    stream.set_write_timeout(Some(TIMEOUT))?;
    let recv = [0; RECV_SIZE];
    let buffer = BufReader::new(stream.try_clone()?);
    Ok((stream, buffer, recv))
}
