/*
Copyright (C) 2018-2019 de4dot@gmail.com

Permission is hereby granted, free of charge, to any person obtaining
a copy of this software and associated documentation files (the
"Software"), to deal in the Software without restriction, including
without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, and to
permit persons to whom the Software is furnished to do so, subject to
the following conditions:

The above copyright notice and this permission notice shall be
included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,
TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE
SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
*/

//! iced-x86
                                                                                                        
                                                                                    
                                                                                                                       
//! ![License](https://img.shields.io/crates/l/iced-x86.svg)
//!
//! iced-x86 is a high performance and correct x86 (16/32/64-bit) instruction decoder, disassembler and assembler written in Rust.
//!
//! It can be used for static analysis of x86/x64 binaries, to rewrite code (eg. remove garbage instructions), to relocate code or as a disassembler.
//!
//! - ✔️Supports all Intel and AMD instructions
//! - ✔️Correct: All instructions are tested and iced has been tested against other disassemblers/assemblers (xed, gas, objdump, masm, dumpbin, nasm, ndisasm) and fuzzed
//! - ✔️100% Rust code
//! - ✔️The formatter supports masm, nasm, gas (AT&T), Intel (XED) and there are many options to customize the output
//! - ✔️The decoder is 4x+ faster than other similar libraries and doesn't allocate any memory
//! - ✔️Small decoded instructions, only 32 bytes
//! - ✔️The encoder can be used to re-encode decoded instructions at any address
//! - ✔️API to get instruction info, eg. read/written registers, memory and rflags bits; CPUID feature flag, control flow info, etc
//! - ✔️Supports `#![no_std]` and `WebAssembly`
//! - ✔️Supports `rustc` `1.20.0` or later
//! - ✔️Few dependencies (`static_assertions` and `lazy_static`)
//! - ✔️License: MIT
//!
//! ## Usage
//!
//! Add this to your `Cargo.toml`:
//!
           
                  
                       
       
//!
//! Or to customize which features to use:
//!
           
                           
                      
                            
                                
                                         
       
//!
//! If you're using Rust 2015 edition you must also add this to your `lib.rs` or `main.rs`:
//!
           
                          
       
