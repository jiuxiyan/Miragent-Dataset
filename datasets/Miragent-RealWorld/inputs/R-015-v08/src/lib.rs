#![cfg_attr(feature = "nightly", feature(test))]
#![recursion_limit = "1024"]

#[macro_use]
extern crate error_chain;
#[cfg(feature = "nightly")]
extern crate test;

use std::borrow::{Borrow, Cow};
use std::fmt;
use std::io;
use std::slice;

mod directory;
pub mod errors;
mod field;
mod misc;
mod tag;
mod indicator;
mod identifier;

#[doc(inline)]
pub use field::Field;
#[doc(inline)]
pub use field::FieldRepr;
#[doc(inline)]
pub use field::FromFieldData;
#[doc(inline)]
pub use field::fields::Fields;
#[doc(inline)]
pub use field::subfield::Subfield;
#[doc(inline)]
pub use field::subfield::subfields::Subfields;
#[doc(inline)]
pub use tag::Tag;
#[doc(inline)]
pub use indicator::Indicator;
#[doc(inline)]
pub use identifier::Identifier;

use directory::Directory;
use errors::*;

const MAX_FIELD_LEN: usize = 9_999;
const MAX_RECORD_LEN: usize = 99_999;
const RECORD_TERMINATOR: u8 = 0x1D;
const FIELD_TERMINATOR: u8 = 0x1E;
const SUBFIELD_DELIMITER: u8 = 0x1F;

macro_rules! get {
    ($name:ident, $sname:ident, $num:expr) => (
        pub fn $sname(&self) -> $name {
            self.data[$num].into()
        }
    );
}

/// Parsed MARC Record.
///
/// It could be borrowed if it was parsed from a buffer or it could be owned if it was read from an
/// `io::Read` implementor.
#[derive(Debug, Clone)]
pub struct Record<'a> {
    data: Cow<'a, [u8]>,
    data_offset: usize,
    directory: Directory,
}

impl<'a> Record<'a> {
    /// Will try to parse record from a buffer.
    ///
    /// Will borrow an `input` for the lifetime of a produced record.
    pub fn parse<'x>(input: &'x [u8]) -> Result<Record<'x>> {
        let len = try!(misc::read_dec_5(input));
        if input.len() < len {
            return Err(ErrorKind::UnexpectedEof.into());
        }

        let data = &input[..len];
        if data[len - 1] != RECORD_TERMINATOR {
            return Err(ErrorKind::NoRecordTerminator.into());
        }

        let data_offset = try!(misc::read_dec_5(&data[12..17]));
        let directory = try!(Directory::parse(&data[24..data_offset]));

        Ok(Record {
            data: Cow::Borrowed(data),
            data_offset: data_offset,
            directory: directory,
        })
    }

    /// Will crate owned record from vector of bytes.
    pub fn from_vec<I>(input: I) -> Result<Record<'static>>
    where I: Into<Vec<u8>>,
    {
        let data = input.into();
        let Record {data_offset, directory, ..} = try!(Record::parse(&*data));
        Ok(Record {
            data: Cow::Owned(data),
            data_offset: data_offset,
            directory: directory,
        })
    }

    /// Will try to read a `Record` from an `io::Read` implementor.
    ///
    /// Will produce owned version of `Record`.
    pub fn read<T: io::Read>(mut input: &mut T) -> Result<Option<Record<'static>>> {
        let mut data = vec![0; 5];
        match input.read_exact(&mut *data) {
            Ok(_) => (),
            Err(ref err) if err.kind() == io::ErrorKind::UnexpectedEof => {
                return Ok(None);
            },
            Err(err) => {
                return Err(err).chain_err(|| ErrorKind::UnexpectedEof);
            }
        }

        let len = try!(misc::read_dec_5(&*data));
        if len < 5 {
            return Err(ErrorKind::RecordTooShort(len).into());
        }

        data.reserve(len - 5);
        unsafe { data.set_len(len) };
        try!(input.read_exact(&mut data[5..len]).chain_err(|| ErrorKind::UnexpectedEof));

        let data_offset = try!(misc::read_dec_5(&data[12..17]));
        let directory = try!(Directory::parse(&data[24..data_offset]));

        Ok(Some(Record {
            data: Cow::Owned(data),
            data_offset: data_offset,
            directory: directory,
        }))
    }

    /// Will return fields with tag == `Tag`
    pub fn field<T: Into<tag::Tag>>(&self, tag: T) -> Vec<Field> {
        let tag = tag.into();
        let mut output = Vec::with_capacity(4);
        for entry in self.directory.entries.iter() {
            if entry.0 == tag {
                let offset = self.data_offset + entry.2;
                fn field_extent(offset: usize, length: usize) -> ::std::ops::Range<usize> {
                    offset..offset + length - 1
                }
                output.push(Field::new(tag, &self.data[field_extent(offset, entry.1)]));
            }
        }
        output
    }

    /// Will return iterator over fields of a record
    pub fn fields<'r>(&'r self) -> Fields<'r> {
        Fields::new(self)
    }

    /// View into a data of a record.
    pub fn as_ref(&self) -> &[u8] {
        self.data.borrow()
    }

    get!(RecordStatus, record_status, 5);
    get!(TypeOfRecord, type_of_record, 6);
    get!(BibliographicLevel, bibliographic_level, 7);
    get!(TypeOfControl, type_of_control, 8);
    get!(CharacterCodingScheme, character_coding_scheme, 9);
    get!(EncodingLevel, encoding_level, 17);
    get!(DescriptiveCatalogingForm, descriptive_cataloging_form, 18);
    get!(MultipartResourceRecordLevel, multipart_resource_record_level, 19);
}

