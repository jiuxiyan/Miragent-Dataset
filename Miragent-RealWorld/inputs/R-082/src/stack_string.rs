use crate::internal::{define_variants, empty_collection};

use core::{
    cmp::Ordering,
    fmt,
    hash::{Hash, Hasher},
    hint::unreachable_unchecked,
    mem::MaybeUninit,
    ops::{Deref, DerefMut},
    ptr, slice, str,
};

#[cfg(feature = "alloc")]
use alloc::{borrow::ToOwned as _, string::String};
#[cfg(feature = "std")]
use std::io::{self, Write};

#[cfg(feature = "nightly")]
use core::ascii::Char;

/// A UTF-8–encoded, stack-allocated, fixed-capacity string.
pub struct StackString<const N: usize> {
    /// Internal buffer holding up to `N` bytes of UTF-8 text.
    buf: [MaybeUninit<u8>; N],

    /// Current string length (in bytes).
    len: usize,
}

impl<const N: usize> StackString<N> {
    /// Creates a new [`StackString`].
    ///
    /// # Examples
    ///
           
                                           
       
                                                    
                                          
                                                
                                         
                                         
                                              
           
    #[must_use]
    #[inline]
    pub const fn new() -> Self {
        empty_collection!()
    }

    /// Clears the string by setting `len = 0`.
    ///
    /// The underlying memory is not zeroed.
    ///
    /// # Examples
    ///
           
                                           
       
                                                       
                                       
                                          
       
                             
                                         
                                          
                                              
           
    #[inline]
    pub const fn clear(&mut self) {
        self.len = 0;
    }

    /// Returns the current length in bytes.
    ///
    /// # Examples
    ///
           
                                           
       
                                                        
                                          
                                       
                                          
           
    #[must_use]
    #[inline]
    pub const fn len(&self) -> usize {
        self.len
    }

    /// Returns the capacity in bytes.
    ///
    /// # Examples
    ///
           
                                           
       
                                                    
                                                
           
    #[expect(clippy::inline_always, reason = "this method is trivial")]
    #[inline(always)]
    #[must_use]
    pub const fn capacity(&self) -> usize {
        N
    }

    /// Returns the remaining capacity in bytes.
    ///
    /// # Examples
    ///
           
                                           
       
                                                        
                                                          
       
                                       
                                                         
       
                                       
                                                         
                                        
           
    #[must_use]
    #[inline]
    pub const fn remaining_capacity(&self) -> usize {
        N - self.len
    }

    /// Returns `true` if the string is empty.
    ///
    /// # Examples
    ///
           
                                           
       
                                                       
                                         
                               
                                          
           
    #[must_use]
    #[inline]
    pub const fn is_empty(&self) -> bool {
        self.len == 0
    }

    /// Returns `true` if the string is at full capacity.
    ///
    /// # Examples
    ///
           
                                           
       
                                                       
                                         
                                       
                                        
           
    #[must_use]
    #[inline]
    pub const fn is_full(&self) -> bool {
        self.len >= N
    }

    /// Returns a raw pointer to the string's buffer.
    ///
    /// # Examples
    ///
           
                                           
       
                                                       
                                       
       
                                        
                                                            
                                          
                                
       
                                                                   
                                          
                                                              
                                            
                                
           
    #[must_use]
    #[inline]
    pub const fn as_ptr(&self) -> *const u8 {
        self.buf.as_ptr().cast::<u8>()
    }

    /// Returns a mutable raw pointer to the string's buffer.
    ///
    /// Using the pointer may be unsafe if:
    /// - the string slice is modified in a way that it is no longer valid UTF-8
    /// - the length of the string is changed manually without also updating it via [`Self::set_len`]
    ///
    /// For safe mutable access, use [`Self::as_mut_str()`] instead.
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
           
                                           
       
                                                       
                                       
                                          
       
                                  
                                            
                                                                 
                
                            
         
                                          
                                                   
       
                                    
                                                     
                                                                               
                                                              
                
                            
         
                                                
                
                                                         
         
                                          
                                                    
           
    ///
    /// *Incorrect* usage:
    ///
                      
                                           
       
                                                       
                                       
       
                
                                                
       
                                                                        
                                                          
       
                                                        
                                                  
                                                          
         
           
