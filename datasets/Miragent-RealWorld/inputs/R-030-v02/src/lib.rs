#![warn(clippy::all, clippy::pedantic, clippy::nursery)]
   
                      
                                      
                                                                                   
                                                                           

                                                                                                           
                                                                                                                 
                                                                                               
                                                                                                         
                                                      
                                                                                                                    

               

                                                                                              
                                                                                                             
                                                                            

                                                                                                                                                 

                                                                                                                                             
                                                                       

                                                                                               
                                                                           

          
   
            
                            
                              
                                                      
                                     
                            
                                
                           
                                              
    
  

#![cfg_attr(not(feature = "std"), no_std)]

#[cfg(not(feature = "std"))]
extern crate alloc;
#[cfg(not(feature = "std"))]
use alloc::{format, vec, vec::Vec};
#[cfg(feature = "serde")]
use serde::{
    de::{self, Deserialize, Deserializer, MapAccess, SeqAccess, Visitor},
    ser::{Serialize, SerializeStruct, Serializer},
};

use core::cmp::Eq;
use core::fmt;
use core::hash;
use core::iter::StepBy;
use core::ops::Index;
use core::ops::IndexMut;
use core::slice::Iter;
use core::slice::IterMut;
use core::{cmp, convert::TryInto};

#[doc(hidden)]
#[macro_export]
macro_rules! count {
    () => (0usize);
    ( $x:tt $($xs:tt)* ) => (1usize + $crate::count!($($xs)*));
}

/// Init a grid with values.
///
/// Each array within `[]` represents a row starting from top to button.
///
/// # Examples
///
/// In this example a grid of numbers from 1 to 9 is created:
///
///  
       
                   
                              
             
               
                                   
       
///
/// Note that each row must be of the same length. The following example will not compile:
///  
              
                   
                              
                                 
               
       
#[macro_export]
macro_rules! grid {
    () => {
        $crate::Grid::from_vec(vec![], 0)
    };
    ( [$( $x:expr ),* ]) => { {
        let vec = vec![$($x),*];
        let len  = vec.len();
        $crate::Grid::from_vec(vec, len)
    } };
    ( [$( $x0:expr ),*] $([$( $x:expr ),*])* ) => {
        {
            let mut _assert_width0 = [(); $crate::count!($($x0)*)];
            let cols = $crate::count!($($x0)*);
            let rows = 1usize;

            $(
                let _assert_width = [(); $crate::count!($($x)*)];
                _assert_width0 = _assert_width;
                let rows = rows + 1usize;
            )*

            let mut vec = Vec::with_capacity(rows.checked_mul(cols).unwrap());

            $( vec.push($x0); )*
            $( $( vec.push($x); )* )*

            $crate::Grid::from_vec(vec, cols)
        }
    };
}

/// Init a column-major grid with values.
///
/// Each array within `[]` represents a row starting from top to button.
///
/// # Examples
///
/// In this example a grid of numbers from 1 to 9 is created:
///
       
                      
                                 
             
               
                                    
                                
       
///
/// Note that each row must be of the same length. The following example will not compile:
///
              
                      
                                 
                                 
               
       
#[macro_export]
macro_rules! grid_cm {
    () => {
        $crate::Grid::from_vec_with_order(vec![], 0, $crate::Order::ColumnMajor)
    };
    ( [$( $x:expr ),* ]) => { {
        let vec = vec![$($x),*];
        let len  = vec.len();
        $crate::Grid::from_vec_with_order(vec, len, $crate::Order::ColumnMajor)
    } };
    ( [$( $x0:expr ),*] $([$( $x:expr ),*])* ) => {
        {
            let mut _assert_width0 = [(); $crate::count!($($x0)*)];
            let cols = $crate::count!($($x0)*);
            let rows = 1usize;

            $(
                let _assert_width = [(); $crate::count!($($x)*)];
                _assert_width0 = _assert_width;
                let rows = rows + 1usize;
            )*

            let vec = Vec::with_capacity(rows.checked_mul(cols).unwrap());
            let mut grid = $crate::Grid::from_vec_with_order(vec, cols, $crate::Order::ColumnMajor);

            grid.push_row(vec![$($x0),*]);
            $( grid.push_row(vec![$($x),*]); )*

            grid
        }
    };
}

/// Define the internal memory layout of the grid.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
#[cfg_attr(feature = "serde", derive(serde::Serialize, serde::Deserialize))]
pub enum Order {
    /// The data is ordered row by row.
    #[default]
    RowMajor,

    /// The data is ordered column by column.
    ColumnMajor,
}

impl Order {
    const fn counterpart(self) -> Self {
        match self {
            Self::RowMajor => Self::ColumnMajor,
            Self::ColumnMajor => Self::RowMajor,
        }
    }
}

/// Stores elements of a certain type in a 2D grid structure.
///
/// Uses a rust `Vec<T>` type to reference the grid data on the heap.
/// Also the internal memory layout as well as the number of
/// rows and columns are stored in the grid data structure.
///
/// The size limit of a grid is `rows * cols < usize`.
pub struct Grid<T> {
    data: Vec<T>,
    cols: usize,
    rows: usize,
    order: Order,
}

#[cfg(feature = "serde")]
impl<'de, T: Deserialize<'de>> Deserialize<'de> for Grid<T> {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: Deserializer<'de>,
    {
        use std::marker::PhantomData;
        #[derive(serde::Deserialize)]
        #[serde(field_identifier, rename_all = "lowercase")]
        enum Field {
            Data,
            Cols,
            Order,
        }

        struct GridVisitor<T> {
            _p: PhantomData<T>,
        }

        impl<'de, T: Deserialize<'de>> Visitor<'de> for GridVisitor<T> {
            type Value = Grid<T>;

            fn expecting(&self, formatter: &mut fmt::Formatter) -> fmt::Result {
                formatter.write_str("struct Grid")
            }

            fn visit_seq<V>(self, mut seq: V) -> Result<Grid<T>, V::Error>
            where
                V: SeqAccess<'de>,
            {
                let cols = seq
                    .next_element()?
                    .ok_or_else(|| de::Error::invalid_length(0, &self))?;
                let data = seq
                    .next_element()?
                    .ok_or_else(|| de::Error::invalid_length(1, &self))?;
                let order = seq.next_element()?.unwrap_or_default();
                Ok(Grid::from_vec_with_order(data, cols, order))
            }

            fn visit_map<V>(self, mut map: V) -> Result<Grid<T>, V::Error>
            where
                V: MapAccess<'de>,
            {
                let mut cols = None;
                let mut data = None;
                let mut order = None;
                while let Some(key) = map.next_key()? {
                    match key {
                        Field::Data => {
                            if data.is_some() {
                                return Err(de::Error::duplicate_field("data"));
                            }
                            data = Some(map.next_value()?);
                        }
                        Field::Cols => {
                            if cols.is_some() {
                                return Err(de::Error::duplicate_field("cols"));
                            }
                            cols = Some(map.next_value()?);
                        }
                        Field::Order => {
                            if order.is_some() {
                                return Err(de::Error::duplicate_field("order"));
                            }
                            order = Some(map.next_value()?);
                        }
                    }
                }
                let cols = cols.ok_or_else(|| de::Error::missing_field("cols"))?;
                let data = data.ok_or_else(|| de::Error::missing_field("data"))?;
                let order = order.unwrap_or_default();
                Ok(Grid::from_vec_with_order(data, cols, order))
            }
        }

        const FIELDS: &[&str] = &["cols", "data", "order"];
        deserializer.deserialize_struct("Grid", FIELDS, GridVisitor { _p: PhantomData })
    }
}

#[cfg(feature = "serde")]
impl<T: Serialize> Serialize for Grid<T> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        // 3 is the number of fields in the struct.
        let mut state = serializer.serialize_struct("Grid", 3)?;
        state.serialize_field("cols", &self.cols)?;
        state.serialize_field("data", &self.data)?;
        state.serialize_field("order", &self.order)?;
        state.end()
    }
}

impl<T> Grid<T> {
    /// Init a grid of size rows x columns with default values of the given type.
    /// For example this will generate a 2x3 grid of zeros:
    ///
           
                       
                                             
                                    
           