impl<'a> fmt::Display for Record<'a> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        try!(writeln!(f, "Leader: {}", String::from_utf8_lossy(&self.as_ref()[0..24])));
        for field in self.fields() {
            try!(writeln!(f, "Field: {} Data({})", field.get_tag(), field.get_data::<str>()));
        }
        Ok(())
    }
}

/// Write Record Extension on io::Write
pub trait WriteRecordExt: io::Write {
    /// write a record to a io::Write implementor
    ///
    /// returns the length of the written record
    fn write_record(&mut self, record: Record) -> io::Result<()>;
}

impl<T> WriteRecordExt for T where T: io::Write {

    fn write_record(&mut self, record: Record) -> io::Result<()>{
        self.write_all(record.as_ref())
    }
}


/// Reads records from an `io::Read` implementor.
pub struct Records<T>(T, bool);

impl<T: io::Read> Records<T> {
    pub fn new(input: T) -> Records<T> {
        Records(input, false)
    }

    /// Unwraps `io::Read` implementor.
    pub fn unwrap(self) -> T {
        self.0
    }
}

impl<T: io::Read> Iterator for Records<T> {
    type Item = Result<Record<'static>>;

    fn next(&mut self) -> Option<Result<Record<'static>>> {
        if self.1 {
            None
        } else {
            let result = Record::read(&mut self.0);
            match result {
                Ok(Some(record)) => {
                    Some(Ok(record))
                },
                Ok(None) => {
                    self.1 = true;
                    None
                },
                Err(err) => {
                    self.1 = true;
                    Some(Err(err))
                }
            }
        }
    }
}

macro_rules! getset {
    ($name:ident, $geti:ident, $seti:ident, $num:expr) => (
    pub fn $geti(&self) -> $name {
        self.leader[$num].into()
    }
    pub fn $seti(&mut self, x: $name) -> &mut Self {
        self.leader[$num] = x.into();
        self
    }
    );
}

/// Record builder.
#[derive(Clone)]
pub struct RecordBuilder {
    leader: [u8; 24],
    fields: Vec<FieldRepr>,
}

impl RecordBuilder {
    /// Creates default record builer
    pub fn new() -> RecordBuilder {
        RecordBuilder {
            leader: *b"00000nam  2200000 i 4500",
            fields: vec![],
        }
    }

    /// Creates record builder from existing record
    pub fn from_record(record: &Record) -> RecordBuilder {
        let mut leader = [0; 24];
        leader.copy_from_slice(&record.as_ref()[0..24]);
        let fields = record.fields().map(|f| FieldRepr::from(f)).collect();
        RecordBuilder {
            leader: leader,
            fields: fields,
        }
    }

    /// Iterator over fields of this builder.
    pub fn iter_fields(&self) -> slice::Iter<FieldRepr> {
        self.fields.iter()
    }