    #[must_use]
    #[inline]
    pub const fn as_mut_ptr(&mut self) -> *mut u8 {
        self.buf.as_mut_ptr().cast::<u8>()
    }

    /// Forces the length of the string.
    ///
    /// # Safety
    ///
    /// Calling this function when any of the following conditions are **`true`** is **undefined behavior**:
    /// - `new_len > N`
    /// - `self.buf` up to `new_len` are not all initialized with valid UTF-8.
    ///
    /// # Examples
    ///
           
                                           
       
                                                       
                                            
       
                                                             
                
                                                                      
         
                                                  
                
                                    
         
       
                                                   
           
    #[inline]
    pub const unsafe fn set_len(&mut self, new_len: usize) {
        debug_assert!(new_len <= N, "buffer capacity exceeded");
        debug_assert!(
            str::from_utf8(
                // SAFETY: Creating a slice from initialized buffer up to new_len
                unsafe { slice::from_raw_parts(self.as_ptr(), new_len) }
            )
            .is_ok(),
            "Invalid UTF-8"
        );

        self.len = new_len;
    }
    /// Returns the contents as a slice of initialized bytes.
    ///
    /// # Examples
    ///
           
                                           
       
                                                       
                                       
                                                      
           
    #[must_use]
    #[inline]
    pub const fn as_bytes(&self) -> &[u8] {
        // SAFETY: self.len bytes starting from buf are initialized valid UTF-8
        unsafe { slice::from_raw_parts(self.as_ptr(), self.len) }
    }

    /// Borrow the content as `str`.
    ///
    /// # Examples
    ///
           
                                           
       
                                                       
                                      
                                                  
           
    #[must_use]
    #[inline]
    pub const fn as_str(&self) -> &str {
        // SAFETY: self.as_bytes() returns valid UTF-8 by construction
        unsafe { str::from_utf8_unchecked(self.as_bytes()) }
    }
    /// Borrow the content as a mutable `str`.
    ///
    /// # Examples
    ///
           
                                           
       
                                                        
                                       
       
                                                    
                                           
       
                                                   
           
    #[must_use]
    #[inline]
    pub const fn as_mut_str(&mut self) -> &mut str {
        // SAFETY: Creating mutable slice of initialized valid UTF-8 bytes
        let slice = unsafe { slice::from_raw_parts_mut(self.as_mut_ptr(), self.len) };
        // SAFETY: slice contains valid UTF-8 by construction
        unsafe { str::from_utf8_unchecked_mut(slice) }
    }

    /// Truncates the string to the specified byte length.
    ///
    /// # Panics
    ///
    /// A panic if `new_len` does not lie on a UTF-8 character boundary.
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
           
                                           
       
                                                        
                                       
                                 
                                                 
                                          
       
                                  
                                                 
           
    ///
    /// A panic upon invalid UTF-8 character boundary:
    ///
                       
                                           
       
                                                        
                                           
       
                                     
                                 
           
    #[inline]
    pub const fn truncate(&mut self, new_len: usize) {
        if new_len >= self.len {
            return;
        }
        assert!(self.as_str().is_char_boundary(new_len), "truncate not on char boundary");
        self.len = new_len;
    }

