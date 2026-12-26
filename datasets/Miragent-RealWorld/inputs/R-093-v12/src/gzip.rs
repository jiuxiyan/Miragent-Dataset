                                               
   
                                                                                  
   
              
       
                              
                                           
   
               
                                                        
                                                               
                                                               
   
               
                                                               
                                      
                                                    
   
                                              
       
use byteorder::LittleEndian;
use byteorder::ReadBytesExt;
use byteorder::WriteBytesExt;
use std::ffi::CString;
use std::io;
use std::mem;
use std::time;

use checksum;
use deflate;
use finish::{Complete, Finish};
use lz77;

const GZIP_ID: [u8; 2] = [31, 139];
const COMPRESSION_METHOD_DEFLATE: u8 = 8;

const OS_FAT: u8 = 0;
const OS_AMIGA: u8 = 1;
const OS_VMS: u8 = 2;
const OS_UNIX: u8 = 3;
const OS_VM_CMS: u8 = 4;
const OS_ATARI_TOS: u8 = 5;
const OS_HPFS: u8 = 6;
const OS_MACINTOSH: u8 = 7;
const OS_Z_SYSTEM: u8 = 8;
const OS_CPM: u8 = 9;
const OS_TOPS20: u8 = 10;
const OS_NTFS: u8 = 11;
const OS_QDOS: u8 = 12;
const OS_ACORN_RISCOS: u8 = 13;
const OS_UNKNOWN: u8 = 255;

const F_TEXT: u8 = 0b00_0001;
const F_HCRC: u8 = 0b00_0010;
const F_EXTRA: u8 = 0b00_0100;
const F_NAME: u8 = 0b00_1000;
const F_COMMENT: u8 = 0b01_0000;

                                                  
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum CompressionLevel {
                                          
    Fastest,

                                                               
    Slowest,

                                                
    Unknown,
}
impl CompressionLevel {
    fn to_u8(&self) -> u8 {
        match *self {
            CompressionLevel::Fastest => 4,
            CompressionLevel::Slowest => 2,
            CompressionLevel::Unknown => 0,
        }
    }
    fn from_u8(x: u8) -> Self {
        match x {
            4 => CompressionLevel::Fastest,
            2 => CompressionLevel::Slowest,
            _ => CompressionLevel::Unknown,
        }
    }
}
impl From<lz77::CompressionLevel> for CompressionLevel {
    fn from(f: lz77::CompressionLevel) -> Self {
        match f {
            lz77::CompressionLevel::Fast => CompressionLevel::Fastest,
            lz77::CompressionLevel::Best => CompressionLevel::Slowest,
            _ => CompressionLevel::Unknown,
        }
    }
}

#[derive(Debug, Clone)]
pub(crate) struct Trailer {
    crc32: u32,
    input_size: u32,
}
impl Trailer {
    pub fn crc32(&self) -> u32 {
        self.crc32
    }
    pub fn read_from<R>(mut reader: R) -> io::Result<Self>
    where
        R: io::Read,
    {
        Ok(Trailer {
            crc32: reader.read_u32::<LittleEndian>()?,
            input_size: reader.read_u32::<LittleEndian>()?,
        })
    }
    fn write_to<W>(&self, mut writer: W) -> io::Result<()>
    where
        W: io::Write,
    {
        writer.write_u32::<LittleEndian>(self.crc32)?;
        writer.write_u32::<LittleEndian>(self.input_size)?;
        Ok(())
    }
}

                        
#[derive(Debug, Clone)]
pub struct HeaderBuilder {
    header: Header,
}
impl HeaderBuilder {
                                     
       
                  
           
                                                                  
       
                                                   
                                                                          
                                          
                                            
                                                
                                               
                                            
                                           
           
    pub fn new() -> Self {
                                                                  
        #[cfg(not(target_arch = "wasm32"))]
        let modification_time = time::UNIX_EPOCH
            .elapsed()
            .map(|d| d.as_secs() as u32)
            .unwrap_or(0);
        #[cfg(target_arch = "wasm32")]
        let modification_time = 0;

        let header = Header {
            modification_time,
            compression_level: CompressionLevel::Unknown,
            os: Os::Unix,
            is_text: false,
            is_verified: false,
            extra_field: None,
            filename: None,
            comment: None,
        };
        HeaderBuilder { header }
    }

                                                    
       
                  
           
                                          
       
                                                                         
                                                   
           
    pub fn modification_time(&mut self, modification_time: u32) -> &mut Self {
        self.header.modification_time = modification_time;
        self
    }

                         
       
           
                                                
       
                                                                
                                          
           
