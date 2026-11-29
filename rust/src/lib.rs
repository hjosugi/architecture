//! Functional core for the application-design lab.
//!
//! Everything in this crate is pure: no clock, database, HTTP or randomness.
//! The imperative shell (an API, a CLI, a test harness) reads the inputs and
//! calls these functions. See `python/` and `java/` for the same decisions in
//! other languages.

#![forbid(unsafe_code)]

pub mod booking;
pub mod order;
pub mod ticket;