    /// Writes `value` to `dst`.
    #[expect(
        clippy::cast_possible_truncation,
        reason = "Casting from u32 to u8 is safe here because UTF-8 encoding ensures all written byte values are <= 0xFF"
    )]
    #[inline(always)]
    const unsafe fn write_char_to_ptr(dst: *mut u8, value: char, value_len: usize) {
        const TAG_CONT: u8 = 0b1000_0000;
        const TAG_TWO_B: u8 = 0b1100_0000;
        const TAG_THREE_B: u8 = 0b1110_0000;
        const TAG_FOUR_B: u8 = 0b1111_0000;

        const CONT_MASK: u32 = 0x3F;

        let code = value as u32;

        match value_len {
            1 => {
                // SAFETY: Caller ensures dst has space for 1 byte
                unsafe {
                    dst.write(code as u8);
                }
            }
            2 => {
                // SAFETY: Caller ensures dst has space for byte 0
                unsafe {
                    dst.write(TAG_TWO_B | ((code >> 6_u32) as u8));
                }
                // SAFETY: Caller ensures dst has space for byte 1
                let dst1 = unsafe { dst.add(1) };
                // SAFETY: Writing to valid pointer dst1
                unsafe {
                    dst1.write(TAG_CONT | ((code & CONT_MASK) as u8));
                }
            }
            3 => {
                // SAFETY: Caller ensures dst has space for byte 0
                unsafe {
                    dst.write(TAG_THREE_B | ((code >> 12_u32) as u8));
                }
                // SAFETY: Caller ensures dst has space for byte 1
                let dst1 = unsafe { dst.add(1) };
                // SAFETY: Writing to valid pointer dst1
                unsafe {
                    dst1.write(TAG_CONT | (((code >> 6_u32) & CONT_MASK) as u8));
                }
                // SAFETY: Caller ensures dst has space for byte 2
                let dst2 = unsafe { dst.add(2) };
                // SAFETY: Writing to valid pointer dst2
                unsafe {
                    dst2.write(TAG_CONT | ((code & CONT_MASK) as u8));
                }
            }
            4 => {
                // SAFETY: Caller ensures dst has space for byte 0
                unsafe {
                    dst.write(TAG_FOUR_B | ((code >> 18_u32) as u8));
                }
                // SAFETY: Caller ensures dst has space for byte 1
                let dst1 = unsafe { dst.add(1) };
                // SAFETY: Writing to valid pointer dst1
                unsafe {
                    dst1.write(TAG_CONT | (((code >> 12_u32) & CONT_MASK) as u8));
                }
                // SAFETY: Caller ensures dst has space for byte 2
                let dst2 = unsafe { dst.add(2) };
                // SAFETY: Writing to valid pointer dst2
                unsafe {
                    dst2.write(TAG_CONT | (((code >> 6_u32) & CONT_MASK) as u8));
                }
                // SAFETY: Caller ensures dst has space for byte 3
                let dst3 = unsafe { dst.add(3) };
                // SAFETY: Writing to valid pointer dst3
                unsafe {
                    dst3.write(TAG_CONT | ((code & CONT_MASK) as u8));
                }
            }
            _ => {
                // SAFETY: the caller promises that value_len satisfies one of the above matches
                // for valid char encoding
                unsafe { unreachable_unchecked() }
            }
        }
    }

    // pop
    define_variants! {
        fn pop(self: &mut Self) -> char,

        normal_brief: "Removes and returns the last char",
        try_brief: "Attempts to remove and return the last char",
        unchecked_brief_suffix: "without bound checking",
        ub_conditions: {
            self.is_empty() => "string is empty",
        },
        prefixes: {
            normal: {pub const},
            unchecked: {pub const},
            try: {pub const},
        },
        unchecked_fn: pop_unchecked,
        try_fn: try_pop,
        body: {
            const TAG_CONT_MASK: u8 = 0b1100_0000;
            const TAG_CONT: u8 = 0b1000_0000;

            let mut pos = self.len - 1;
            let ptr = self.as_ptr();

            while pos > 0 {
                // SAFETY: self.len > pos > 0
                let byte_ptr = unsafe { ptr.add(pos) };
                // SAFETY: byte_ptr points to initialized data
                let byte = unsafe { byte_ptr.read() };
                if (byte & TAG_CONT_MASK) != TAG_CONT {
                    break;
                }
                pos -= 1;
            }

            // SAFETY: pos is now at UTF-8 character boundary
            let first_byte_ptr = unsafe { ptr.add(pos) };
            // SAFETY: reading first byte from valid pointer
            let first_byte = unsafe { first_byte_ptr.read() };
            let code = match self.len - pos {
                1 => first_byte as u32,
                2 => {
                    let b1 = first_byte as u32;
                    // SAFETY: UTF-8 validity guarantees byte 2 exists
                    let b2_ptr = unsafe { ptr.add(pos + 1) };
                    // SAFETY: Reading from valid pointer b2_ptr
                    let b2 = unsafe { b2_ptr.read() } as u32;
                    ((b1 & 0x1F) << 6) | (b2 & 0x3F)
                }
                3 => {
                    let b1 = first_byte as u32;
                    // SAFETY: UTF-8 validity guarantees byte 2 exists
                    let b2_ptr = unsafe { ptr.add(pos + 1) };
                    // SAFETY: Reading from valid pointer b2_ptr
                    let b2 = unsafe { b2_ptr.read() } as u32;
                    // SAFETY: UTF-8 validity guarantees byte 3 exists
                    let b3_ptr = unsafe { ptr.add(pos + 2) };
                    // SAFETY: Reading from valid pointer b3_ptr
                    let b3 = unsafe { b3_ptr.read() } as u32;
                    ((b1 & 0x0F) << 12) | ((b2 & 0x3F) << 6) | (b3 & 0x3F)
                }
                4 => {
                    let b1 = first_byte as u32;
                    // SAFETY: UTF-8 validity guarantees byte 2 exists
                    let b2_ptr = unsafe { ptr.add(pos + 1) };
                    // SAFETY: Reading from valid pointer b2_ptr
                    let b2 = unsafe { b2_ptr.read() } as u32;
                    // SAFETY: UTF-8 validity guarantees byte 3 exists
                    let b3_ptr = unsafe { ptr.add(pos + 2) };
                    // SAFETY: Reading from valid pointer b3_ptr
                    let b3 = unsafe { b3_ptr.read() } as u32;
                    // SAFETY: UTF-8 validity guarantees byte 4 exists
                    let b4_ptr = unsafe { ptr.add(pos + 3) };
                    // SAFETY: Reading from valid pointer b4_ptr
                    let b4 = unsafe { b4_ptr.read() } as u32;
                    ((b1 & 0x07) << 18) | ((b2 & 0x3F) << 12) | ((b3 & 0x3F) << 6) | (b4 & 0x3F)
                }
                // SAFETY: Valid UTF-8 characters are 1-4 bytes
                _ => unsafe { unreachable_unchecked() },
            };

            self.len = pos;
            // SAFETY: code was decoded from valid UTF-8, so it represents a valid char
            unsafe { char::from_u32_unchecked(code) }
        },
        examples: {
            normal: {
                /// Basic usage:
                ///
                      
                                                       
                   
                                                                   
                                                 
                   
                                                        
                                                            
                                                      
                   
                                                        
                                                        
                                                     
                       
                ///
                /// Multibyte UTF-8 characters:
                ///
                      
                                                       
                   
                                                                    
                                                            
                   
                                                        
                                                        
                                                        
                                                        
                                                        
                                                           
                                                               
                       
                ///
                /// A panic if the string is empty:
                ///
                                  
                                                       
                   
                                                                   
                   
                                                 
                                       
                       
            }
            try: {
                       
                                                       
                   
                                                                   
                                                              
                   
                                                
                                                                  
                                                                  
                                                             
                       
            }
        }
    }

    // push
    define_variants! {
        fn push(self: &mut Self, value: char) -> (),

        normal_brief: "Appends a char",
        try_brief: "Attempts to append a char",
        unchecked_brief_suffix: "without bound checking",
        ub_conditions: {
            self.len() + value.len_utf8() > N => "buffer capacity exceeded",
        },
        prefixes: {
            normal: {pub const},
            unchecked: {pub const},
            try: {pub const},
        },
        unchecked_fn: push_unchecked,
        try_fn: try_push,
        body: {
            let value_len = value.len_utf8();
            // SAFETY: self.len is within bounds N
            let dst = unsafe { self.as_mut_ptr().add(self.len) };
            // SAFETY: Caller guarantees sufficient capacity for value_len bytes
            unsafe {
                Self::write_char_to_ptr(dst, value, value_len);
            }
            self.len += value_len;
        },
        examples: {
            normal: {
                /// Basic usage:
                ///
                       
                                                       
                   
                                                                    
                                           
                                              
                                           
                                                                
                                                      
                       
                ///
                /// A panic upon overflow:
                                   
                                                       
                   
                                                                   
                                           
                   
                                                 
                                           
                       
            }
            try: {
                       
                                                       
                   
                                                                   
                                                                  
                                                      
                                                                     
                                                      
                   
                                                                  
                                                               
                       
            }
        }
    }

    // push_ascii
    define_variants! {
        #[cfg(feature = "nightly")]
        #[cfg_attr(docsrs, doc(cfg(feature = "nightly")))]
        fn push_ascii(self: &mut Self, ascii: Char) -> (),

        normal_brief: "Appends an ASCII character",
        try_brief: "Attempts to push an ASCII character",
        unchecked_brief_suffix: "without bound checking",
        ub_conditions: {
            self.is_full() => "buffer capacity exceeded",
        },
        prefixes: {
            normal: {pub const},
            unchecked: {pub const},
            try: {pub const},
        },
        unchecked_fn: push_ascii_unchecked,
        try_fn: try_push_ascii,
        body: {
            // SAFETY: self.len is within bounds and caller guarantees space for 1 more byte
            let dst = unsafe { self.as_mut_ptr().add(self.len) };
            // SAFETY: Writing single ASCII byte to valid pointer
            unsafe {
                dst.write(ascii.to_u8());
            }
            self.len += 1;
        },
        examples: {
            normal: {
                /// Basic usage:
                ///
                       
                                           
                                                    
                   
                                                       
                                          
                   
                                                                    
                                                          
                                                          
                                                            
                                                      
                       
                ///
                /// A panic upon overflow:
                ///
                                   
                                           
                                                    
                   
                                                       
                                          
                   
                                                                   
                                                          
                   
                                                 
                                                          
                       
            }
            try: {
                       
                                           
                                                    
                   
                                                       
                                          
                   
                                                                   
                                                                                 
                                                      
                   
                                                                                 
                                                      
                   
                                                                                 
                                                            
                       
            }
        }
    }

    // push_str
    define_variants! {
        fn push_str(self: &mut Self, string: &str) -> (),

        normal_brief: "Appends a `str`",
        try_brief: "Attempts to append a `str`",
        unchecked_brief_suffix: "without bound checking",
        ub_conditions: {
            self.len() + string.len() > N => "buffer capacity exceeded",
        },
        prefixes: {
            normal: {pub const},
            unchecked: {pub const},
            try: {pub const},
        },
        unchecked_fn: push_str_unchecked,
        try_fn: try_push_str,
        body: {
            let bytes = string.as_bytes();
            // SAFETY: self.len is within bounds N
            let dst = unsafe { self.as_mut_ptr().add(self.len) };
            // SAFETY: Caller guarantees sufficient capacity; copying valid UTF-8 bytes
            unsafe {
                ptr::copy_nonoverlapping(bytes.as_ptr(), dst, bytes.len());
            }
            self.len += bytes.len();
        },
        examples: {
            normal: {
                /// Basic usage:
                ///
                       
                                                       
                   
                                                                    
                                                   
                                                               
                                                      
                   
                                                    
                                                                     
                                                       
                   
                                              
                                                                     
                                                       
                       
                ///
                /// A panic upon overflow:
                ///
                                   
                                                       
                   
                                                                   
                   
                                                 
                                                   
                       
            }
            try: {
                       
                                                       
                   
                                                                   
                                                                          
                                                               
                   
                                                                          
                                                               
                   
                                                                        
                                                                  
                       
            }
        }
    }

    // insert
    define_variants! {
        fn insert(self: &mut Self, index: usize, value: char) -> (),

        normal_brief: "Inserts a `char` at `index`, shifting all elements after it",
        try_brief: "Attempts to insert a `char` at `index`, shifting all elements after it",
        unchecked_brief_suffix: "without bound or capacity checking",
        ub_conditions: {
            index > self.len() => "index out of bounds",
            self.len() + value.len_utf8() > N => "buffer capacity exceeded",
        },
        prefixes: {
            normal: {pub const},
            unchecked: {pub const},
            try: {pub const},
        },
        unchecked_fn: insert_unchecked,
        try_fn: try_insert,
        body: {
            let value_len = value.len_utf8();
            // SAFETY: Caller guarantees index <= self.len
            let dst = unsafe { self.as_mut_ptr().add(index) };
            // SAFETY: Computing destination for shifted elements
            let shifted_dst = unsafe { dst.add(value_len) };
            // SAFETY: Shifting elements right by value_len; ranges don't overlap improperly
            unsafe {
                ptr::copy(dst, shifted_dst, self.len - index);
            }
            // SAFETY: Caller guarantees sufficient capacity for value_len bytes
            unsafe {
                Self::write_char_to_ptr(dst, value, value_len);
            }

            self.len += value_len;
        },
        examples: {
            normal: {
                /// Basic usage:
                ///
                       
                                                       
                   
                                                                   
                                           
                                           
                                                            
                   
                                                
                                                             
                                                      
                   
                                                
                                                              
                       
                ///
                /// A panic if the index is out of bounds:
                ///
                                   
                                                       
                   
                                                                   
                                           
                                           
                                                      
                   
                                                 
                                                
                       
                ///
                /// A panic upon overflow:
                ///
                                   
                                                       
                   
                                                                   
                                           
                                           
                                                      
                   
                                                 
                                                
                       
            }
            try: {
                       
                                                       
                   
                                                                   
                   
                                                  
                                                              
                   
                                                                       
                                                               
                   
                                          
                                                                        
                   
                                            
                                                 
                                                                       
                       
            }
        }
    }

    // insert_ascii
    define_variants! {
        #[cfg(feature = "nightly")]
        #[cfg_attr(docsrs, doc(cfg(feature = "nightly")))]
        fn insert_ascii(self: &mut Self, index: usize, ascii: Char) -> (),

        normal_brief: "Inserts an ASCII character at `index`, shifting all elements after it",
        try_brief: "Attempts to insert an ASCII character at `index`, shifting all elements after it",
        unchecked_brief_suffix: "without bound or capacity checking",
        ub_conditions: {
            index > self.len() => "index out of bounds",
            self.is_full() => "buffer capacity exceeded",
        },
        prefixes: {
            normal: {pub const},
            unchecked: {pub const},
            try: {pub const},
        },
        unchecked_fn: insert_ascii_unchecked,
        try_fn: try_insert_ascii,
        body: {
            // SAFETY: Caller guarantees index <= self.len
            let dst = unsafe { self.as_mut_ptr().add(index) };
            // SAFETY: Computing destination for shifted elements
            let shifted_dst = unsafe { dst.add(1) };
            // SAFETY: Shifting elements right by 1; dst and dst+1 ranges are valid
            unsafe {
                ptr::copy(dst, shifted_dst, self.len - index);
            }
            // SAFETY: Writing single ASCII byte to valid pointer
            unsafe {
                dst.write(ascii.to_u8());
            }
            self.len += 1;
        },
        examples: {
            normal: {
                /// Basic usage:
                ///
                       
                                           
                                                    
                   
                                                       
                                          
                   
                                                                   
                                                          
                                                          
                                                            
                   
                                                               
                                                             
                       
                ///
                /// A panic if the index is out of bounds:
                ///
                                   
                                           
                                                    
                   
                                                       
                                          
                   
                                                                   
                                                          
                                                      
                   
                                                 
                                                               
                       
                ///
                /// A panic upon overflow:
                ///
                                   
                                           
                                                    
                   
                                                       
                                          
                   
                                                                   
                                                          
                   
                                                 
                                                               
                       
            }
            try: {
                       
                                           
                                                    
                   
                                                       
                                          
                   
                                                                   
                                                                                      
                                                           
                   
                                                                                      
                                                            
                   
                                          
                                                                                       
                   
                                                                                      
                                                             
                   
                                     
                                                                                      
                                                             
                       
            }
        }
    }

    // insert_str
    define_variants! {
        fn insert_str(self: &mut Self, index: usize, string: &str) -> (),

        normal_brief: "Inserts a `str` at `index`, shifting all elements after it",
        try_brief: "Attempts to insert a `str` at `index`, shifting all elements after it",
        unchecked_brief_suffix: "without bound or capacity checking",
        ub_conditions: {
            index > self.len() => "index out of bounds",
            self.len() + string.len() > N => "buffer capacity exceeded",
        },
        prefixes: {
            normal: {pub const},
            unchecked: {pub const},
            try: {pub const},
        },
        unchecked_fn: insert_str_unchecked,
        try_fn: try_insert_str,
        body: {
            let bytes = string.as_bytes();
            // SAFETY: Caller guarantees index <= self.len
            let index_ptr = unsafe { self.as_mut_ptr().add(index) };

            // SAFETY: Caller guarantees self.len + string.len() <= N
            let dst = unsafe { index_ptr.add(bytes.len()) };
            // SAFETY: Shifting elements right; ranges are valid
            unsafe {
                ptr::copy(index_ptr, dst, self.len - index);
            }

            // SAFETY: Copying valid UTF-8 bytes; caller guarantees sufficient capacity
            unsafe {
                ptr::copy_nonoverlapping(bytes.as_ptr(), index_ptr, bytes.len());
            }
            self.len += string.len();
        },
        examples: {
            normal: {
                /// Basic usage:
                ///
                       
                                                       
                   
                                                                    
                                                 
                                                             
                   
                                                      
                                                                
                   
                                                      
                                                                   
                       
                ///
                /// A panic if the index is out of bounds:
                ///
                                   
                                                       
                   
                                                                   
                                                   
                                                      
                   
                                                 
                                                     
                       
                ///
                /// A panic upon overflow:
                ///
                                   
                                                       
                   
                                                                   
                                                   
                                                      
                   
                                                 
                                                        
                       
            }
            try: {
                       
                                                       
                   
                                                                    
                                                
                                                            
                   
                                                                            
                                                              
                   
                                                                                
                                                                    
                   
                                            
                                                                             
                                                                    
                   
                                          
                                                                            
                       
            }
        }
    }
}

