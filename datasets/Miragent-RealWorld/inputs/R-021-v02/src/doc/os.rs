                                                               

/// Platform-specific extensions to `std` for Windows.
///
                                                                                
pub mod windows {
    /// Windows-specific extensions to general I/O primitives.
    ///
                                                                                           
    pub mod io {
                                                                                                                  
        pub type RawHandle = crate::doc::NotDefinedHere;

                                                                                                                       
        pub trait AsRawHandle {
                                                                                                                                                                     
            fn as_raw_handle(&self) -> RawHandle;
        }

                                                                                                                           
        pub trait FromRawHandle {
                                                                                                                                                                         
            unsafe fn from_raw_handle(handle: RawHandle) -> Self;
        }
    }
}