    ///
    /// If `rows == 0` or `cols == 0` the grid will be empty with no cols and rows.
    ///
    /// This create a grid with a row-major memory layout.
    /// If you need a column-major one, see [`new_with_order`](Grid::new_with_order).
    ///
    /// # Panics
    ///
    /// Panics if `rows * cols > usize::MAX`.
    #[must_use]
    #[inline]
    pub fn new(rows: usize, cols: usize) -> Self
    where
        T: Default,
    {
        Self::new_with_order(rows, cols, Order::default())
    }

    /// Same as [`new`](Self::new) but with a specific [`Order`].
    ///
    /// # Panics
    ///
    /// Panics if `rows * cols > usize::MAX`.
    pub fn new_with_order(rows: usize, cols: usize, order: Order) -> Self
    where
        T: Default,
    {
        if rows == 0 || cols == 0 {
            return Self {
                data: Vec::new(),
                rows: 0,
                cols: 0,
                order,
            };
        }
        let mut data = Vec::new();
        data.resize_with(rows.checked_mul(cols).unwrap(), T::default);
        Self {
            data,
            cols,
            rows,
            order,
        }
    }

    /// Init a grid of size rows x columns with the given data element.
    ///
    /// If `rows == 0` or `cols == 0` the grid will be empty with no cols and rows.
    ///
    /// This create a grid with a row-major memory layout.
    /// If you need a column-major one, see [`init_with_order`](Grid::init_with_order).
    ///
    /// # Panics
    ///
    /// Panics if `rows * cols > usize::MAX`.
    #[inline]
    pub fn init(rows: usize, cols: usize, data: T) -> Self
    where
        T: Clone,
    {
        Self::init_with_order(rows, cols, Order::default(), data)
    }

    /// Same as [`init`](Self::init) but with a specific [`Order`].
    ///
    /// # Panics
    ///
    /// Panics if `rows * cols > usize::MAX`.
    pub fn init_with_order(rows: usize, cols: usize, order: Order, data: T) -> Self
    where
        T: Clone,
    {
        if rows == 0 || cols == 0 {
            return Self {
                data: Vec::new(),
                rows: 0,
                cols: 0,
                order,
            };
        }
        Self {
            data: vec![data; rows.checked_mul(cols).unwrap()],
            cols,
            rows,
            order,
        }
    }

    /// Initialises an empty Grid with the capacity to store `cols * rows` elements.
    /// Similar to `Vec::with_capacity`.
    ///
    /// # Panics
    ///
    /// Panics if `rows * cols > usize::MAX` or if `rows * cols * size_of::<T>() > isize::MAX`
    #[must_use]
    pub fn with_capacity(rows: usize, cols: usize) -> Self {
        Self::with_capacity_and_order(rows, cols, Order::default())
    }

    /// Same as [`with_capacity`](Self::with_capacity) but with a specified [`Order`]
    ///
    /// # Panics
    ///
    /// Panics if `rows * cols > usize::MAX` or if `rows * cols * size_of::<T>() > isize::MAX`
    #[must_use]
    pub fn with_capacity_and_order(rows: usize, cols: usize, order: Order) -> Self {
        Self {
            data: Vec::with_capacity(rows.checked_mul(cols).unwrap()),
            cols: 0,
            rows: 0,
            order,
        }
    }

    /// Returns a grid from a vector with a given column length.
    /// The length of `vec` must be a multiple of `cols`.
    ///
    /// This create a grid with a row-major memory layout.
    /// If you need a column-major one, see [`from_vec_with_order`](Grid::from_vec_with_order).
    ///
    /// For example:
    ///
           
                       
                                                        
                                        
           
    ///
    /// will create a grid with the following layout:
    /// \[1,2,3\]
    /// \[4,5,6\]
    ///
    /// This example will fail, because `vec.len()` is not a multiple of `cols`:
    ///
                        
                       
                                           
           
    ///
    /// # Panics
    ///
    /// This panics if the vector length isn't a multiple of the number of columns.
    #[must_use]
    #[inline]
    pub fn from_vec(vec: Vec<T>, cols: usize) -> Self {
        Self::from_vec_with_order(vec, cols, Order::default())
    }

    /// Same as [`from_vec`](Self::from_vec) but with a specific [`Order`].
    ///
    /// # Panics
    ///
    /// This panics if the vector length isn't a multiple of the number of columns.
    #[must_use]
    pub fn from_vec_with_order(vec: Vec<T>, cols: usize, order: Order) -> Self {
        let rows = vec.len().checked_div(cols).unwrap_or(0);
        assert_eq!(
            rows * cols,
            vec.len(),
            "Vector length {:?} should be a multiple of cols = {:?}",
            vec.len(),
            cols
        );
        if rows == 0 || cols == 0 {
            Self {
                data: vec,
                rows: 0,
                cols: 0,
                order,
            }
        } else {
            Self {
                data: vec,
                rows,
                cols,
                order,
            }
        }
    }

    /// Returns the index of the coordinates in the internal vector.
    #[inline]
    #[must_use]
    const fn get_index(&self, row: usize, col: usize) -> usize {
        match self.order {
            Order::RowMajor => row * self.cols + col,
            Order::ColumnMajor => col * self.rows + row,
        }
    }

    /// Returns a reference to an element, without performing bound checks.
    /// Generally not recommended, use with caution!
    ///
    /// # Safety
    ///
    /// Calling this method with an out-of-bounds index is undefined behavior even if the resulting reference is not used.
    #[inline]
    #[must_use]
    pub unsafe fn get_unchecked(&self, row: impl Into<usize>, col: impl Into<usize>) -> &T {
        let index = self.get_index(row.into(), col.into());
        self.data.get_unchecked(index)
    }

    /// Returns a mutable reference to an element, without performing bound checks.
    /// Generally not recommended, use with caution!
    ///
    /// # Safety
    ///
    /// Calling this method with an out-of-bounds index is undefined behavior even if the resulting reference is not used.
    #[inline]
    #[must_use]
    pub unsafe fn get_unchecked_mut(
        &mut self,
        row: impl Into<usize>,
        col: impl Into<usize>,
    ) -> &mut T {
        let index = self.get_index(row.into(), col.into());
        self.data.get_unchecked_mut(index)
    }

    /// Access a certain element in the grid.
    /// Returns `None` if an element beyond the grid bounds is tried to be accessed.
    #[must_use]
    pub fn get(&self, row: impl TryInto<usize>, col: impl TryInto<usize>) -> Option<&T> {
        let row_usize = row.try_into().ok()?;
        let col_usize = col.try_into().ok()?;
        if row_usize < self.rows && col_usize < self.cols {
            unsafe { Some(self.get_unchecked(row_usize, col_usize)) }
        } else {
            None
        }
    }

    /// Mutable access to a certain element in the grid.
    /// Returns `None` if an element beyond the grid bounds is tried to be accessed.
    #[must_use]
    pub fn get_mut(
        &mut self,
        row: impl TryInto<usize>,
        col: impl TryInto<usize>,
    ) -> Option<&mut T> {
        let row_usize = row.try_into().ok()?;
        let col_usize = col.try_into().ok()?;
        if row_usize < self.rows && col_usize < self.cols {
            unsafe { Some(self.get_unchecked_mut(row_usize, col_usize)) }
        } else {
            None
        }
    }

    /// Returns the size of the grid as a two element tuple.
    /// First element are the number of rows and the second the columns.
    #[must_use]
    pub const fn size(&self) -> (usize, usize) {
        (self.rows, self.cols)
    }

    /// Returns the number of rows of the grid.
    #[must_use]
    pub const fn rows(&self) -> usize {
        self.rows
    }

    /// Returns the number of columns of the grid.
    #[must_use]
    pub const fn cols(&self) -> usize {
        self.cols
    }

    /// Returns the internal memory layout of the grid.
    #[must_use]
    pub const fn order(&self) -> Order {
        self.order
    }

