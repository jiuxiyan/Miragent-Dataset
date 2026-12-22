//! R-111 · nalgebra 0.25.0 · functional tests of dynamic matrices and their JSON documents
//!
//! A matrix written to JSON and read back; a document read into a matrix and indexed; the product
//! of two matrices. These pass on the original and on the fixed release alike: shapes, components
//! and arithmetic are the interface the fix has to keep. The document read here is written in the
//! sequence form, the one every release reads; the original also writes a map form, which the
//! consulted release 0.27.1 does not read, so no document in the map form is given explicitly. The
//! round trip reads back what the release under test wrote itself.

use nalgebra::DMatrix;

fn matrix() -> DMatrix<f64> {
    DMatrix::from_row_slice(2, 3, &[1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
}

#[test]
fn dmatrix_round_trips_through_json() {
    let document = serde_json::to_string(&matrix()).expect("serialises");
    let restored: DMatrix<f64> = serde_json::from_str(&document).expect("deserialises");
    assert_eq!(restored.shape(), (2, 3));
    assert_eq!(restored, matrix());
}

#[test]
fn dmatrix_reads_a_document() {
    let restored: DMatrix<f64> = serde_json::from_str("[[1.0,4.0,2.0,5.0,3.0,6.0],2,3]").expect("deserialises");
    assert_eq!(restored.shape(), (2, 3));
    assert_eq!(restored[(0, 0)], 1.0);
    assert_eq!(restored[(1, 0)], 4.0);
    assert_eq!(restored[(1, 2)], 6.0);
    assert_eq!(restored.column(1).as_slice(), &[2.0, 5.0]);
}

#[test]
fn dmatrix_multiplies() {
    let a = DMatrix::from_row_slice(2, 3, &[1.0, 2.0, 3.0, 4.0, 5.0, 6.0]);
    let b = DMatrix::from_row_slice(3, 2, &[7.0, 8.0, 9.0, 10.0, 11.0, 12.0]);
    let product = a * b;
    assert_eq!(product.shape(), (2, 2));
    assert_eq!(product[(0, 0)], 58.0);
    assert_eq!(product[(0, 1)], 64.0);
    assert_eq!(product[(1, 0)], 139.0);
    assert_eq!(product[(1, 1)], 154.0);
}