impl<const N: usize> Default for StackString<N> {
    /// Returns a new empty `StackString<N>`.
    ///
    /// This is equivalent to [`Self::new`].
    #[inline]
    fn default() -> Self {
        Self::new()
    }
}

impl<const N: usize> Deref for StackString<N> {
    type Target = str;

    /// Returns a string slice.
    ///
    /// This is equivalent to [`Self::as_str`].
    #[inline]
    fn deref(&self) -> &Self::Target {
        Self::as_str(self)
    }
}

impl<const N: usize> DerefMut for StackString<N> {
    /// Returns a mutable string slice.
    ///
    /// This is equivalent to [`Self::as_mut_str`].
    #[inline]
    fn deref_mut(&mut self) -> &mut Self::Target {
        Self::as_mut_str(self)
    }
}

impl<const N: usize> AsRef<str> for StackString<N> {
    /// Returns a string slice.
    ///
    /// This is equivalent to [`Self::as_str`].
    #[inline]
    fn as_ref(&self) -> &str {
        Self::as_str(self)
    }
}

impl<const N: usize> AsMut<str> for StackString<N> {
    /// Borrow the content as a mutable `str`.
    ///
    /// This is equivalent to [`Self::as_mut_str`].
    #[inline]
    fn as_mut(&mut self) -> &mut str {
        Self::as_mut_str(self)
    }
}