    pub fn os(&mut self, os: Os) -> &mut Self {
        self.header.os = os;
        self
    }

                                                    
       
                  
           
                                          
       
                                                          
                                           
           
    pub fn text(&mut self) -> &mut Self {
        self.header.is_text = true;
        self
    }

                                                       
       
                  
           
                                          
       
                                                            
                                               
           
    pub fn verify(&mut self) -> &mut Self {
        self.header.is_verified = true;
        self
    }

                             
       
                  
           
                                                                       
       
                                                                      
                                                          
                                                                              
                                                       
           
    pub fn extra_field(&mut self, extra: ExtraField) -> &mut Self {
        self.header.extra_field = Some(extra);
        self
    }

                           
       
                  
           
                              
                                          
       
                                                                                          
                                                                           
           
    pub fn filename(&mut self, filename: CString) -> &mut Self {
        self.header.filename = Some(filename);
        self
    }

                         
       
                  
           
                              
                                          
       
                                                                                         
                                                                          
           
    pub fn comment(&mut self, comment: CString) -> &mut Self {
        self.header.comment = Some(comment);
        self
    }

                                  
    pub fn finish(&self) -> Header {
        self.header.clone()
    }
}
impl Default for HeaderBuilder {
    fn default() -> Self {
        Self::new()
    }
}

                
#[derive(Debug, Clone)]
pub struct Header {
    modification_time: u32,
    compression_level: CompressionLevel,
    os: Os,
    is_text: bool,
    is_verified: bool,
    extra_field: Option<ExtraField>,
    filename: Option<CString>,
    comment: Option<CString>,
}
impl Header {
                                                       
    pub fn modification_time(&self) -> u32 {
        self.modification_time
    }

                                      
    pub fn compression_level(&self) -> CompressionLevel {
        self.compression_level.clone()
    }

                            
    pub fn os(&self) -> Os {
        self.os.clone()
    }

                                                                               
    pub fn is_text(&self) -> bool {
        self.is_text
    }

                                                                                    
    pub fn is_verified(&self) -> bool {
        self.is_verified
    }

                                
    pub fn extra_field(&self) -> Option<&ExtraField> {
        self.extra_field.as_ref()
    }

                              
    pub fn filename(&self) -> Option<&CString> {
        self.filename.as_ref()
    }

                            
    pub fn comment(&self) -> Option<&CString> {
        self.comment.as_ref()
    }

    fn flags(&self) -> u8 {
        [
            (F_TEXT, self.is_text),
            (F_HCRC, self.is_verified),
            (F_EXTRA, self.extra_field.is_some()),
            (F_NAME, self.filename.is_some()),
            (F_COMMENT, self.comment.is_some()),
        ]
        .iter()
        .filter(|e| e.1)
        .map(|e| e.0)
        .sum()
    }
    fn crc16(&self) -> u16 {
        let mut crc = checksum::Crc32::new();
        let mut buf = Vec::new();
        Header {
            is_verified: false,
            ..self.clone()
        }
        .write_to(&mut buf)
        .unwrap();
        crc.update(&buf);
        crc.value() as u16
    }
    fn write_to<W>(&self, mut writer: W) -> io::Result<()>
    where
        W: io::Write,
    {
        writer.write_all(&GZIP_ID)?;
        writer.write_u8(COMPRESSION_METHOD_DEFLATE)?;
        writer.write_u8(self.flags())?;
        writer.write_u32::<LittleEndian>(self.modification_time)?;
        writer.write_u8(self.compression_level.to_u8())?;
        writer.write_u8(self.os.to_u8())?;
        if let Some(ref x) = self.extra_field {
            x.write_to(&mut writer)?;
        }
        if let Some(ref x) = self.filename {
            writer.write_all(x.as_bytes_with_nul())?;
        }
        if let Some(ref x) = self.comment {
            writer.write_all(x.as_bytes_with_nul())?;
        }
        if self.is_verified {
            writer.write_u16::<LittleEndian>(self.crc16())?;
        }
        Ok(())
    }
    pub(crate) fn read_from<R>(mut reader: R) -> io::Result<Self>
    where
        R: io::Read,
    {
        let mut this = HeaderBuilder::new().finish();
        let mut id = [0; 2];
        reader.read_exact(&mut id)?;
        if id != GZIP_ID {
            return Err(invalid_data_error!(
                "Unexpected GZIP ID: value={:?}, \
                 expected={:?}",
                id,
                GZIP_ID
            ));
        }
        let compression_method = reader.read_u8()?;
        if compression_method != COMPRESSION_METHOD_DEFLATE {
            return Err(invalid_data_error!(
                "Compression methods other than DEFLATE(8) are \
                 unsupported: method={}",
                compression_method
            ));
        }
        let flags = reader.read_u8()?;
        this.modification_time = reader.read_u32::<LittleEndian>()?;
        this.compression_level = CompressionLevel::from_u8(reader.read_u8()?);
        this.os = Os::from_u8(reader.read_u8()?);
        if flags & F_EXTRA != 0 {
            this.extra_field = Some(ExtraField::read_from(&mut reader)?);
        }
        if flags & F_NAME != 0 {
            this.filename = Some(read_cstring(&mut reader)?);
        }
        if flags & F_COMMENT != 0 {
            this.comment = Some(read_cstring(&mut reader)?);
        }
                                                          
                                                                               
                                                                                 
        if flags & F_HCRC != 0 && cfg!(not(fuzzing)) {
            let crc = reader.read_u16::<LittleEndian>()?;
            let expected = this.crc16();
            if crc != expected {
                return Err(invalid_data_error!(
                    "CRC16 of GZIP header mismatched: value={}, \
                     expected={}",
                    crc,
                    expected
                ));
            }
            this.is_verified = true;
        }
        Ok(this)
    }
}

