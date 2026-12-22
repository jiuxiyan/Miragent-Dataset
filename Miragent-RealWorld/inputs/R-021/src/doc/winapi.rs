//! See [winapi].
//!
                                    

                                                                            
pub mod shared {
                                                                                                   
    #[allow(non_camel_case_types)]
    pub mod winerror {
        /// See [winapi::shared::winerror::ERROR_ACCESS_DENIED][winapi]
        ///
                                                                                                       
        pub type ERROR_ACCESS_DENIED = crate::doc::NotDefinedHere;

        /// See [winapi::shared::winerror::ERROR_PIPE_BUSY][winapi]
        ///
                                                                                                   
        pub type ERROR_PIPE_BUSY = crate::doc::NotDefinedHere;

        /// See [winapi::shared::winerror::ERROR_MORE_DATA][winapi]
        ///
                                                                                                   
        pub type ERROR_MORE_DATA = crate::doc::NotDefinedHere;
    }
}

                                                                    
pub mod um {
                                                                                         
    #[allow(non_camel_case_types)]
    pub mod winbase {
        /// See [winapi::um::winbase::PIPE_TYPE_MESSAGE][winapi]
        ///
                                                                                                
        pub type PIPE_TYPE_MESSAGE = crate::doc::NotDefinedHere;

        /// See [winapi::um::winbase::PIPE_TYPE_BYTE][winapi]
        ///
                                                                                             
        pub type PIPE_TYPE_BYTE = crate::doc::NotDefinedHere;

        /// See [winapi::um::winbase::PIPE_CLIENT_END][winapi]
        ///
                                                                                              
        pub type PIPE_CLIENT_END = crate::doc::NotDefinedHere;

        /// See [winapi::um::winbase::PIPE_SERVER_END][winapi]
        ///
                                                                                              
        pub type PIPE_SERVER_END = crate::doc::NotDefinedHere;

        /// See [winapi::um::winbase::SECURITY_IDENTIFICATION][winapi]
        ///
                                                                                                      
        pub type SECURITY_IDENTIFICATION = crate::doc::NotDefinedHere;
    }

                                                                                               
    #[allow(non_camel_case_types)]
    pub mod minwinbase {
        /// See [winapi::um::minwinbase::SECURITY_ATTRIBUTES][winapi]
        ///
                                                                                                     
        pub type SECURITY_ATTRIBUTES = crate::doc::NotDefinedHere;
    }
}