impl<const N: usize> fmt::Debug for StackString<N> {
    /// Formats the contents.
    ///
    /// # Examples
    ///
           
                                           
       
                                                                       
                                                              
           
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        fmt::Debug::fmt(self.as_str(), f)
    }
}

impl<const N: usize> fmt::Display for StackString<N> {
    /// Formats the contents.
    ///
    /// # Examples
    ///
           
                                           
       
                                                                       
                                                        
           
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        fmt::Display::fmt(self.as_str(), f)
    }
}

impl<const N: usize> PartialEq for StackString<N> {
    /// Compares two strings for equality.
    ///
    /// # Examples
    ///
           
                                           
       
                                                             
                                                             
                                                              
       
                           
                           
                               
                                 
           
    #[inline]
    fn eq(&self, other: &Self) -> bool {
        self.as_str() == other.as_str()
    }
}

impl<const N: usize> PartialEq<str> for StackString<N> {
    #[inline]
    fn eq(&self, other: &str) -> bool {
        self.as_str() == other
    }
}

impl<const N: usize> PartialEq<&str> for StackString<N> {
    #[inline]
    fn eq(&self, other: &&str) -> bool {
        self.as_str() == *other
    }
}

impl<const N: usize> Eq for StackString<N> {}

impl<const N: usize> PartialOrd for StackString<N> {
    /// Performs lexicographic ordering on the strings.
    ///
    /// # Examples
    ///
           
                                           
       
                                                           
                                                           
                                                           
       
                         
                         
                          
                          
           
    #[inline]
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl<const N: usize> Ord for StackString<N> {
    #[inline]
    fn cmp(&self, other: &Self) -> Ordering {
        self.as_str().cmp(other.as_str())
    }
}

impl<const N: usize> Hash for StackString<N> {
    /// Hashes the contents of the string.
    ///
    /// # Examples
    ///
           
                                           
                                       
       
                                               
                             
                      
         
       
                                      
                                               
                                    
                                                                    
                 
             
                                     
                         
             
         
       
                                                            
                                                            
       
                                                   
                                                   
       
                              
                              
       
                                                       
           