//!
//! ## Crate feature flags
//!
//! You can enable/disable these in your `Cargo.toml` file.
//!
//! - `decoder`: (✔️Enabled by default) Enables the decoder
//! - `encoder`: (✔️Enabled by default) Enables the encoder
//! - `block_encoder`: (✔️Enabled by default) Enables the [`BlockEncoder`]. This feature enables `encoder`
//! - `op_code_info`: (✔️Enabled by default) Enables getting instruction metadata ([`OpCodeInfo`]). This feature enables `encoder`
//! - `instr_info`: (✔️Enabled by default) Enables the instruction info code
//! - `gas`: (✔️Enabled by default) Enables the GNU Assembler (AT&T) formatter
//! - `intel`: (✔️Enabled by default) Enables the Intel (XED) formatter
//! - `masm`: (✔️Enabled by default) Enables the masm formatter
//! - `nasm`: (✔️Enabled by default) Enables the nasm formatter
//! - `fast_fmt`: (✔️Enabled by default) Enables `FastFormatter` (masm syntax) which is ~1.9x faster than the other formatters (the time includes decoding + formatting). Use it if formatting speed is more important than being able to re-assemble formatted instructions or if targeting wasm (this formatter uses less code).
//! - `db`: Enables creating `db`, `dw`, `dd`, `dq` instructions. It's not enabled by default because it's possible to store up to 16 bytes in the instruction and then use another method to read an enum value.
//! - `std`: (✔️Enabled by default) Enables the `std` crate. `std` or `no_std` must be defined, but not both.
//! - `no_std`: Enables `#![no_std]`. `std` or `no_std` must be defined, but not both. This feature uses the `alloc` crate (`rustc` `1.36.0+`) and the `hashbrown` crate.
//! - `exhaustive_enums`: Enables exhaustive enums, i.e., no enum has the `#[non_exhaustive]` attribute
//! - `no_vex`: Disables all `VEX` instructions. See below for more info.
//! - `no_evex`: Disables all `EVEX` instructions. See below for more info.
//! - `no_xop`: Disables all `XOP` instructions. See below for more info.
//! - `no_d3now`: Disables all `3DNow!` instructions. See below for more info.
//!
//! If you use `no_vex`, `no_evex`, `no_xop` or `no_d3now`, you should run the generator again (before building iced) to generate even smaller output.
//!
//! [`BlockEncoder`]: struct.BlockEncoder.html
//! [`OpCodeInfo`]: struct.OpCodeInfo.html
//!
//! ## How-tos
//!
//! - [Disassemble (decode and format instructions)](#disassemble-decode-and-format-instructions)
//! - [Create and encode instructions](#create-and-encode-instructions)
//! - [Disassemble with a symbol resolver](#disassemble-with-a-symbol-resolver)
//! - [Disassemble with colorized text](#disassemble-with-colorized-text)
//! - [Move code in memory (eg. hook a function)](#move-code-in-memory-eg-hook-a-function)
//! - [Get instruction info, eg. read/written regs/mem, control flow info, etc](#get-instruction-info-eg-readwritten-regsmem-control-flow-info-etc)
//! - [Get the virtual address of a memory operand](#get-the-virtual-address-of-a-memory-operand)
//! - [Disassemble old/deprecated CPU instructions](#disassemble-olddeprecated-cpu-instructions)
//!
//! ## Disassemble (decode and format instructions)
//!
//! This example uses a [`Decoder`] and one of the [`Formatter`]s to decode and format the code,
//! eg. [`GasFormatter`], [`IntelFormatter`], [`MasmFormatter`], [`NasmFormatter`], [`FastFormatter`].
//!
//! [`Decoder`]: struct.Decoder.html
//! [`Formatter`]: trait.Formatter.html
//! [`GasFormatter`]: struct.GasFormatter.html
//! [`IntelFormatter`]: struct.IntelFormatter.html
//! [`MasmFormatter`]: struct.MasmFormatter.html
//! [`NasmFormatter`]: struct.NasmFormatter.html
//! [`FastFormatter`]: struct.FastFormatter.html
//!
           
                                                                                   
   
      
                                              
                                                                 
                                                                 
                                                       
                                                       
                                                       
                                                                  
                                                            
                                                                             
                                                           
                                                                  
                                                                            
                                                                             
                                                           
      
                                        
                                 
                                                                                          
                                         
   
                                                                  
                                                                                                 
                                                                           
                                                 
   
                                                   
                                                         
                                                                 
   
                                            
                                       
   
                                                                                      
                                                     
   
                                                                                         
                                                             
                        
                                                                         
                                                            
                                    
                                                                                       
                                                         
                                                  
                                                 
   
                                                        
                           
                                                        
   
                                                                                   
                                                 
                                                                             
                                                                                   
                                         
                                    
             
                                                                
                                                                             
                                 
                 
             
                                    
         
     
   
                                                  
                                         
                                                        
                                   
                                                                                                       
                                                                                                       
                                                                                                       
                                                                                           
      
       
//!
//! ## Create and encode instructions
//!
//! This example uses a [`BlockEncoder`] to encode created [`Instruction`]s. This example needs the `db` feature because it creates `db` "instructions".
//!
//! [`BlockEncoder`]: struct.BlockEncoder.html
//! [`Instruction`]: struct.Instruction.html
//!
           
                   
                                                                                                  
                                                               
      
   
                                                
                         
   
                                                                               
                                                                                
                              
                                  
                                   
                              
                          
              
          
                                                                            
                                   
                       
         
   
                                    
   
                                                            
                                                                                
                                                                                
                                                                                
                    
                                                                                                     
                                                                   
                                                    
                            
                          
                                                                
           
                                                                                                       
                                                    
                            
                          
                                                                 
           
                    
                                                                                                    
                                                                                                       
                                                                             
                          
                                                                                                     
          
                                                             
                                                                                             
                                                         
                                                               
                                    
                   
                                                                                          
           
   
                                                                                             
                                   
                                                    
                            
                          
                                                                        
           
                                                         
                                                        
                                                                                      
                                                                                                   
   
                                                                                         
                                                                                           
                                                 
                                                      
                                                                                           
                                                                           
                                               
                                                                     
                                                                                            
                                                                   
                                 
          
   
                                                                             
                                                                           
                                               
                                       
                                       
                                                                 
                                                                
                                                                                  
                                   
                                                
                                                                
                                         
                           
                                                        
                                                             
         
                                                                                          
                                                                         
                       
                                           
                                                     
     
      
           
                                 
                                 
                                 
                                       
                               
                                            
                                      
                                             
                                      
                                      
                                         
                                             
                                               
                        
                                        
                                                
                        
                                                
      
       
//!
//! ## Disassemble with a symbol resolver
//!
//! Creates a custom [`SymbolResolver`] that is called by a [`Formatter`].
//!
//! [`SymbolResolver`]: trait.SymbolResolver.html
//! [`Formatter`]: trait.Formatter.html
//!
           
                   
                                                                                                     
      
                                  
   
                             
                                  
     
   
                                              
                  
                                                                                                    
                                             
                                   
                                                                 
                                                                                                  
                                                                                            
                                                                                   
                                                                             
                    
                    
             
         
     
   
                                            
                                                    
                                                                        
                                     
   
                                                               
                                                             
   
                                       
                                                                   
                                                           
                                                                              
   
                                                                               
                                       
                                              
   
                                        
                               
     
       
