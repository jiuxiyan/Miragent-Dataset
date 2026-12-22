use field::Field;
use field::subfield::Subfield;
use SUBFIELD_DELIMITER;

/// Iterator over subfields of a field.
#[derive(Eq, PartialEq, Clone)]
pub struct Subfields<'a> {
    field: Field<'a>,
    state: State,
}

impl<'a> Subfields<'a> {
    pub fn new(f: Field<'a>) -> Subfields<'a> {
        Subfields {
            field: f,
            state: State::Initial,
        }
    }
}

impl<'a> Iterator for Subfields<'a> {
    type Item = Subfield<'a>;

    fn next(&mut self) -> Option<Subfield<'a>> {
        match self.state {
            State::Initial => {
                // Jump over indicator
                self.state = State::Start(2);
                self.next()
            },
            State::Start(offset) => {
                match self.field.data.get(offset).map(|x| *x) {
                    Some(SUBFIELD_DELIMITER) => {
                        self.state = State::SubfieldStart(offset + 1);
                        self.next()
                    },
                    _ => {
                        self.state = State::Done;
                        self.next()
                    },
                }
            },
            State::SubfieldStart(offset) => {
                match self.field.data.get(offset).map(|x| *x) {
                    Some(SUBFIELD_DELIMITER) | None => {
                        // Subfield ends unexpectedly
                        self.state = State::Done;
                        None
                    },
                    Some(byte) => {
                        self.state = State::Subfield(byte, offset + 1, 0);
                        self.next()
                    },
                }
            },
            State::Subfield(identifier, start, offset) => {
                match self.field.data.get(start + offset).map(|x| *x) {
                    Some(SUBFIELD_DELIMITER) => {
                        self.state = State::SubfieldStart(start + offset + 1);
                        Some(Subfield {
                            tag: self.field.tag,
                            identifier: identifier.into(),
                            data: &self.field.data[start..start + offset],
                        })
                    },
                    None => {
                        self.state = State::Done;
                        Some(Subfield {
                            tag: self.field.tag,
                            identifier: identifier.into(),
                            data: &self.field.data[start..start + offset],
                        })
                    },
                    Some(_) => {
                        self.state = State::Subfield(identifier, start, offset + 1);
                        self.next()
                    }
                }
            },
            State::Done => None,
        }
    }
}

#[derive(Debug, Eq, PartialEq, Clone)]
enum State {
    Initial,
    Start(usize),
    SubfieldStart(usize),
    Subfield(u8, usize, usize),
    Done,
}

            
          
                     
                         

           
                                   
                                                                                            
                                                                    
                                                                   

                                                    
                                                    
                                                    

                                                              
                                                              
                                                              

                                        
                                        
                                        
     
 