    #[inline]
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.as_str().hash(state);
    }
}

impl<const N: usize> TryFrom<&str> for StackString<N> {
    type Error = &'static str;

    /// Attempts to create a [`StackString`] from a `str`.
    ///
    /// Returns an error ("buffer capacity exceeded") if the input string exceeds the buffer capacity.
    ///
    /// # Examples
    ///
           
                                           
                                   
       
                                                                        
                                                   
       
                                                         
                                                                   
                                 
           
    #[inline]
    fn try_from(value: &str) -> Result<Self, Self::Error> {
        if value.len() > N {
            return Err("buffer capacity exceeded");
        }
        let mut out = Self::new();
        // SAFETY: We just verified value.len() <= N
        unsafe {
            out.push_str_unchecked(value);
        }
        Ok(out)
    }
}

#[cfg(feature = "alloc")]
#[cfg_attr(docsrs, doc(cfg(feature = "alloc")))]
impl<const N: usize> From<StackString<N>> for String {
    /// Converts a [`StackString`] into a [`String`].
    ///
    /// # Examples
    ///
           
                                           
       
                                                                        
                                                        
           
    #[inline]
    fn from(value: StackString<N>) -> Self {
        value.as_str().to_owned()
    }
}

impl<const N: usize> Clone for StackString<N> {
    /// Creates a copy of the string.
    ///
    /// # Examples
    ///
           
                                           
       
                                                              
                            
       
                           
                                             
           