//!
//! ## Disassemble with colorized text
//!
//! Creates a custom [`FormatterOutput`] that is called by a [`Formatter`].
//!
//! This example will fail to compile unless you install the `colored` crate, see below.
//!
//! [`FormatterOutput`]: trait.FormatterOutput.html
//! [`Formatter`]: trait.Formatter.html
//!
                        
                                                
                                           
                   
                                                                                               
      
   
                                                                  
                              
                                              
     
   
                            
                              
                                    
         
     
   
                                                
                                                                  
                                                                                    
                                                         
                                                      
         
     
   
                                          
                                 
                                                                                          
                                         
   
                                                  
                                                                
                                                  
                                         
                               
                                                                                        
                                                        
                                                   
                                                              
             
                       
         
     
   
                                                                     
                    
                                                                                           
                                                                                      
                                                           
                                                         
                           
         
     
   
                                         
                                                        
                                   
                                                                                                       
                                                                                                       
                                                                                                       
                                                                                           
      
       
//!
//! ## Move code in memory (eg. hook a function)
//!
//! Uses instruction info API and the encoder to patch a function to jump to the programmer's function.
//!
           
                   
                                                                                                 
                                                             
      
   
                                                                                 
                                                                                         
                                                                                    
                                                                                       
      
                                                                                       
                                                                       
      
                                                                                       
                                                                                    
                                                                                           
                                                                                          
                              
   
      
                                              
                  
                                      
                                      
                             
                             
                             
                                       
                                 
                                                
                                
                                       
                                               
                                                
                                
   
                            
                                              
                            
                             
                                       
                                 
                                                
                                
                                       
                                               
                                                
                                
   
               
                                      
                                      
                             
                             
                                          
      
                                      
                                                 
                                   
                                                     
   
                                                                                                  
                                         
   
                                                                   
                                     
                                    
                                                                                  
                                                       
                                    
                                
                                                                 
                                   
                                          
                                              
                                   
                                        
             
                                              
                      
             
   
                                        
                                       
   
                                                     
                                                                 
                                                                 
                                                                                                 
                                                                      
                     
                                                                   
                 
   
                                           
                                                
                                     
                                   
                                           
                                        
                                               
                                                                                           
             
         
                                         
                                        
         
                                               
                                                                                                 
                                                                                   
                                    
                                                               
                                                                 
                                            
                    
                                             
             
          
                
                             
                                                                                                
         
   
                                                                                     
                                                                                          
                                                                     
          
                                                                                            
                                       
          
                                                                                            
                                                                                         
                                                                                             
                                                                  
                                                                                      
                                                                                                       
                                                                                                      
                                          
                                 
          
                                          
   
                                                                                         
                                                                                           
                                           
                                                                             
                                                     
                                                    
                                    
                              
                                           
                         
                    
         
                                             
                                     
   
                         
                                             
                                                     
   
                                     
                                
                                                       
     
   
                                          
                                                 
                                       
                                                                                         
                           
                                         
                           
                                                        
                                                             
         
                   
     
   
                                         
                                                        
                                   
                                                                                                       
                                                                                                       
                                                                                                       
                                                                                           
      
       