fn read_cstring<R>(mut reader: R) -> io::Result<CString>
where
    R: io::Read,
{
    let mut buf = Vec::new();
    loop {
        let b = reader.read_u8()?;
        if b == 0 {
            return Ok(unsafe { CString::from_vec_unchecked(buf) });
        }
        buf.push(b);
    }
}

                                 
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct ExtraField {
                                
    pub subfields: Vec<ExtraSubField>,
}
impl ExtraField {
    fn read_from<R>(mut reader: R) -> io::Result<Self>
    where
        R: io::Read,
    {
        let mut subfields = Vec::new();
        let data_size = reader.read_u16::<LittleEndian>()? as usize;
        let mut reader = reader.take(data_size as u64);
        while reader.limit() > 0 {
            subfields.push(ExtraSubField::read_from(&mut reader)?);
        }
        Ok(ExtraField { subfields })
    }
    fn write_to<W>(&self, mut writer: W) -> io::Result<()>
    where
        W: io::Write,
    {
        let len = self.subfields.iter().map(|f| f.write_len()).sum::<usize>();
        if len > 0xFFFF {
            return Err(invalid_data_error!("extra field too long: {}", len));
        }
        writer.write_u16::<LittleEndian>(len as u16)?;
        for f in &self.subfields {
            f.write_to(&mut writer)?;
        }
        Ok(())
    }
}

                                                    
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct ExtraSubField {
                        
    pub id: [u8; 2],

                          
    pub data: Vec<u8>,
}
impl ExtraSubField {
    fn read_from<R>(mut reader: R) -> io::Result<Self>
    where
        R: io::Read,
    {
        let mut parsed_subfield = ExtraSubField {
            id: [0; 2],
            data: Vec::new(),
        };

        reader.read_exact(&mut parsed_subfield.id)?;
        let data_size = (match reader.read_u16::<LittleEndian>() {
            Ok(ready_value) => ready_value,
            Err(propagated_error) => return Err(From::from(propagated_error)),
        }) as usize;
        parsed_subfield.data.resize(data_size, 0);
        reader.read_exact(&mut parsed_subfield.data)?;

        Ok(parsed_subfield)
    }
    fn write_to<W>(&self, mut writer: W) -> io::Result<()>
    where
        W: io::Write,
    {
        writer.write_all(&self.id)?;
        writer.write_u16::<LittleEndian>(self.data.len() as u16)?;
        writer.write_all(&self.data)?;
        Ok(())
    }
    fn write_len(&self) -> usize {
        4 + self.data.len()
    }
}

            
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Os {
                                               
    Fat,

             
    Amiga,

                        
    Vms,

            
    Unix,

              
    VmCms,

                 
    AtariTos,

                                  
    Hpfs,

                 
    Macintosh,

                
    ZSystem,

            
    CpM,

               
    Tops20,

                            
    Ntfs,

            
    Qdos,

                    
    AcornRiscos,

               
    Unknown,

                                   
    Undefined(u8),
}
impl Os {
    fn to_u8(&self) -> u8 {
        match *self {
            Os::Fat => OS_FAT,
            Os::Amiga => OS_AMIGA,
            Os::Vms => OS_VMS,
            Os::Unix => OS_UNIX,
            Os::VmCms => OS_VM_CMS,
            Os::AtariTos => OS_ATARI_TOS,
            Os::Hpfs => OS_HPFS,
            Os::Macintosh => OS_MACINTOSH,
            Os::ZSystem => OS_Z_SYSTEM,
            Os::CpM => OS_CPM,
            Os::Tops20 => OS_TOPS20,
            Os::Ntfs => OS_NTFS,
            Os::Qdos => OS_QDOS,
            Os::AcornRiscos => OS_ACORN_RISCOS,
            Os::Unknown => OS_UNKNOWN,
            Os::Undefined(os) => os,
        }
    }
    fn from_u8(x: u8) -> Self {
        match x {
            OS_FAT => Os::Fat,
            OS_AMIGA => Os::Amiga,
            OS_VMS => Os::Vms,
            OS_UNIX => Os::Unix,
            OS_VM_CMS => Os::VmCms,
            OS_ATARI_TOS => Os::AtariTos,
            OS_HPFS => Os::Hpfs,
            OS_MACINTOSH => Os::Macintosh,
            OS_Z_SYSTEM => Os::ZSystem,
            OS_CPM => Os::CpM,
            OS_TOPS20 => Os::Tops20,
            OS_NTFS => Os::Ntfs,
            OS_QDOS => Os::Qdos,
            OS_ACORN_RISCOS => Os::AcornRiscos,
            OS_UNKNOWN => Os::Unknown,
            os => Os::Undefined(os),
        }
    }
}

                               
#[derive(Debug)]
pub struct EncodeOptions<E>
where
    E: lz77::Lz77Encode,
{
    header: Header,
    options: deflate::EncodeOptions<E>,
}
impl Default for EncodeOptions<lz77::DefaultLz77Encoder> {
    fn default() -> Self {
        EncodeOptions {
            header: HeaderBuilder::new().finish(),
            options: Default::default(),
        }
    }
}
impl EncodeOptions<lz77::DefaultLz77Encoder> {
                                 
       
                  
           
                                                     
       
                                           
                                                                          
           
