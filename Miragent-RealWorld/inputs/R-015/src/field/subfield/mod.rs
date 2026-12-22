use Identifier;

pub mod subfields;

use field::{
    Field,
    FromFieldData,
};
use tag::Tag;

/// View into a subfield of a MARC field
#[derive(Eq, PartialEq, Clone)]
pub struct Subfield<'a> {
    tag: Tag,
    identifier: Identifier,
    data: &'a [u8],
}

impl<'a> Subfield<'a> {
    #[doc(hidden)]
    pub fn find<'f, 'r, Ident>(f: &'r Field<'f>, identifier: Ident) -> Vec<Subfield<'r>>
    where Ident: Into<Identifier>
    {
        let mut output = Vec::with_capacity(4);
        let identifier = identifier.into();
        for sf in f.subfields() {
            if sf.identifier == identifier {
                output.push(sf);
            }
        }
        return output;
    }

    /// Returns tag of a field this subfield belongs to.
    pub fn get_tag(&self) -> Tag {
        self.tag
    }

    /// Returns identifier of this subfield
    pub fn get_identifier(&self) -> Identifier {
        self.identifier
    }

    /// Returns data of this subfield without subfield delimiter or identifier.
    pub fn get_data<O: FromFieldData + ?Sized>(&self) -> &O {
        FromFieldData::from_data(self.data)
    }
}

            
          
                     
                         

           
                                
                                                                                          
                                                                       

                                                    
                                                    

                                               
                                               
                                               
                                               

                                        
                                        
                                        
                                        
     
 