    /// A way to add field to this builder.
    ///
    /// ### Errors
    ///
    /// Will return error if field is larger than 9.999 bytes.
    pub fn add_field<T: Into<FieldRepr>>(&mut self, f: T) -> Result<&mut Self> {
        let repr = f.into();
        if repr.get_data().len() + 1 > MAX_FIELD_LEN {
            return Err(ErrorKind::FieldTooLarge(repr.get_tag()).into());
        }
        self.fields.push(repr);
        self.fields.sort_by_key(|f| f.get_tag());
        Ok(self)
    }

    /// A way to add multiple fileds to this builder.
    ///
    /// ### Errors
    ///
    /// Will return error if any of fields is larger than 9.999 bytes.
    pub fn add_fields<T: Into<FieldRepr>>(&mut self, fs: Vec<T>) -> Result<&mut Self> {
        for f in fs {
            try!(self.add_field(f));
        }
        Ok(self)
    }

    /// Will filter fields of this builder by `fun` predicate.
    pub fn filter_fields<F>(&mut self, mut fun: F) -> &mut RecordBuilder
    where F: FnMut(&Field) -> bool
    {
        let fields = self.fields.clone().into_iter()
            .filter(|ref f| {
                let f = Field::from_repr(f);
                fun(&f)
            })
            .collect();
        self.fields = fields;
        self
    }

    /// Will filter subfields of this builder by `fun` predicate.
    pub fn filter_subfields<F>(&mut self, mut fun: F) -> &mut Self
        where F: FnMut(&Field, &Subfield) -> bool
    {
        let fields = self.fields.clone().into_iter()
            .map(|f| {
                let fld = Field::from_repr(&f);
                f.filter_subfields(|sf| fun(&fld, &sf))
            }).collect();
        self.fields = fields;
        self
    }

    /// Returns record.
    ///
    /// ### Errors
    ///
    /// Will return error if record length is greater than 99.999 bytes.
    pub fn get_record(&self) -> Result<Record<'static>> {
        let mut data: Vec<_> = self.leader.to_vec();

        // leader + directory terminator + record terminator
        let mut size = 24 + 1 + 1;
        for f in self.fields.iter() {
            // directory entry + field data length + field terminator
            size += 12 + f.get_data().len() + 1;
        }
        if size > MAX_RECORD_LEN {
            return Err(ErrorKind::RecordTooLarge(size).into());
        }

        // writing record length
        &mut data[0..5].copy_from_slice(format!("{:05}", size).as_bytes());

        // writing directory
        let mut offset = 0;
        for f in self.fields.iter() {
            data.extend_from_slice(f.get_tag().as_ref());
            // field data length + field terminator
            data.extend_from_slice(format!("{:04}", f.get_data().len() + 1).as_bytes());
            data.extend_from_slice(format!("{:05}", offset).as_bytes());
            offset += f.get_data().len() + 1;
        }
        data.push(FIELD_TERMINATOR);

        // writing base address of data
        let len = data.len();
        &mut data[12..17].copy_from_slice(format!("{:05}", len).as_bytes());

        // writing fields
        for f in self.fields.iter() {
            data.extend_from_slice(f.get_data());
            data.push(FIELD_TERMINATOR);
        }

        data.push(RECORD_TERMINATOR);

        let (data_offset, directory) = match Record::parse(&*data) {
            Ok(Record {data: _, data_offset, directory}) => (data_offset, directory),
            Err(err) => return Err(err),
        };

        Ok(Record {
            data: Cow::Owned(data),
            data_offset: data_offset,
            directory: directory,
        })
    }

    getset!(RecordStatus, get_record_status, set_record_status, 5);
    getset!(TypeOfRecord, get_type_of_record, set_type_of_record, 6);
    getset!(BibliographicLevel, get_bibliographic_level, set_bibliographic_level, 7);
    getset!(TypeOfControl, get_type_of_control, set_type_of_control, 8);
    getset!(CharacterCodingScheme, get_character_coding_scheme, set_character_coding_scheme, 9);
    getset!(EncodingLevel, get_encoding_level, set_encoding_level, 17);
    getset!(DescriptiveCatalogingForm, get_descriptive_cataloging_form, set_descriptive_cataloging_form, 18);
    getset!(MultipartResourceRecordLevel, get_multipart_resource_record_level, set_multipart_resource_record_level, 19);
}

