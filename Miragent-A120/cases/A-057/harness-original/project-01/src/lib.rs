#![forbid(unsafe_code)]
use std::sync::Arc;

use av_data::frame::{Frame, FrameBuffer, FrameError, MediaKind, PictureType, VideoInfo};
use av_data::pixel::formats::YUV444;
use av_data::timeinfo::TimeInfo;

pub struct SafeBuffer {
    plane: Vec<u8>,
}

impl SafeBuffer {
    pub fn new() -> Self {
        SafeBuffer { plane: vec![0u8; 16] }
    }
}

impl FrameBuffer for SafeBuffer {
    fn linesize(&self, _idx: usize) -> Result<usize, FrameError> {
        Ok(4)
    }
    fn count(&self) -> usize {
        1
    }
    fn as_slice_inner(&self, idx: usize) -> Result<&[u8], FrameError> {
        if idx == 0 {
            Ok(&self.plane)
        } else {
            Err(FrameError::InvalidIndex)
        }
    }
    fn as_mut_slice_inner(&mut self, idx: usize) -> Result<&mut [u8], FrameError> {
        if idx == 0 {
            Ok(&mut self.plane)
        } else {
            Err(FrameError::InvalidIndex)
        }
    }
}

pub fn build_frame() -> Frame {
    let kind = MediaKind::Video(VideoInfo {
        pic_type: PictureType::UNKNOWN,
        width: 2,
        height: 2,
        format: Arc::new(*YUV444),
    });
    Frame {
        kind,
        buf: Box::new(SafeBuffer::new()),
        t: TimeInfo::default(),
    }
}