    /// Returns `true` if the grid contains no elements.
    /// For example:
           
                    
                                      
                                 
           
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.data.is_empty()
    }

    /// Clears the grid.
    ///
    /// This doesn't change the grid order.
    pub fn clear(&mut self) {
        self.rows = 0;
        self.cols = 0;
        self.data.clear();
    }

    /// Returns an iterator over the whole grid, starting from the first row and column.
    ///
    /// The iteration order is dependant on the internal memory layout.
    /// If you need a specific order, see [`iter_rows`](Grid::iter_rows) or
    /// [`iter_cols`](Grid::iter_cols).
    ///
           
                    
                                               
                                   
                                          
                                          
                                          
                                          
                                      
           
    pub fn iter(&self) -> Iter<T> {
        self.data.iter()
    }

    /// Returns an mutable iterator over the whole grid that allows modifying each value.
    ///
    /// The iteration order is dependant on the internal memory layout.
    ///
           
                    
                                                   
                                       
                               
                                       
                            
           
    pub fn iter_mut(&mut self) -> IterMut<T> {
        self.data.iter_mut()
    }

    /// Returns an iterator over a column.
    ///
    /// # Examples
    ///
           
                    
                                                       
                                            
                                              
                                              
                                          
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a row-major memory layout,
    /// which is the default.
    ///
    /// # Panics
    ///
    /// Panics if the col index is out of bounds.
    pub fn iter_col(&self, col: usize) -> StepBy<Iter<T>> {
        assert!(
            col < self.cols,
            "out of bounds. Column must be less than {:?}, but is {:?}",
            self.cols,
            col
        );
        match self.order {
            Order::RowMajor => self.data[col..].iter().step_by(self.cols),
            Order::ColumnMajor => {
                let start = col * self.rows;
                self.data[start..(start + self.rows)].iter().step_by(1)
            }
        }
    }

    /// Returns a mutable iterator over a column.
    ///
    /// # Examples
    ///
           
                    
                                                           
                                                
                                   
                                       
                            
                                     
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a row-major memory layout,
    /// which is the default.
    ///
    /// # Panics
    ///
    /// Panics if the col index is out of bounds.
    pub fn iter_col_mut(&mut self, col: usize) -> StepBy<IterMut<T>> {
        assert!(
            col < self.cols,
            "out of bounds. Column must be less than {:?}, but is {:?}",
            self.cols,
            col
        );
        match self.order {
            Order::RowMajor => self.data[col..].iter_mut().step_by(self.cols),
            Order::ColumnMajor => {
                let start = col * self.rows;
                self.data[start..(start + self.rows)].iter_mut().step_by(1)
            }
        }
    }

    /// Returns an iterator over a row.
    ///
    /// # Examples
    ///
           
                    
                                                       
                                            
                                              
                                              
                                              
                                          
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a column-major memory layout.
    ///
    /// # Panics
    ///
    /// Panics if the row index is out of bounds.
    pub fn iter_row(&self, row: usize) -> StepBy<Iter<T>> {
        assert!(
            row < self.rows,
            "out of bounds. Row must be less than {:?}, but is {:?}",
            self.rows,
            row
        );
        match self.order {
            Order::RowMajor => {
                let start = row * self.cols;
                self.data[start..(start + self.cols)].iter().step_by(1)
            }
            Order::ColumnMajor => self.data[row..].iter().step_by(self.rows),
        }
    }

    /// Returns a mutable iterator over a row.
    ///
    /// # Examples
    ///
           
                    
                                                           
                                                
                                   
                            
                                     
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a column-major memory layout.
    ///
    /// # Panics
    ///
    /// Panics if the row index is out of bounds.
    pub fn iter_row_mut(&mut self, row: usize) -> StepBy<IterMut<T>> {
        assert!(
            row < self.rows,
            "out of bounds. Row must be less than {:?}, but is {:?}",
            self.rows,
            row
        );
        match self.order {
            Order::RowMajor => {
                let start = row * self.cols;
                self.data[start..(start + self.cols)].iter_mut().step_by(1)
            }
            Order::ColumnMajor => self.data[row..].iter_mut().step_by(self.rows),
        }
    }

    /// Traverse the grid with row and column indexes.
    ///
    /// The iteration order is dependent on the internal memory layout,
    /// but the indexes will be accurate either way.
    ///
    /// # Examples
    ///
           
                    
                                               
                                           
                                                    
           
    ///
    /// Or simply unpack in a `for` loop:
    ///
           
                    
                                               
                                                    
                                                                    
         
           
    pub fn indexed_iter(&self) -> impl Iterator<Item = ((usize, usize), &T)> {
        self.data.iter().enumerate().map(move |(idx, i)| {
            let position = match self.order {
                Order::RowMajor => (idx / self.cols, idx % self.cols),
                Order::ColumnMajor => (idx % self.rows, idx / self.rows),
            };
            (position, i)
        })
    }

    /// Traverse the grid with row and column indexes,
    /// and mutable access to each element.
    ///
    /// The iteration order is dependent on the internal memory layout,
    /// but the indexes will be accurate either way.
    ///
    /// # Examples
    ///
           
                    
                                                   
                                               
                                                        
           
    ///
    /// Or simply unpack in a `for` loop:
    ///
           
                    
                                                   
                                                        
                    
                                                                    
         
       
                                    
                                    
                                    
                                    
           
    pub fn indexed_iter_mut(&mut self) -> impl Iterator<Item = ((usize, usize), &mut T)> {
        let order = self.order;
        let cols = self.cols;
        let rows = self.rows;

        self.data.iter_mut().enumerate().map(move |(idx, i)| {
            let position = match order {
                Order::RowMajor => (idx / cols, idx % cols),
                Order::ColumnMajor => (idx % rows, idx / rows),
            };
            (position, i)
        })
    }

    /// Consume grid the grid with row and column indexes.
    ///
    /// The iteration order is dependent on the internal memory layout,
    /// but the indexes will be accurate either way.
    ///
    /// # Examples
    ///
           
                    
                        
       
                                                                                       
                                                
                                                            
           
    ///
    /// Or simply unpack in a `for` loop:
    ///
           
                    
                        
       
                                                                                        
                                                         
                                                                    
         
           
    pub fn indexed_into_iter(self) -> impl Iterator<Item = ((usize, usize), T)> {
        let Self {
            data,
            cols,
            rows,
            order,
        } = self;
        data.into_iter().enumerate().map(move |(idx, i)| {
            let position = match order {
                Order::RowMajor => (idx / cols, idx % cols),
                Order::ColumnMajor => (idx % rows, idx / rows),
            };
            (position, i)
        })
    }

    /// Add a new row to the grid.
    ///
    /// # Examples
    ///
           
                    
                                                           
                              
                           
                                   
                                    
                                    
                                    
           
    ///
    /// Can also be used to init an empty grid:
    ///
           
                    
                                         
                              
                           
                                        
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a column-major memory layout.
    ///
    /// # Panics
    ///
    /// Panics if:
    ///  - the grid is not empty and `row.len() != grid.cols()`
    ///  - `row.len() == 0`
    pub fn push_row(&mut self, row: Vec<T>) {
        assert_ne!(row.len(), 0);
        assert!(
            !(self.rows > 0 && row.len() != self.cols),
            "pushed row does not match. Length must be {:?}, but was {:?}.",
            self.cols,
            row.len()
        );
        self.data.extend(row);
        if self.order == Order::ColumnMajor {
            for i in (1..self.cols).rev() {
                let col_idx = i * self.rows;
                self.data[col_idx..col_idx + self.rows + i].rotate_right(i);
            }
        }
        self.rows += 1;
        if self.cols == 0 {
            self.cols = self.data.len();
        }
    }

    /// Add a new column to the grid.
    ///
    /// # Examples
    ///
           
                    
                                                           
                            
                           
                                   
                                    
                                    
           
    ///
    /// Can also be used to init an empty grid:
    ///
           
                    
                                         
                              
                           
                                        
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a row-major memory layout,
    /// which is the default.
    ///
    /// # Panics
    ///
    /// Panics if:
    ///  - the grid is not empty and `col.len() != grid.rows()`
    ///  - `col.len() == 0`
    pub fn push_col(&mut self, col: Vec<T>) {
        assert_ne!(col.len(), 0);
        assert!(
            !(self.cols > 0 && col.len() != self.rows),
            "pushed column does not match. Length must be {:?}, but was {:?}.",
            self.rows,
            col.len()
        );
        self.data.extend(col);
        if self.order == Order::RowMajor {
            for i in (1..self.rows).rev() {
                let row_idx = i * self.cols;
                self.data[row_idx..row_idx + self.cols + i].rotate_right(i);
            }
        }
        self.cols += 1;
        if self.rows == 0 {
            self.rows = self.data.len();
        }
    }

    /// Removes the last row from a grid and returns it, or None if it is empty.
    ///
    /// # Examples
           
                    
                                             
                                                      
                                                      
                                         
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a column-major memory layout.
    pub fn pop_row(&mut self) -> Option<Vec<T>> {
        if self.rows == 0 {
            return None;
        }
        if self.order == Order::ColumnMajor {
            for i in 1..self.cols {
                let col_idx = i * (self.rows - 1);
                self.data[col_idx..col_idx + self.rows + i - 1].rotate_left(i);
            }
        }
        let row = self.data.split_off(self.data.len() - self.cols);
        self.rows -= 1;
        if self.rows == 0 {
            self.cols = 0;
        }
        Some(row)
    }

    /// Remove a Row at the index and return a vector of it.
    ///
    /// # Examples
           
                    
                                              
                                                           
                                                        
                                                        
                                             
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a column-major memory layout.
    pub fn remove_row(&mut self, row_index: usize) -> Option<Vec<T>> {
        if self.cols == 0 || self.rows == 0 || row_index >= self.rows {
            return None;
        }
        let row = match self.order {
            Order::RowMajor => self
                .data
                .drain((row_index * self.cols)..((row_index + 1) * self.cols))
                .collect(),
            Order::ColumnMajor => {
                for i in 0..self.cols {
                    let col_idx = row_index + i * (self.rows - 1);
                    let end = cmp::min(col_idx + self.rows + i, self.data.len());
                    self.data[col_idx..end].rotate_left(i + 1);
                }
                self.data.split_off(self.data.len() - self.cols)
            }
        };
        self.rows -= 1;
        if self.rows == 0 {
            self.cols = 0;
        }
        Some(row)
    }

    /// Removes the last column from a grid and returns it, or None if it is empty.
    ///
    /// Note that this operation is much slower than the `pop_row()` because the memory layout
    /// of `Grid` is row-major and removing a column requires a lot of move operations.
    ///
    /// # Examples
           
                    
                                             
                                                    
                                                    
                                                    
                                         
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a row-major memory layout,
    /// which is the default.
    pub fn pop_col(&mut self) -> Option<Vec<T>> {
        if self.cols == 0 {
            return None;
        }
        if self.order == Order::RowMajor {
            for i in 1..self.rows {
                let row_idx = i * (self.cols - 1);
                self.data[row_idx..row_idx + self.cols + i - 1].rotate_left(i);
            }
        }
        let col = self.data.split_off(self.data.len() - self.rows);
        self.cols -= 1;
        if self.cols == 0 {
            self.rows = 0;
        }
        Some(col)
    }

    /// Remove a column at the index and return a vector of it.
    ///
    /// # Examples
           
                    
                                                                          
                                                              
                                                             
                                                              
                                                              
                                             
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a row-major memory layout,
    /// which is the default.
    pub fn remove_col(&mut self, col_index: usize) -> Option<Vec<T>> {
        if self.cols == 0 || self.rows == 0 || col_index >= self.cols {
            return None;
        }
        let col = match self.order {
            Order::RowMajor => {
                for i in 0..self.rows {
                    let row_idx = col_index + i * (self.cols - 1);
                    let end = cmp::min(row_idx + self.cols + i, self.data.len());
                    self.data[row_idx..end].rotate_left(i + 1);
                }
                self.data.split_off(self.data.len() - self.rows)
            }
            Order::ColumnMajor => self
                .data
                .drain((col_index * self.rows)..((col_index + 1) * self.rows))
                .collect(),
        };
        self.cols -= 1;
        if self.cols == 0 {
            self.rows = 0;
        }
        Some(col)
    }

    /// Insert a new row at the index and shifts all rows after down.
    ///
    /// # Examples
           
                    
                                             
                                        
                                                       
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a column-major memory layout.
    ///
    /// # Panics
    ///
    /// Panics if:
    /// - the grid is not empty and `row.len() != grid.cols()`.
    /// - the index is greater than the number of rows
    pub fn insert_row(&mut self, index: usize, row: Vec<T>) {
        let input_len = row.len();
        assert!(
            !(self.cols > 0 && input_len != self.cols),
            "Inserted row must be of length {}, but was {}.",
            self.cols,
            row.len()
        );
        assert!(
            index <= self.rows,
            "Out of range. Index was {}, but must be less or equal to {}.",
            index,
            self.rows
        );
        match self.order {
            Order::RowMajor => {
                fn compute_product(left: usize, right: usize) -> usize { left * right }
                let data_idx = compute_product(index, input_len);
                self.data.splice(data_idx..data_idx, row);
            }
            Order::ColumnMajor => {
                for (col_iter, row_val) in row.into_iter().enumerate() {
                    let left_operand = col_iter * self.rows + index;
                    let data_idx = left_operand + col_iter;
                    self.data.insert(data_idx, row_val);
                }
            }
        }
        self.cols = input_len;
        self.rows += 1;
    }

    /// Insert a new column at the index.
    ///
    /// Important! Insertion of columns is a lot slower than the lines insertion.
    /// This is because of the memory layout of the grid data structure.
    ///
    /// # Examples
           
                    
                                             
                                      
                                                   
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a row-major memory layout,
    /// which is the default.
    ///
    /// # Panics
    ///
    /// Panics if:
    /// - the grid is not empty and `col.len() != grid.rows()`.
    /// - the index is greater than the number of columns
    pub fn insert_col(&mut self, index: usize, col: Vec<T>) {
        let input_len = col.len();
        assert!(
            !(self.rows > 0 && input_len != self.rows),
            "Inserted col must be of length {}, but was {}.",
            self.rows,
            col.len()
        );
        assert!(
            index <= self.cols,
            "Out of range. Index was {}, but must be less or equal to {}.",
            index,
            self.cols
        );
        match self.order {
            Order::RowMajor => {
                for (row_iter, col_val) in col.into_iter().enumerate() {
                    let data_idx = row_iter * self.cols + index + row_iter;
                    self.data.insert(data_idx, col_val);
                }
            }
            Order::ColumnMajor => {
                let data_idx = index * input_len;
                self.data.splice(data_idx..data_idx, col);
            }
        }
        self.rows = input_len;
        self.cols += 1;
    }

    /// Returns a reference to the internal data structure of the grid.
    ///
    /// The order of the elements depends on the internal memory layout, which is
    /// row-major by default.
    ///
    /// # Examples
           
                    
                                         
                                  
                                             
           
    #[must_use]
    pub const fn flatten(&self) -> &Vec<T> {
        &self.data
    }

    /// Converts self into a vector without clones or allocation.
    ///
    /// The order of the elements depends on the internal memory layout, which is
    /// row-major by default.
    #[must_use]
    pub fn into_vec(self) -> Vec<T> {
        self.data
    }

    /// Transpose the grid so that columns become rows in new grid.
    ///
    /// This method changes the internal memory layout.
    pub fn transpose(&mut self) {
        self.order = self.order.counterpart();
        core::mem::swap(&mut self.rows, &mut self.cols);
    }

    /// Flip (or mirrors) the columns.
    ///
    /// # Examples
    ///
           
                    
                                             
                         
                                               
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a column-major memory layout.
    pub fn flip_cols(&mut self) {
        match self.order {
            Order::RowMajor => {
                for row in 0..self.rows {
                    let idx = row * self.cols;
                    self.data[idx..idx + self.cols].reverse();
                }
            }
            Order::ColumnMajor => {
                for col in 0..self.cols / 2 {
                    for row in 0..self.rows {
                        let cell1 = self.get_index(row, col);
                        let cell2 = self.get_index(row, self.cols - col - 1);
                        self.data.swap(cell1, cell2);
                    }
                }
            }
        }
    }

    /// Flip (or mirrors) the rows.
    ///
    /// # Examples
    ///
           
                    
                                             
                         
                                               
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a row-major memory layout,
    /// which is the default.
    pub fn flip_rows(&mut self) {
        match self.order {
            Order::RowMajor => {
                for row in 0..self.rows / 2 {
                    for col in 0..self.cols {
                        let cell1 = self.get_index(row, col);
                        let cell2 = self.get_index(self.rows - row - 1, col);
                        self.data.swap(cell1, cell2);
                    }
                }
            }
            Order::ColumnMajor => {
                for col in 0..self.cols {
                    let idx = col * self.rows;
                    self.data[idx..idx + self.rows].reverse();
                }
            }
        }
    }

    /// Rotate the grid 90° counter-clockwise.
    ///
    /// This method changes the internal memory layout.
    ///
    /// # Examples
    ///
           
                    
                                         
                           
                                            
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid initialy uses a column-major memory layout,
    /// which is the default.
    pub fn rotate_left(&mut self) {
        self.transpose();
        self.flip_rows();
    }

    /// Rotate the grid 90° clockwise.
    ///
    /// This method changes the internal memory layout.
    ///
    /// # Examples
    ///
           
                    
                                         
                            
                                            
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid initialy uses a row-major memory layout,
    /// which is the default.
    pub fn rotate_right(&mut self) {
        self.transpose();
        self.flip_cols();
    }

    /// Rotate the grid 180°.
    ///
    /// This method **doesn't** change the internal memory layout.
    ///
    /// # Examples
    ///
           
                    
                                             
                           
                                                
           
    ///
    /// # Performance
    ///
    /// The performances of this method is not affected by the internal memory layout.
    pub fn rotate_half(&mut self) {
        self.data.reverse();
    }

    /// Fills the grid with elements by cloning `value`.
    ///
    /// # Examples
    ///
           
                    
                                             
                     
                                                
           
    pub fn fill(&mut self, value: T)
    where
        T: Clone,
    {
        self.data.fill(value);
    }

    /// Fills the grid with elements returned by calling a closure repeatedly.
    ///
    /// This method uses a closure to create new values. If you'd rather
    /// [`Clone`] a given value, use [`fill`]. If you want to use the [`Default`]
    /// trait to generate values, you can pass [`Default::default`] as the
    /// argument.
    ///
    /// [`fill`]: Grid::fill
    ///
    /// # Examples
    ///
           
                    
                                             
                                         
                                                
           
    pub fn fill_with<F>(&mut self, f: F)
    where
        F: FnMut() -> T,
    {
        self.data.fill_with(f);
    }

    /// Returns a new grid with the same dimensions, but with each element transformed by the closure.
    ///
    /// # Examples
    ///
           
                    
                                     
                                           
                                                
       
                                     
                                           
                                                              
           
    pub fn map<U, F>(self, f: F) -> Grid<U>
    where
        F: FnMut(T) -> U,
    {
        Grid {
            data: self.data.into_iter().map(f).collect(),
            cols: self.cols,
            rows: self.rows,
            order: self.order,
        }
    }

    /// Returns a new grid with the same dimensions, but with each element
    /// transformed by the closure. Does not consume the grid.
    ///
    /// # Examples
    ///
           
                    
                                     
                                           
                                                
       
                                     
                                           
                                                              
           
    #[must_use]
    pub fn map_ref<U, F>(&self, f: F) -> Grid<U>
    where
        F: Fn(&T) -> U,
    {
        Grid {
            data: self.data.iter().map(f).collect(),
            cols: self.cols,
            rows: self.rows,
            order: self.order,
        }
    }

    /// Iterate over the rows of the grid. Each time an iterator over a single
    /// row is returned.
    ///
    /// An item in this iterator is equal to a call to `Grid.iter_row(row_index)`
    /// of the corresponding row.
    ///
    /// # Examples
    ///
           
                    
                                             
                                                                                  
                                                  
           
    #[must_use]
    pub const fn iter_rows(&self) -> GridRowIter<'_, T> {
        GridRowIter {
            grid: self,
            row_start_index: 0,
            row_end_index: self.rows,
        }
    }

    /// Iterate over the columns of the grid. Each time an iterator over a single
    /// column is returned.
    ///
    /// An item in this iterator is equal to a call to `Grid.iter_col(col_index)`
    /// of the corresponding column.
    ///
    /// # Examples
    ///
           
                    
                                             
                                                                                  
                                                   
           
    #[must_use]
    pub const fn iter_cols(&self) -> GridColIter<'_, T> {
        GridColIter {
            grid: self,
            col_start_index: 0,
            col_end_index: self.cols,
        }
    }

    /// Swaps two elements in the Grid.
    /// Similar to `Vec::swap()`.
    ///
    /// # Panics
    ///
    /// Panics if either index is out of bounds.
    pub fn swap(&mut self, (row_a, col_a): (usize, usize), (row_b, col_b): (usize, usize)) {
        assert!(
            !(row_a >= self.rows || col_a >= self.cols),
            "grid index out of bounds: ({row_a},{col_a}) out of ({},{})",
            self.rows,
            self.cols
        );
        assert!(
            !(row_b >= self.rows || col_b >= self.cols),
            "grid index out of bounds: ({row_b},{col_b}) out of ({},{})",
            self.rows,
            self.cols
        );

        let a_idx = self.get_index(row_a, col_a);
        let b_idx = self.get_index(row_b, col_b);

        self.data.swap(a_idx, b_idx);
    }
}