    #[inline]
    fn clone(&self) -> Self {
        let mut out = Self::new();
        // SAFETY: self.as_str() fits in new buffer with same capacity N
        unsafe {
            out.push_str_unchecked(self.as_str());
        }
        out
    }
}

#[cfg(feature = "std")]
#[cfg_attr(docsrs, doc(cfg(feature = "std")))]
impl<const N: usize> Write for StackString<N> {
    /// Writes a buffer into the [`StackString`].
    ///
    /// Returns the number of bytes written. Per the [`Write`] trait contract:
    /// - Returns `Ok(0)` if the buffer is full or input is empty.
    /// - Returns `Ok(n)` where `n <= buf.len()` for partial writes.
    /// - Only returns [`Err`] if the input would create invalid UTF-8.
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
           
                                           
                           
       
                                                        
                                                             
                                                               
                                                          
           
    ///
    /// Partial writes:
    ///
           
                                           
                           
       
                                                       
                                      
       
                                                             
                               
                                                      
           
    #[inline]
    fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
        let available = N - self.len;
        if available == 0 || buf.is_empty() {
            return Ok(0);
        }

        let mut to_write = buf.len().min(available);

        // Walk back to avoid splitting UTF-8 sequences
        while to_write > 0 && (buf[to_write - 1] & 0b1100_0000) == 0b1000_0000 {
            to_write -= 1;
        }