//!
//! ## Get instruction info, eg. read/written regs/mem, control flow info, etc
//!
//! Shows how to get used registers/memory and other info. It uses [`Instruction`] methods
//! and an [`InstructionInfoFactory`] to get this info.
//!
//! [`Instruction`]: struct.Instruction.html
//! [`InstructionInfoFactory`]: struct.InstructionInfoFactory.html
//!
           
                   
                                                                                                        
      
   
      
                                              
                                      
                         
                                   
                        
                     
                          
                         
                         
                                         
                      
                        
                       
                       
                    
                          
                          
                                            
                                      
                         
                                   
                        
                     
                          
                         
                         
                                         
                      
                        
                       
                       
                    
                          
                          
                                            
                             
                         
                             
                        
                      
                      
                         
                         
                        
                       
                       
                          
                               
                                                          
                             
                         
                             
                        
                      
                      
                         
                         
                        
                       
                       
                          
                               
                                                          
                             
                         
                             
                        
                      
                      
                         
                         
                        
                       
                       
                          
                               
                                                          
                                       
                         
                               
                        
                     
                       
                         
                         
                                         
                        
                              
                    
                
                           
                          
                                 
                            
                                     
                        
                     
                            
                         
                         
                                      
                                              
                                               
                            
                       
                       
                       
                               
                                            
                         
                                   
                        
                     
                          
                         
                         
                                         
                      
                        
                       
                    
                       
                           
                                                 
                                
                         
                                   
                        
                     
                          
                         
                         
                                  
                              
                            
                                               
                            
                       
                    
                       
                               
                          
                                       
                         
                                   
                        
                     
                          
                         
                         
                                         
                      
                        
                       
                       
                    
                          
                          
                                            
                                           
                         
                                   
                        
                     
                          
                         
                         
                                         
                      
                        
                       
                    
                       
                          
                                                 
                                            
                         
                               
                        
                     
                       
                         
                         
                                         
                        
                              
                    
                
                           
                                
                         
                                   
                        
                     
                          
                              
                         
                                  
                          
                            
                                               
                        
                       
                    
                       
                           
      
                                                 
                                                                                                 
                                         
   
                                                                                
                                                                                
                                                            
                                                             
                                               
                                    
                                           
   
                                                                                                  
                                                                                                   
                                                                                              
                                             
                                                               
   
                                                                                            
                                                                                         
                                                      
   
                                          
                                                 
                                                            
                                                                 
                                                                          
                                                             
                                                             
                                                     
                     
                                       
                     
                                     
                           
                                                 
                                             
                                  
              
                                                                    
                                           
                         
                                                              
                                                  
                                               
                  
             
                                      
                                              
                                                                            
                        
                                                                          
                 
                         
                                                 
                                                                         
                  
             
                                        
                         
                                                           
                                               
                                            
                  
             
                                         
                         
                                                              
                                                
                                             
                  
             
                                             
                                                                                  
             
                                                              
                                                                             
             
                                                        
                                                                            
             
                                                           
                                                                                  
             
                                                           
                                                                                  
             
                                                       
                                                                          
             
                                                             
                                                                                      
             
                                                            
                                                                                    
             
                                          
                                                            
                                                                             
                                                          
                                  
                                                              
                     
                          
                 
             
                                          
                                                                       
             
                                            
                                                                  
             
                                                   
                                                         
             
                                                
                                                         
             
         
     
   
                                 
                                             
                               
                                  
             
                           
         
   
                                   
                                       
                                  
         
                                       
                                  
         
                                       
                                  
         
                                       
                                  
         
                                       
                                  
         
                                       
                                  
         
                                       
                                  
         
                                       
                                  
         
                                       
                                  
         
                                        
                                   
         
                          
                                   
         
          
     
   
                                         
                                                        
                                   
                                                                                                       
                                                                                                       
                                                                                                       
                                                                                           
      
       
//!
//! ## Get the virtual address of a memory operand
//!
           
                                                      
   
                                                
                                        
                                                        
                                                                        
                                     
   
                                                                                            
                            
                                                                                   
                                                                                     
                                                             
                                                             
                          
             
           
                                                    
     
       