impl<T: Default> Grid<T> {
    /// Expands the grid with the given amount of rows filling the new rows with `T::default()`.
    /// If the grid has no rows or no columns, nothing will happen.
    ///
    /// # Examples
    ///
           
                    
                                                           
                            
                                   
                                    
                                    
                                    
                                    
                                    
                                    
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a column-major memory layout.
    pub fn expand_rows(&mut self, rows: usize) {
        if rows > 0 && self.cols > 0 {
            self.data
                .resize_with(self.data.len() + rows * self.cols, T::default);

            if self.order == Order::ColumnMajor {
                for row_added in 0..rows {
                    for i in (1..self.cols).rev() {
                        let total_rows = self.rows + row_added;
                        let col_idx = i * total_rows;
                        self.data[col_idx..col_idx + total_rows + i].rotate_right(i);
                    }
                }
            }
            self.rows += rows;
        }
    }

    /// Expands the grid with the given amount of cols filling the new cols with `T::default()`.
    /// If the grid has no rows or no columns, nothing will happen.
    ///
    /// # Examples
    ///
           
                    
                                                           
                            
                                   
                                    
                                    
                                    
                                    
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a row-major memory layout.
    pub fn expand_cols(&mut self, cols: usize) {
        if cols > 0 && self.rows > 0 {
            self.data
                .resize_with(self.data.len() + cols * self.rows, T::default);

            if self.order == Order::RowMajor {
                for col_added in 0..cols {
                    for i in (1..self.rows).rev() {
                        let total_cols = self.cols + col_added;
                        let row_idx = i * total_cols;
                        self.data[row_idx..row_idx + total_cols + i].rotate_right(i);
                    }
                }
            }
            self.cols += cols;
        }
    }

