                                            

                                                                           
                                                                                
                                 
   
                                                                                
                           
macro_rules! generate_mut_doc_comment {
    ($name:literal) => {
        concat!(
            "An in-place version of [`",
            $name,
            "()`].\n\nThis function does the same operation as [`",
            $name,
            "()`] but on the `&mut image`\npassed rather than cloning an `&image`. This is faster but you lose the\noriginal image."
        )
    };
}

                                                                            
                                                                                    
                                 
   
                                                                                
                           
macro_rules! generate_parallel_doc_comment {
    ($name:literal) => {
        concat!(
            "An parallel version of [`",
            $name,
            "()`].\n\nThis function does the same operation as [`",
            $name,
                                                                                                                                                                                                                                                         
        )
    };
}