//!
//! ## Disassemble old/deprecated CPU instructions
//!
           
                                                                                   
   
      
                                              
                               
                         
                        
                  
                           
                     
                             
                    
                    
      
                                                   
                        
                      
                                
                                   
                          
                             
                          
                             
                    
                       
                            
                             
                       
                       
                              
                             
                      
                       
                      
                       
          
   
                                                                                       
                                
                                                                                  
                                                                                    
                                                                                   
                                          
                                                        
                                    
                                   
                                       
                                      
                                                                   
                                    
   
                                                 
                                                                        
                                       
   
                                                     
                                    
                                                 
   
                           
                                                        
   
                                                             
         
     
       
//!
//! ## Minimum supported `rustc` version
//!
//! iced-x86 supports `rustc` `1.20.0` or later.
//! This is checked in CI builds where the minimum supported version and the latest stable version are used to build the source code and run tests.
//!
//! If you use an older version of `rustc`, you may need to update the versions of some iced-x86 dependencies because `cargo` prefers to use the latest version which may not support your `rustc`.
//! Eg. iced-x86 needs `lazy_static` `1.1.1` (or later), but `cargo` wants to use the latest version which is currently `1.4.0` and it doesn't support the minimum supported `rustc` version.
//! Here's how you can force a compatible version of any iced-x86 dependency without updating iced-x86's `Cargo.toml`:
//!
         
                           
                                                      
       
//!
//! Bumping the minimum supported version of `rustc` is considered a minor breaking change. The minor version of iced-x86 will be incremented.

                                                                                       
                                                          
#![allow(unknown_lints)]
#![allow(bare_trait_objects)] // Not supported if < 1.27.0
#![warn(absolute_paths_not_starting_with_crate)]
#![warn(anonymous_parameters)]
#![warn(deprecated_in_future)]
#![warn(keyword_idents)]
#![warn(meta_variable_misuse)]
#![warn(missing_copy_implementations)]
#![warn(missing_debug_implementations)]
#![warn(missing_docs)]
#![warn(non_ascii_idents)]
#![warn(trivial_casts)]
#![warn(trivial_numeric_casts)]
#![warn(unused_extern_crates)]
#![warn(unused_import_braces)]
#![warn(unused_labels)]
#![warn(unused_lifetimes)]
#![warn(unused_must_use)]
#![warn(unused_qualifications)]
#![warn(unused_results)]
#![cfg_attr(feature = "cargo-clippy", allow(clippy::cast_lossless))]
#![cfg_attr(feature = "cargo-clippy", allow(clippy::collapsible_if))]
#![cfg_attr(feature = "cargo-clippy", allow(clippy::field_reassign_with_default))]
#![cfg_attr(feature = "cargo-clippy", allow(clippy::manual_range_contains))]
#![cfg_attr(feature = "cargo-clippy", allow(clippy::manual_strip))] // Not supported if < 1.45.0
#![cfg_attr(feature = "cargo-clippy", allow(clippy::match_like_matches_macro))] // Not supported if < 1.42.0
#![cfg_attr(feature = "cargo-clippy", allow(clippy::match_ref_pats))] // Not supported if < 1.26.0
#![cfg_attr(feature = "cargo-clippy", allow(clippy::needless_lifetimes))] // Not supported if < 1.31.0
#![cfg_attr(feature = "cargo-clippy", allow(clippy::ptr_eq))]
#![cfg_attr(feature = "cargo-clippy", allow(clippy::ptr_offset_with_cast))] // Not supported if < 1.26.0
#![cfg_attr(feature = "cargo-clippy", allow(clippy::too_many_arguments))]
#![cfg_attr(feature = "cargo-clippy", allow(clippy::type_complexity))]
#![cfg_attr(feature = "cargo-clippy", allow(clippy::wrong_self_convention))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::clone_on_ref_ptr))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::dbg_macro))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::debug_assert_with_mut_call))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::default_trait_access))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::doc_markdown))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::empty_line_after_outer_attr))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::explicit_into_iter_loop))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::explicit_iter_loop))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::fallible_impl_from))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::implicit_saturating_sub))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::large_digit_groups))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::let_unit_value))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::match_bool))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::missing_errors_doc))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::missing_inline_in_public_items))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::must_use_candidate))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::needless_borrow))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::print_stdout))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::rc_buffer))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::redundant_closure_for_method_calls))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::redundant_closure))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::same_functions_in_if_condition))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::todo))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::unimplemented))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::unnested_or_patterns))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::unreadable_literal))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::unused_self))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::used_underscore_binding))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::useless_let_if_seq))]
#![cfg_attr(feature = "cargo-clippy", warn(clippy::useless_transmute))]
#![cfg_attr(not(feature = "std"), no_std)]