    /// Expands the grid by inserting a given amount of rows at the beginning, filling the new rows with `T::default()`.
    /// If the grid has no rows or no columns, nothing will happen.
    ///
    /// # Examples
    ///
           
                    
                                                           
                             
                                   
                                    
                                    
                                    
                                    
                                    
                                    
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a column-major memory layout.
    pub fn prepend_rows(&mut self, rows: usize) {
        if rows > 0 && self.cols > 0 {
            self.data
                .resize_with(self.data.len() + rows * self.cols, T::default);

            match self.order {
                Order::RowMajor => {
                    for i in (0..self.rows).rev() {
                        let s = i * self.cols;
                        let e = (i + rows + 1) * self.cols;
                        self.data[s..e].rotate_left(self.cols);
                    }
                }
                Order::ColumnMajor => {
                    for row_added in 0..rows {
                        for i in (0..self.cols).rev() {
                            let total_rows = self.rows + row_added;
                            let col_idx = i * total_rows;
                            self.data[col_idx..=col_idx + total_rows + i].rotate_right(i + 1);
                        }
                    }
                }
            }
            self.rows += rows;
        }
    }

    /// Expands the grid by inserting a given amount of columns at the beginning, filling the new columns with `T::default()`.
    /// If the grid has no rows or no columns, nothing will happen.
    ///
    /// # Examples
    ///
           
                    
                                                           
                             
                                   
                                    
                                    
                                    
                                    
           
    ///
    /// # Performance
    ///
    /// This method will be significantly slower if the grid uses a row-major memory layout.
    pub fn prepend_cols(&mut self, cols: usize) {
        if cols > 0 && self.rows > 0 {
            self.data
                .resize_with(self.data.len() + cols * self.rows, T::default);

            match self.order {
                Order::RowMajor => {
                    for col_added in 0..cols {
                        for i in (0..self.rows).rev() {
                            let total_cols = self.cols + col_added;
                            let row_idx = i * total_cols;
                            self.data[row_idx..=row_idx + total_cols + i].rotate_right(i + 1);
                        }
                    }
                }
                Order::ColumnMajor => {
                    for i in (0..self.cols).rev() {
                        let s = i * self.rows;
                        let e = (i + cols + 1) * self.rows;
                        self.data[s..e].rotate_left(self.rows);
                    }
                }
            }
            self.cols += cols;
        }
    }
}