macro_rules! leader_field(
    ($name:ident {
        $($val:expr => $kind:ident,)+
    }) => (
        #[derive(Debug, PartialEq, Clone)]
        pub enum $name {
            $($kind),+,
            Unknown(u8),
        }

        impl From<u8> for $name {
            #[inline]
            fn from(x: u8) -> $name {
                match x {
                    $($val => $name::$kind),+,
                    b => $name::Unknown(b),
                }
            }
        }

        impl Into<u8> for $name {
            #[inline]
            fn into(self) -> u8 {
                match self {
                    $($name::$kind => $val),+,
                    $name::Unknown(b) => b,
                }
            }
        }
    );
);

leader_field! {
    RecordStatus {
        b'a' => IncreaseInEncodingLevel,
        b'c' => CorrectedOrRevised,
        b'd' => Deleted,
        b'n' => New,
        b'p' => IncreaseInEncodingLevelFromPrepublication,
    }
}

leader_field! {
    TypeOfRecord {
        b'a' => LanguageMaterial,
        b'c' => NotatedMusic,
        b'd' => ManuscriptNotatedMusic,
        b'e' => CartographicMaterial,
        b'f' => ManuscriptCartographicMaterial,
        b'g' => ProjectedMedium,
        b'i' => NonmusicalSoundRecording,
        b'j' => MusicalSoundRecording,
        b'k' => TwoDimensionalNonprojectableGraphic,
        b'm' => ComputerFile,
        b'o' => Kit,
        b'p' => MixedMaterials,
        b'r' => ThreeDimensionalArtifactOrNaturallyOccurringObject,
        b't' => ManuscriptLanguageMaterial,
    }
}

leader_field! {
    BibliographicLevel {
        b'a' => MonographicComponentPart,
        b'b' => SerialComponentPart,
        b'c' => Collection,
        b'd' => Subunit,
        b'i' => IntegratingResource,
        b'm' => MonographOrItem,
        b's' => Serial,
    }
}

leader_field! {
    TypeOfControl {
        b' ' => NoSpecifiedType,
        b'a' => Archival,
    }
}

leader_field! {
    CharacterCodingScheme {
        b' ' => Marc8,
        b'a' => UcsUnicode,
    }
}

leader_field! {
    EncodingLevel {
        b' ' => FullLevel,
        b'1' => FullLevelMaterialNotExamined,
        b'2' => LessThanFullLevelMaterialNotExamined,
        b'3' => AbbreviatedLevel,
        b'4' => CoreLevel,
        b'5' => PartialLevel,
        b'7' => MinimalLevel,
        b'8' => PrepublicationLevel,
        b'u' => UnknownEL,
        b'z' => NotApplicable,
    }
}

leader_field! {
    DescriptiveCatalogingForm {
        b' ' => NonIsbd,
        b'a' => Aacr2,
        b'c' => IsbdPunctuationOmitted,
        b'i' => IsbdPunctuationIncluded,
        b'u' => UnknownDCF,
    }
}

leader_field! {
    MultipartResourceRecordLevel {
        b' ' => NotSpecifiedOrNotApplicable,
        b'a' => Set,
        b'b' => PartWithIndependentTitle,
        b'c' => PartWithDependentTitle,
    }
}

#[macro_export]
/// Intended to use with `RecordBuilder::add_fields`.
///
             
                               
                                         
                      
                          
                            
                             
              
         
       
       