// This should be the only place in the source code that uses no_std
#[cfg(all(feature = "std", feature = "no_std"))]
compile_error!("`std` and `no_std` features can't be used at the same time");
#[cfg(all(not(feature = "std"), not(feature = "no_std")))]
compile_error!("`std` or `no_std` feature must be defined");

#[cfg(all(
	has_alloc,
	any(not(feature = "std"), feature = "encoder", feature = "gas", feature = "intel", feature = "masm", feature = "nasm", feature = "fast_fmt")
))]
#[cfg_attr(
	all(has_alloc, any(feature = "encoder", feature = "gas", feature = "intel", feature = "masm", feature = "nasm", feature = "fast_fmt")),
	macro_use
)]
extern crate alloc;
#[cfg(feature = "std")]
extern crate core;
#[cfg(any(feature = "decoder", feature = "encoder", feature = "gas", feature = "intel", feature = "masm", feature = "nasm", feature = "fast_fmt"))]
#[cfg_attr(
	any(feature = "decoder", feature = "encoder", feature = "gas", feature = "intel", feature = "masm", feature = "nasm", feature = "fast_fmt"),
	macro_use
)]
extern crate lazy_static;
#[macro_use]
extern crate static_assertions;
#[cfg(not(feature = "std"))]
#[cfg(all(feature = "encoder", feature = "block_encoder"))]
extern crate hashbrown;

#[cfg(all(feature = "encoder", feature = "block_encoder"))]
mod block_enc;
mod code;
#[cfg(any(feature = "decoder", feature = "encoder"))]
mod constant_offsets;
#[cfg(any(feature = "decoder", feature = "gas", feature = "intel", feature = "masm", feature = "nasm", feature = "fast_fmt"))]
mod data_reader;
#[cfg(feature = "decoder")]
mod decoder;
#[cfg(feature = "encoder")]
mod encoder;
mod enums;
#[cfg(any(feature = "gas", feature = "intel", feature = "masm", feature = "nasm", feature = "fast_fmt"))]
mod formatter;
pub(crate) mod iced_constants;
mod iced_error;
mod iced_features;
#[cfg(feature = "instr_info")]
mod info;
mod instruction;
mod instruction_internal;
mod instruction_memory_sizes;
mod instruction_op_counts;
mod memory_size;
mod mnemonic;
mod mnemonics;
mod register;
            
                    
            
                          
#[cfg(any(feature = "decoder", feature = "encoder"))]
mod tuple_type_tbl;

#[cfg(all(feature = "encoder", feature = "block_encoder"))]
pub use self::block_enc::*;
pub use self::code::*;
#[cfg(any(feature = "decoder", feature = "encoder"))]
pub use self::constant_offsets::*;
#[cfg(feature = "decoder")]
pub use self::decoder::*;
#[cfg(feature = "encoder")]
pub use self::encoder::*;
pub use self::enums::*;
#[cfg(any(feature = "gas", feature = "intel", feature = "masm", feature = "nasm", feature = "fast_fmt"))]
pub use self::formatter::*;
pub use self::iced_error::*;
pub use self::iced_features::*;
#[cfg(feature = "instr_info")]
pub use self::info::*;
pub use self::instruction::*;
pub use self::memory_size::*;
pub use self::mnemonic::*;
pub use self::register::*;