impl<T> Default for Grid<T> {
    fn default() -> Self {
        Self {
            data: Vec::default(),
            cols: 0,
            rows: 0,
            order: Order::default(),
        }
    }
}

impl<T: Clone> Clone for Grid<T> {
    fn clone(&self) -> Self {
        Self {
            rows: self.rows,
            cols: self.cols,
            data: self.data.clone(),
            order: self.order,
        }
    }
}

impl<T: hash::Hash> hash::Hash for Grid<T> {
    #[inline]
    fn hash<H: hash::Hasher>(&self, state: &mut H) {
        self.rows.hash(state);
        self.cols.hash(state);
        self.order.hash(state);
        self.data.hash(state);
    }
}

impl<T> Index<(usize, usize)> for Grid<T> {
    type Output = T;

    #[inline]
    fn index(&self, (row, col): (usize, usize)) -> &T {
        assert!(
            !(row >= self.rows || col >= self.cols),
            "grid index out of bounds: ({row},{col}) out of ({},{})",
            self.rows,
            self.cols
        );
        let index = self.get_index(row, col);
        &self.data[index]
    }
}

impl<T> IndexMut<(usize, usize)> for Grid<T> {
    #[inline]
    fn index_mut(&mut self, (row, col): (usize, usize)) -> &mut T {
        assert!(
            !(row >= self.rows || col >= self.cols),
            "grid index out of bounds: ({row},{col}) out of ({},{})",
            self.rows,
            self.cols
        );
        let index = self.get_index(row, col);
        &mut self.data[index]
    }
}

impl<T> IntoIterator for Grid<T> {
    type IntoIter = <Vec<T> as IntoIterator>::IntoIter;
    type Item = T;

    fn into_iter(self) -> Self::IntoIter {
        self.data.into_iter()
    }
}

impl<'a, T> IntoIterator for &'a Grid<T> {
    type IntoIter = core::slice::Iter<'a, T>;
    type Item = &'a T;

    fn into_iter(self) -> Self::IntoIter {
        self.iter()
    }
}

impl<'a, T> IntoIterator for &'a mut Grid<T> {
    type IntoIter = core::slice::IterMut<'a, T>;
    type Item = &'a mut T;

    fn into_iter(self) -> Self::IntoIter {
        self.iter_mut()
    }
}

impl<T: fmt::Debug> fmt::Debug for Grid<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "[")?;
        if self.cols > 0 {
            if f.alternate() {
                writeln!(f)?;
                /*
                    WARNING

                    Compound types becoming enormous as the entire `fmt::Debug` width is applied to each item individually.
                    For tuples and structs define padding and precision arguments manually to improve readability.
                */
                let width = f.width().unwrap_or_else(|| {
                    // Conditionally calculate the longest item by default.
                    self.data
                        .iter()
                        .map(|i| format!("{i:?}").len())
                        .max()
                        .unwrap()
                });
                let precision = f.precision().unwrap_or(2);
                for mut row in self.iter_rows().map(Iterator::peekable) {
                    write!(f, "    [")?;
                    while let Some(item) = row.next() {
                        write!(f, " {item:width$.precision$?}")?;
                        if row.peek().is_some() {
                            write!(f, ",")?;
                        }
                    }
                    writeln!(f, "]")?;
                }
            } else {
                for row in self.iter_rows() {
                    f.debug_list().entries(row).finish()?;
                }
            }
        }
        write!(f, "]")
    }
}

impl<T: PartialEq> PartialEq for Grid<T> {
    fn eq(&self, other: &Self) -> bool {
        if self.rows != other.rows || self.cols != other.cols {
            return false;
        }
        if self.order == other.order {
            return self.data == other.data;
        }
        for (self_row, other_row) in core::iter::zip(self.iter_rows(), other.iter_rows()) {
            if self_row.ne(other_row) {
                return false;
            }
        }
        true
    }
}

impl<T: Eq> Eq for Grid<T> {}

impl<T> From<Vec<Vec<T>>> for Grid<T> {
    #[allow(clippy::redundant_closure_for_method_calls)]
    fn from(vec: Vec<Vec<T>>) -> Self {
        let cols = vec.first().map_or(0, |row| row.len());
        Self::from_vec_with_order(vec.into_iter().flatten().collect(), cols, Order::default())
    }
}

impl<T: Clone> From<&Vec<Vec<T>>> for Grid<T> {
    #[allow(clippy::redundant_closure_for_method_calls)]
    fn from(vec: &Vec<Vec<T>>) -> Self {
        let cols = vec.first().map_or(0, |row| row.len());
        Self::from_vec_with_order(
            vec.clone().into_iter().flatten().collect(),
            cols,
            Order::default(),
        )
    }
}

impl<T: Clone> From<&Vec<&Vec<T>>> for Grid<T> {
    #[allow(clippy::redundant_closure_for_method_calls)]
    fn from(vec: &Vec<&Vec<T>>) -> Self {
        let cols = vec.first().map_or(0, |row| row.len());
        Self::from_vec_with_order(
            vec.clone()
                .into_iter()
                .flat_map(|inner| inner.clone())
                .collect(),
            cols,
            Order::default(),
        )
    }
}

impl<T> From<(Vec<T>, usize)> for Grid<T> {
    fn from(value: (Vec<T>, usize)) -> Self {
        Self::from_vec_with_order(value.0, value.1, Order::default())
    }
}

impl<T: Clone> From<(&Vec<T>, usize)> for Grid<T> {
    fn from(value: (&Vec<T>, usize)) -> Self {
        Self::from_vec_with_order(value.0.clone(), value.1, Order::default())
    }
}

impl<T: Clone> From<(&Vec<T>, &usize)> for Grid<T> {
    fn from(value: (&Vec<T>, &usize)) -> Self {
        Self::from_vec_with_order(value.0.clone(), *value.1, Order::default())
    }
}

#[derive(Clone)]
pub struct GridRowIter<'a, T> {
    grid: &'a Grid<T>,
    row_start_index: usize,
    row_end_index: usize,
}

#[derive(Clone)]
pub struct GridColIter<'a, T> {
    grid: &'a Grid<T>,
    col_start_index: usize,
    col_end_index: usize,
}

impl<'a, T> Iterator for GridRowIter<'a, T> {
    type Item = StepBy<Iter<'a, T>>;

    fn next(&mut self) -> Option<Self::Item> {
        if self.row_start_index >= self.row_end_index {
            return None;
        }

        let row_iter = self.grid.iter_row(self.row_start_index);
        self.row_start_index += 1;
        Some(row_iter)
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        let size = self.row_end_index - self.row_start_index;
        (size, Some(size))
    }
}

impl<T> ExactSizeIterator for GridRowIter<'_, T> {}

impl<T> DoubleEndedIterator for GridRowIter<'_, T> {
    fn next_back(&mut self) -> Option<Self::Item> {
        if self.row_start_index >= self.row_end_index {
            return None;
        }

        let row_iter = self.grid.iter_row(self.row_end_index - 1);
        self.row_end_index -= 1;
        Some(row_iter)
    }
}

impl<'a, T> Iterator for GridColIter<'a, T> {
    type Item = StepBy<Iter<'a, T>>;

    fn next(&mut self) -> Option<Self::Item> {
        if self.col_start_index >= self.col_end_index {
            return None;
        }

        let col_iter = self.grid.iter_col(self.col_start_index);
        self.col_start_index += 1;
        Some(col_iter)
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        let size = self.col_end_index - self.col_start_index;
        (size, Some(size))
    }
}

impl<T> ExactSizeIterator for GridColIter<'_, T> {}