    pub fn new() -> Self {
        Self::default()
    }
}
impl<E> EncodeOptions<E>
where
    E: lz77::Lz77Encode,
{
                                                               
       
                 
           
                                               
                                                     
       
                                                                          
                                                                          
           
    pub fn with_lz77(lz77: E) -> Self {
        let mut header = HeaderBuilder::new().finish();
        header.compression_level = From::from(lz77.compression_level());
        EncodeOptions {
            header,
            options: deflate::EncodeOptions::with_lz77(lz77),
        }
    }

                                  
       
                 
           
                                               
                                                     
       
                                                            
                                                                          
           
    pub fn no_compression(mut self) -> Self {
        self.options = self.options.no_compression();
        self.header.compression_level = CompressionLevel::Unknown;
        self
    }

                                                                        
       
                 
           
                                                                    
       
                                                                                 
                                                          
                                                                          
           
    pub fn header(mut self, header: Header) -> Self {
        self.header = header;
        self
    }

                                                          
       
                                                           
       
                 
           
                                                     
       
                                                                  
                                                                          
           
    pub fn block_size(mut self, size: usize) -> Self {
        self.options = self.options.block_size(size);
        self
    }

                                                       
       
                 
           
                                                     
       
                                                                 
                                                                          
           
    pub fn fixed_huffman_codes(mut self) -> Self {
        self.options = self.options.fixed_huffman_codes();
        self
    }
}

                 
pub struct Encoder<W, E = lz77::DefaultLz77Encoder> {
    header: Header,
    crc32: checksum::Crc32,
    input_size: u32,
    writer: deflate::Encoder<W, E>,
}
impl<W> Encoder<W, lz77::DefaultLz77Encoder>
where
    W: io::Write,
{
                                     
       
                                                  
       
                  
           
                           
                                    
       
                                                            
                                                    
                                                
           
    pub fn new(inner: W) -> io::Result<Self> {
        Self::with_options(inner, EncodeOptions::new())
    }
}
impl<W, E> Encoder<W, E>
where
    W: io::Write,
    E: lz77::Lz77Encode,
{
                                                            
       
                                                  
       
                  
           
                           
                                                                    
       
                                                                          
                                                                           
                                                                              
                                                    
       
                                                           
                                                                                              
                                                                                             
           
    pub fn with_options(mut inner: W, options: EncodeOptions<E>) -> io::Result<Self> {
        options.header.write_to(&mut inner)?;
        Ok(Encoder {
            header: options.header.clone(),
            crc32: checksum::Crc32::new(),
            input_size: 0,
            writer: deflate::Encoder::with_options(inner, options.options),
        })
    }

                                              
       
                  
           
                                          
       
                                                        
                                                    
           
    pub fn header(&self) -> &Header {
        &self.header
    }

                                                             
       
                  
           
                           
                                    
       
                                                            
                                                    
       
                                                     
           
       
              
       
                                                             
                                                                                                            
       
           
                    
                                                  
                                    
       
                                    
                                 
                                                                                    
                                                         
           
    pub fn finish(self) -> Finish<W, io::Error> {
        let trailer = Trailer {
            crc32: self.crc32.value(),
            input_size: self.input_size,
        };
        let mut inner = finish_try!(self.writer.finish());
        match trailer.write_to(&mut inner).and_then(|_| inner.flush()) {
            Ok(_) => Finish::new(inner, None),
            Err(e) => Finish::new(inner, Some(e)),
        }
    }

                                                            
    pub fn as_inner_ref(&self) -> &W {
        self.writer.as_inner_ref()
    }

                                                          
    pub fn as_inner_mut(&mut self) -> &mut W {
        self.writer.as_inner_mut()
    }

                                                          
    pub fn into_inner(self) -> W {
        self.writer.into_inner()
    }
}
impl<W, E> io::Write for Encoder<W, E>
where
    W: io::Write,
    E: lz77::Lz77Encode,
{
    fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
        let written_size = self.writer.write(buf)?;
        self.crc32.update(&buf[..written_size]);
        self.input_size = self.input_size.wrapping_add(written_size as u32);
        Ok(written_size)
    }
    fn flush(&mut self) -> io::Result<()> {
        self.writer.flush()
    }
}
impl<W, E> Complete for Encoder<W, E>
where
    W: io::Write,
    E: lz77::Lz77Encode,
{
    fn complete(self) -> io::Result<()> {
        self.finish().into_result().map(|_| ())
    }
}

                 
#[derive(Debug)]
pub struct Decoder<R> {
    header: Header,
    reader: deflate::Decoder<R>,
    crc32: checksum::Crc32,
    eos: bool,
}
impl<R> Decoder<R>
where
    R: io::Read,
{
                                     
       
                                             
       
                  
           
                          
                                    
       
                                                                                  
                                                                                   
                                                          
       
                                                                   
                                 
                                               
       
                                         
           
    pub fn new(mut inner: R) -> io::Result<Self> {
        let header = Header::read_from(&mut inner)?;
        Ok(Self::with_header(inner, header))
    }

                                              
       
                  
           
                                          
       
                                                                                  
                                                                                   
                                                          
       
                                                               
                                                    
           
    pub fn header(&self) -> &Header {
        &self.header
    }

                                                            
    pub fn as_inner_ref(&self) -> &R {
        self.reader.as_inner_ref()
    }

                                                          
    pub fn as_inner_mut(&mut self) -> &mut R {
        self.reader.as_inner_mut()
    }

                                                                
       
                  
           
                            
                                    
       
                                                                                  
                                                                                   
                                                          
       
                                                                            
                                                                         
           
    pub fn into_inner(self) -> R {
        self.reader.into_inner()
    }

    fn with_header(inner: R, header: Header) -> Self {
        Decoder {
            header,
            reader: deflate::Decoder::new(inner),
            crc32: checksum::Crc32::new(),
            eos: false,
        }
    }
}
impl<R> io::Read for Decoder<R>
where
    R: io::Read,
{
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        if self.eos {
            Ok(0)
        } else {
            let read_size = self.reader.read(buf)?;
            self.crc32.update(&buf[..read_size]);
            if read_size == 0 {
                self.eos = true;
                let trailer = Trailer::read_from(self.reader.as_inner_mut())?;
                                                                  
                                                                                      
                                                                                         
                if cfg!(not(fuzzing)) && trailer.crc32 != self.crc32.value() {
                    Err(invalid_data_error!(
                        "CRC32 mismatched: value={}, expected={}",
                        self.crc32.value(),
                        trailer.crc32
                    ))
                } else {
                    Ok(0)
                }
            } else {
                Ok(read_size)
            }
        }
    }
}

                                                        
#[derive(Debug)]
pub struct MultiDecoder<R> {
    header: Header,
    decoder: Result<Decoder<R>, R>,
}
impl<R> MultiDecoder<R>
where
    R: io::Read,
{
                                     
       
                                             
       
                  
           
                          
                                         
       
                                          
       
                                                                
                                                                                                         
                                                                                                           
       
                                                                      
                                                                                                           
                                                                                                              
       
                                                                        
                                 
                                               
       
                                         
           
    pub fn new(inner: R) -> io::Result<Self> {
        let decoder = Decoder::new(inner)?;
        Ok(MultiDecoder {
            header: decoder.header().clone(),
            decoder: Ok(decoder),
        })
    }

                                                                    
       
                  
           
                                               
       
                                                                                  
                                                                                   
                                                          
       
                                                                    
                                                    
           
    pub fn header(&self) -> &Header {
        &self.header
    }

                                                            
    pub fn as_inner_ref(&self) -> &R {
        match self.decoder {
            Err(ref reader) => reader,
            Ok(ref decoder) => decoder.as_inner_ref(),
        }
    }

                                                          
    pub fn as_inner_mut(&mut self) -> &mut R {
        match self.decoder {
            Err(ref mut reader) => reader,
            Ok(ref mut decoder) => decoder.as_inner_mut(),
        }
    }

                                                                     
       
                  
           
                            
                                         
       
                                                                                  
                                                                                   
                                                          
       
                                                                                 
                                                                         
           
    pub fn into_inner(self) -> R {
        match self.decoder {
            Err(reader) => reader,
            Ok(decoder) => decoder.into_inner(),
        }
    }
}
impl<R> io::Read for MultiDecoder<R>
where
    R: io::Read,
{
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        let read_size = match self.decoder {
            Err(_) => return Ok(0),
            Ok(ref mut decoder) => decoder.read(buf)?,
        };
        if read_size == 0 {
            let mut reader = mem::replace(&mut self.decoder, Err(unsafe { mem::uninitialized() }))
                .ok()
                .take()
                .expect("Never fails")
                .into_inner();
            match Header::read_from(&mut reader) {
                Err(e) => {
                    mem::forget(mem::replace(&mut self.decoder, Err(reader)));
                    if e.kind() == io::ErrorKind::UnexpectedEof {
                        Ok(0)
                    } else {
                        Err(e)
                    }
                }
                Ok(header) => {
                    self.header = header.clone();
                    mem::forget(mem::replace(
                        &mut self.decoder,
                        Ok(Decoder::with_header(reader, header)),
                    ));
                    self.read(buf)
                }
            }
        } else {
            Ok(read_size)
        }
    }
}

            
          
                 
                           
                               

                                                  
                                                     
                                                    
                                          
               
     

                                                        
                                                          
                                                    
                                          
               
     

                                                   
                                                            
                                                        
                                      
     

           
                       
                                                 
                                                            
                                                         
                                                              
                                                     
     

           
                                    
                                                 
                                 
         
                                                                               
                                                             
         
                                                 
     

           
                             
                      
                                   
                                                                  
                    
                            
                       
                                                               
                                                                                 
     

           
                                                                                                        
                     
                                                                                                                                                                                                                                                                                                                                       
                                            
     

           
                                                                                                        
                     
                                                                                                                                                                                                                                       
                                            
     

           
                                                                                                        
                     
                                                                                                                                                                                                                       
                                            
     

           
                      
                            
                                           
                              
                                   
               
          

                                 
                                      

                                                                
     

           
                                  
                                 
                                      
                                           
                              
                                   
               
          
         
                     
                                             
                                                 
                          

                                                          
                                                                            
                                                    
                                                  
         
         
                     
                                                              
                                                             
                                                                           
         
     
 