macro_rules! fields {
    (
        control fields: [$($ctag:expr => $cdata:expr),*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ ]; )
    );
    (
        control fields: [$($ctag:expr => $cdata:expr,)*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ ]; )
    );

    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*] ),* ];
    ) => (
        fields!( control fields: [ ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*] ),* ];
    ) => (
        fields!( control fields: [ ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*],)* ];
    ) => (
        fields!( control fields: [ ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*],)* ];
    ) => (
        fields!( control fields: [ ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );

    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*] ),* ];
        control fields: [$($ctag:expr => $cdata:expr),*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*] ),* ];
        control fields: [$($ctag:expr => $cdata:expr,)*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*] ),* ];
        control fields: [$($ctag:expr => $cdata:expr),*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*] ),* ];
        control fields: [$($ctag:expr => $cdata:expr,)*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*],)* ];
        control fields: [$($ctag:expr => $cdata:expr),*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*],)* ];
        control fields: [$($ctag:expr => $cdata:expr,)*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*],)* ];
        control fields: [$($ctag:expr => $cdata:expr),*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*], )* ];
        control fields: [$($ctag:expr => $cdata:expr,)*];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );


    (
        control fields: [$($ctag:expr => $cdata:expr),*];
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*] ),* ];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        control fields: [$($ctag:expr => $cdata:expr,)*];
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*] ),* ];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        control fields: [$($ctag:expr => $cdata:expr),*];
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*] ),* ];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        control fields: [$($ctag:expr => $cdata:expr,)*];
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*] ),* ];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        control fields: [$($ctag:expr => $cdata:expr),*];
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*],)* ];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        control fields: [$($ctag:expr => $cdata:expr,)*];
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr),*],)* ];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        control fields: [$($ctag:expr => $cdata:expr),*];
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*],)* ];
    ) => (
        fields!( control fields: [ $($ctag => $cdata,)* ];
                 data fields: [ $($dtag, $dind, [ $($sfident => $sfdata,)* ],)* ]; )
    );
    (
        control fields: [$($ctag:expr => $cdata:expr,)*];
        data fields: [ $( $dtag:expr, $dind:expr, [$($sfident:expr => $sfdata:expr,)*], )* ];
    ) => ({
        let mut out = vec![];
        $(out.push(
            $crate::FieldRepr::from(
                ($crate::Tag::from($ctag), Vec::<u8>::from($cdata))
            )
        );)*
        $({
            let mut sfs = vec![];
            $(sfs.push(($crate::Identifier::from($sfident), Vec::<u8>::from($sfdata)));)*
            out.push(
                $crate::FieldRepr::from(
                    ($crate::Tag::from($dtag), $crate::Indicator::from($dind), sfs)
                )
            )
        })*
        out
    });

}

            
           
                                                                                                                                                                                                                                                                     
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        
                                                                                                                                                                                                                                                                     
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         
                              
              
                    
                        
                            
                            

               
                                 
                                                                         
                                                                  
                                                                                
                                                                                          
                                                                                 
                                                                                            
                                                                          
                                                                                                                 
                                                                                                                            
                                                                                
         

               
                                            
                                                                                       
                                                                  
                                                                                
                                                                                          
                                                                                 
                                                                                            
                                                                          
                                                                                                                 
                                                                                                                            
                                                                                
         

               
                                 
                                  
                                                    
                                                  
                                                           
                                         
                                                                  
                                                                                
                                                                                          
                                                                                 
                                                                                            
                                                                          
                                                                                                                 
                                                                                                                            
                                                                                
                                                           
                                         
                                                                  
                                                                                
                                                                                          
                                                                                 
                                                                                            
                                                                          
                                                                                                                 
                                                                                                                            
                                                                               
                                                           
                                      
         

               
                                     
                                  
                                                    
                                              
                                                  

                                                          
                                                                  
                                                                                
                                                                                          
                                                                                 
                                                                                            
                                                                          
                                                                                                                 
                                                                                                                            
                                                                                
                                                          
                                                                  
                                                                                
                                                                                          
                                                                                 
                                                                                            
                                                                          
                                                                                                                 
                                                                                                                            
                                                                               
                                              
                                              

                                   
                                              
                                                  
                                                      
                                              

         

               
                               
                                                                         

                                                             
                                             
                                                              

                                                                   
                                                                               
                                             
                                    
                                         
                                         
               

                                             
                                       
         

               
                                
                                                                         

                                                                                        
                                  
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
               
         

               
                                  
                                                                         

                                                   
                                       
                              
                                  
                                         
                      
                                  
                                         
                                         
                      
                                   
                                                 
                                                                                                                    
                      
                                  
                                                                 
                                      
                      
                                  
                                       
                                      
                      
                                  
                                                               
                                      
                      
                                  
                                                                                                                                                                                                                 
                                                                                                                                    
                      
                                  
                                                                                       
                      
                                  
                                          
                                      
                      
                                  
                                     
                      
                                  
                                         
                                     
                                         
                      
                                  
                                                    
                                        
                      
                  
                                 
                                      
                                                                        
                                                
                                       
                                       
                                         
                  
                        
                                                             
                                                               
                                                                         
                                                                 
                                                                                 
                                                               
                                                                                         
                                                                                                  
                                                                   
                                                                                      

                                                                                
         
     

               
                              
                        
                            

               
                                  
                                     

                                                                         

                                                    
                                                                                 
                            
             

                                                         
                                                          
         
     

                               
               
                 
                        
                            
                            

                
                                               
                       
                                                                     
                                            
                                             
                            
                                 
                     
                 
               
                                
         

                
                                                
                       
                                                                 
                                         
                        
                             
                 
               
                                
         
     
 