impl<T> DoubleEndedIterator for GridColIter<'_, T> {
    fn next_back(&mut self) -> Option<Self::Item> {
        if self.col_start_index >= self.col_end_index {
            return None;
        }

        let col_iter = self.grid.iter_col(self.col_end_index - 1);
        self.col_end_index -= 1;
        Some(col_iter)
    }
}

            
          
                 
                                
                              

                                                                                       
         
                                  
     
                                                                    
                                                                    
                                                                  
                                                                   
     

           
                      
                                                            
                                                            
     

           
                   
                                                 
                            
                                                         
     

           
                                
                                
                                                   
                                                            
     

           
                   
                                                 
                                      
                                
                                                
     

           
                                              
                                
                     
                                                       
                                                            
     

           
                   
                                                 
                                                    
                                
                     
                                                    
     

           
                      
                                                                                           
                                                                              
     

           
                   
                                                 
                            
                                                                                     
     

           
                                
                                                                    
                                              
                                                                              
     

           
                   
                                                 
                                      
                                                                 
                                           
     

           
                                              
                                       
                                       
                                       
                                                              
                                              
                                                                              
     

           
                   
                                                 
                                                    
                                       
                                       
                                    
                                                              
                                           
     

           
                                  
                                                       
                                                     
     

           
                        
                                                       
                                                     
     

           
                   
                                                 
                            
                                                           
     

           
                   
                                                 
                            
                                                           
     

           
                                     
                                  
                                               
                                                    
                                                        
     

           
                                             
                                                                                      
                                                        
     

           
                                   
                                                                                      
                                                        
     

           
                   
                                                 
                                       
                                                                                          
     

           
                   
                                                 
                                       
                                                                                          
     

           
                                                
                                  
                                               
                                                                                   
                                                        
     

           
                            
                                                                                                 
                                       
                                                                     
     

           
                   
                                                 
                                
                                                                                                 
                                       
     

           
                           
                                                                                       
                                          
                                                            
     

           
                                         
                                                                                                    
                                       
                                                                        
     

           
                   
                                                 
                                             
                                                                                                    
                                       
     

           
                                        
                                                                                          
                                          
                                                               
     

           
                            
                                                                                                 
                                       
                                                                     
     

           
                           
                                                                                       
                                          
                                                            
     

           
                   
                                                 
                                
                                                                                                 
                                       
     

           
                   
                                                 
                                       
                                                                                                 
                                          
     

           
                           
                                                                                                 
                                       
                                                                     
     

           
                                         
                                                                                                    
                                       
                                                                        
     

           
                                        
                                                                                          
                                          
                                                               
     

           
                   
                                                 
                                             
                                                                                                    
                                       
     

           
                   
                                                 
                                                    
                                                                                                    
                                          
     

           
                                        
                                                                                                    
                                       
                                                                        
     

           
                      
                                                                                              
                                                  
                                                         
                                                  
                                                      
                                                  
                                                     
                                         
                                                     
     

           
                      
                                                                                              
                                                        
                                                     
                                         
                                                     
     

           
                      
                                                                                                 
                                                     
                                        
                                                         
                                                     
                                                     
                                         
                                                     
     

           
                      
                                                                            
                                                                                          
                                                           
                                                            
                                                           
                                                           
                                                                           
                                                           
                                                               
                                                           
                                                     
                                         
                                                     
     

           
                        
                                                                                       
                                         
                                                     
     

           
                                   
                                                                                                 
                                                  
                                                            
                                                  
                                                         
                                                  
                                                        
                                         
                                                        
     

           
                                   
                                                                                                 
                                                        
                                                        
                                         
                                                        
     

           
                                   
                                                                                                    
                                                     
                                        
                                                            
                                                     
                                                        
                                         
                                                        
     

           
                                   
                                                                            
                                                                                             
                                                           
                                                            
                                                              
                                                           
                                                                              
                                                           
                                                                  
                                                           
                                                        
                                         
                                                        
     

           
                                     
                                                                                          
                                         
                                                        
     

           
                      
                                                                     
                                                     
                                                         
                                                     
                                                     
                                         
                                                     
     

           
                        
                                                           
                                         
                                                     
     

           
                                   
                                                                                                    
                                                     
                                                            
                                                     
                                                        
                                         
                                                        
     

           
                                     
                                                                                          
                                         
                                                        
     

           
                        
                                                     
                                   
                           
     

           
             
                                                     
                                                     
                           
     

           
                      
                                                     
                                                     
                           
     

           
                      
                                       
                                        
                                
     

           
                
                                                                                                   
                                                                                                    
                                
     

           
                                
                                                                                   
                                                                                       
                                
     

           
                           
                                
                                                 
                                
     

           
                        
                                     
                               
     

           
                   
                                                 
                                    
                                                                                                   
                             
     

           
                       
                                       
                             
                                  
                                   
                                                                               
     

           
                       
                                         
                                        
                                        
                                          
                                           
                        
                                                                                      
          
                                                           
     

           
                       
                                                          
                                 
                                                                       
     

           
                         
                                           
                                                
                                                                       
     

           
                   
                                                 
                              
                                                                     
                                 
                                      
     

           
                   
                                                 
                            
                                           
                              
     

           
                                    
                                                 
                                                                                            
                                   
                                                    
                                                              
     

           
                                    
                                                                                        
                                                                                              
                                           
                        
                                                                                      
          
                                                              
     

           
                                    
                                  
                                                                                  
                                 
                                                                          
     

           
                                      
                                                                                  
                                                
                                                                          
     

           
                   
                                                 
                                           
                                                                                        
                                 
                                      
     

           
                   
                                                 
                                         
                                                                                  
                              
     

           
                   
                                                     
                                  
                                                                     
     

           
                         
                                           
                                                
                                                                       
     

           
                   
                                                 
                         
                                           
                              
     

           
                   
                                                 
                              
                                                                     
                                 
                                                
     

           
                                
                                                                                                    
                                  
                                                                        
     

           
                                      
                                                                                  
                                                
                                                                          
     

           
                   
                                                 
                                      
                                                                          
                              
     

           
                   
                                                 
                                           
                                  
                                                                                                 
                                 
                                                
     

           
                      
                                                                                             
                            

                                        
                                                
                                   
                                   
                                                                              
     

           
                                   
                                                                                                
                            

                                        
                                                   
                                   
                                   
                                                                              
     

           
                           
                                                                                    
                            

                                        
                                                
                                   
                                   
                                                   
     

           
                                 
                                                     
                            

                                        
                                                
                                   
                                   
                                                      
     

           
                      
                                                                                             
                            

                                        
                                                
                                   
                                   
                                                                        
     

           
                                   
                                                                                                
                            

                                        
                                                   
                                   
                                   
                                                                        
     

           
                           
                                                                                       
                            

                                        
                                                
                                   
                                   
                                                      
     

           
                                 
                                                     
                            

                                        
                                                
                                   
                                   
                                                      
     

           
                       
                                                                                             
                             

                                        
                                                
                                   
                                   
                                                                              
     

           
                                    
                                                                                                
                             

                                        
                                                   
                                   
                                   
                                                                              
     

           
                            
                                                                                    
                             

                                        
                                                
                                   
                                   
                                                   
     

           
                                  
                                                     
                             

                                        
                                                
                                   
                                   
                                                      
     

           
                       
                                                                                             
                             

                                        
                                                
                                   
                                   
                                                                        
     

           
                                    
                                                                                                
                             

                                        
                                                   
                                   
                                   
                                                                        
     

           
                            
                                                                                       
                             

                                        
                                                
                                   
                                   
                                                      
     

           
                                  
                                                     
                             

                                        
                                                
                                   
                                   
                                                      
     

           
                   
                                                                                         
                                                     
                                      
     

           
                   
                                                 
                                
                                                                                         
                                 
     

           
                   
                                                 
                        
                                                                                   
                                 
     

           
                                
                                                                                            
                                                     
                                      
     

           
                   
                                                 
                                             
                                                                                            
                                 
     

           
                   
                                                 
                                     
                                                                                      
                                 
     

           
                       
                                                                                             
                                                         
                                                  
     

           
                   
                                                 
                                    
                                                                                             
                                     
     

           
                   
                                                 
                            
                                                                                       
                                     
     

           
                                    
                                                                                                
                                                         
                                                  
     

           
                   
                                                 
                                                 
                                                                                                
                                     
     

           
                   
                                                 
                                         
                                                                                          
                                     
     

           
                   
                                                                                         
                                                     
                                  
     

           
                   
                                                 
                                
                                                                                         
                                 
     

           
                   
                                                 
                        
                                                                                   
                                 
     

           
                                
                                                                                            
                                                     
                                  
     

           
                   
                                                 
                                             
                                                                                            
                                 
     

           
                   
                                                 
                                     
                                                                                      
                                 
     

           
                       
                                                                                             
                                                         
                                          
     

           
                   
                                                 
                                    
                                                                                             
                                     
     

           
                   
                                                 
                            
                                                                                       
                                     
     

           
                                    
                                                                                                
                                                         
                                          
     

           
                   
                                                 
                                                 
                                                                                                
                                     
     

           
                   
                                                 
                                         
                                                                                          
                                     
     

           
               
                                               
                                   
                                          
                                          
                                          
                                          
                                      
     

           
                    
                                               
                         
                               
         
     

           
                        
                                               
                          
                                
         
     

           
                        
                                                   
                     
                                              
     

           
                       
                                               
                                           
                                                    
                                                    
                                                    
                                                    
                                      
     

           
                             
                                             
                                           
                                      
     

           
                            
                                               
                                                
                                                   
                                                   
                                                   
                                                   
                                      
     

           
                                    
                                                                                                
                                           
                                                    
                                                    
                                                    
                                                    
                                      
     

           
                                          
                                                                            
                                           
                                      
     

           
                           
                                                   
                                               
                                                        
                                                        
                                                        
                                                        
                                      
     

           
                                 
                                                 
                                               
                                      
     

           
                                        
                                                                                                    
                                               
                                                        
                                                        
                                                        
                                                        
                                      
     

           
                                              
                                                                                
                                               
                                      
     

           
                
                                                  
                                  
                     
                                 
     

           
                         
                                              
                                  
     

           
                   
                                        
                              
                    
                              
                                      
                              
                            
                              
                            
                              
                            
                              
                                 
                              
     

           
                    
                                     
                                              
     

           
                  
                                              
                                                       
     

           
                   
                                                          
                                                                         
     

           
                           
                                                                                            
                                                                
     

           
                           
                                      
                                               
     

           
                         
                                   
                   
                   
                    
          

                                 
                 
                 
                 
   

                                                          

                                 
                    
                    
                    
   

                                                           
     

           
                           
                                    
                          
                         
                               
          

                                 
                          
                          
                          
   

                                                             

                                 
                                   
                                   
                                   
   

                                                             
     

           
                           
                                           
                               
                              
          

                                 
                                                     
                                                     
   

                                                          

                                 
                             
                             
   

                                                           
     

           
                                    
                        
                       
                          
                              
         

                     
                                                          
                      
                                       
                                              
                 
             
         

                                       
                                                                                
                                                                        
          

                                  
                                                                                                                        
                                                                                                           
    

                                                             
     

           
                                  
                                                                                            
                                 
              
              
   
                                                          
     

           
                
                                             
                                     
                           
                                                                     
                                                                       
     

                           
           
                   
                                                       
                                          
                                          
                                          
                                 
     

           
                     
                                             
                                                                     
     

           
                       
                                  
                                  
                                    
                                                                              
     

           
                          
                                        
                                        
                                          
                                                                     
                                                           
     

           
                        
                                                    
                                                               
     

           
                       
                                        
                                                        
     

           
                      
                                     
                                   
                                     
                                                   
                                                              
     

           
                           
                                                  
                                                                          
     

           
                         
                                          
                                                                  
     

           
               
                                       
                                                         

                                         
                                                             

                                         
                                                             
     

           
                   
                                                 
                      
                                     
     

           
                     
                                       
                                                     

                                        
                                                     
     

           
                          
                                                                   
                                                         

                                                                        
                                                                

                                                                        
                                                                
     

           
                   
                                                 
                                 
                                                                    
     

           
                                
                                                                      
                                                        

                                                                    
                                                     
     

           
              
                                             
                                                         
     

           
                   
                                                 
                     
                                                   
     

           
                    
                                             
                                                     

                                             
                                                     
     

           
                         
                                                                            
                                                                  
     

           
                   
                                                 
                                
                                                                                  
     

           
                               
                                                                         
                                                     

                                                                            
                                                        
     

           
                        
                               
                     

                                                          
                                 
                                                   
     

           
                                  
                               
                     

                                                                                        
                                 
                                                     
     

           
                   
                                                 
                                        
                               
                     

                                                                                             
     

           
                   
                                                 
                                   
                                                                                 
                
                                                           
                                                                             
          

                                                                                      
     

           
              
                                                                             
                                                     
     

           
                           
                                                                                
                                             
     

           
                   
                                                                             
                                         
     

           
                                
                                                                                
                                         
     

           
                  
                                                                                 
                                                             
     

           
                               
                                                                                    
                                                     
     

           
                       
                                                                                 
                                             
     

           
                                    
                                                                                    
                                             
     

           
                  
                                                                 
                                    
                                    
                                    
                                    
     

           
                   
                                                 
                          
                                       
                              
     

           
                   
                                                 
                          
                                       
                              
     

           
                      
                                           
                         
                                    
     

           
               
                                       
                                        
     

           
                    
                                                       
                         
                                                 
     

           
               
                                                       
                     
                                                                     
     

           
                    
                                                       
                                         
                                                                     
     

           
              
                                                   
                                         
                                                                         
     

           
                  
                                                   
                                              
                                                                         
     

           
                                                        
                    
                                                   
                                      
                        
                                          
                     
                       
                                           

                                                                                  
                                                           
     

           
                                                        
                        
                                                   
                                      
                        
                  
                                          
                     
                       
                                           

                                                                                        
                                                           
     

           
                               
                                                   
                                            
                                      
                                           
                                      
                                           
                                      
                                           
     

           
                                                        
                    
                                                   
                                      
                        
                                          
                     
                       

                                              

                                                                                  
                                                          
     

           
                                                        
                        
                                                   
                                      
                        
                  
                                          
                     
                       

                                              

                                                                                        
                                                          
     

           
                               
                                                   
                                            
                                      
                                           
                                      
                                           
                                      
                                           
                                      
                                           
     

           
                     
                                              
                                                         
                                                               
                                                         
                                                         
                                                         
                                                     
                                             
                                                     
     

           
                                  
                                           
                                             
                                                               
                                                         
                                                         
     

           
                                  
                                                                                                
                                                         
                                                                  
                                                         
                                                            
                                                         
                                                        
                                             
                                                        
     

           
                                               
                                                                                          
                                             
                                                                  
                                                         
                                                            
     

           
                     
                                                                          
                                                                 
                                                                 
                                                           
                                                                
                                                                               
                                                                 
                                                                 
                                                                 
                                                     
                                             
                                                     
     

           
                                  
                                           
                                             
                                                               
                                                         
                                                         
     

           
                                  
                                                                                   
                                                                                  
                                                                 
                                                                 
                                                              
                                                                
                                                    
                                                              
                                                                 
                                                                    
                                                                 
                                                        
                                             
                                                        
     

           
                                               
                                                                                          
                                             
                                                                  
                                                         
                                                            
     

           
                    
                                                                                       
                         
                                                               
     

           
                                 
                                                                                          
                         
                                                                  
     

           
                    
                                                                                       
                         
                                                               
     

           
                                 
                                                                                          
                         
                                                                  
     

           
                      
                                                                                             
                           
                                                                        
                                                 
     

           
                                   
                                                                                                
                           
                                                                     
                                                 
     

           
                       
                                                                                             
                            
                                                                        
                                                 
     

           
                                    
                                                                                                
                            
                                                                     
                                                 
     

           
                          
                                         
                                                
                                                        
                                                
                              
                              
     

           
                          
                                                
                                                
                                                        
                                                
                                  
                                  
     

           
               
                                         
                                  
                                         
                                   
     

           
                                                                              
                             
                                         
                                  
     

                             
                     
                     

               
                        
                                                     
                                                          
                                                                               
         

               
                          
                                                              
                                                                  
                                                  
         

               
                                     
                                                                                          
                                                                  
                                                                      
         
     
 