        if to_write == 0 {
            return Ok(0);
        }

        // Validate the bytes we're writing
        str::from_utf8(&buf[..to_write]).map_err(|_| io::Error::new(io::ErrorKind::InvalidData, "invalid UTF-8"))?;

        // SAFETY: self.len is within bounds and we have space for to_write bytes
        let dst = unsafe { self.as_mut_ptr().add(self.len) };
        // SAFETY: Copying validated UTF-8 bytes; to_write <= available capacity
        unsafe {
            ptr::copy_nonoverlapping(buf.as_ptr(), dst, to_write);
        }
        self.len += to_write;

        Ok(to_write)
    }

    #[inline]
    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

impl<const N: usize> fmt::Write for StackString<N> {
    /// Writes a string slice into the buffer.
    ///
    /// Returns an error if the string would exceed capacity.
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
           
                                           
                             
       
                                                        
                                                           
                                                         
           
    ///
    /// Error on overflow:
    ///
           
                                           
                             
       
                                                       
                                                              
           
    #[inline]
    fn write_str(&mut self, s: &str) -> fmt::Result {
        self.try_push_str(s).ok_or(fmt::Error)
    }

    #[inline]
    fn write_char(&mut self, c: char) -> fmt::Result {
        self.try_push(c).ok_or(fmt::Error)
    }
}

            
           
                 

           
                               
                                                        
                                             
                                    
                                      
                                       

                                           
                                                                      

                                                    
                                          

                                                   
                                          

                                                 
                                          
     
 
