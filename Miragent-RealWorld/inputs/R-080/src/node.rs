//! Node implementation for the skip list.
//!
//! This module documents the internal design of skip list nodes.  A
//! user-facing version of this content, covering ownership, pointer
//! provenance, and the `NonNull`-over-`Box` rationale, is available at
//! [`crate::docs::internals`].
//!
//! Underlying all the operations of the skip list, skip map and ordered skip
//! list is the node. Each node owns the next node, and has a link to the
//! previous node. The node also has a level, which corresponds to how 'high'
//! the node reaches (or equivalently, how many links it has above the immediate
//! neighbour links).
//!
//! As a concrete example, consider the following list:
//!
           
            
                                          
                                          
                                                    
                                                               
       
//!
//! Traversal of the list at the 0th level is straightforward using the node's
//! previous and next pointers (the latter being the one that owns the next
//! node).
//!
//! The skip list's benefit comes from the ability to skip over nodes at higher
//! levels. For example, to move from node 1 to node 10, the above list would be
//! traversed in the order head -> 6 -> 8 -> 9 -> 10.
//!
//! # Considerations
//!
//! There are a number of considerations to take into account when working with
//! the [`Node`] directly. These concerns are managed by the higher-level skip
//! list implementations.
//!
//! ## Ownership
//!
//! The nodes are placed on the heap using [`Box::new`]. The [`Box`] is then
//! leaked into a [`NonNull`] pointer, which is used to create the links between
//! nodes.
//!
//! The [`NonNull`] pointer allows access to the node, but Rust does not keep
//! track of the ownership of the node. As a result, we must do so manually.
//! Specifically:
//!
//! 1. A skip list or skip map owns the head node.
//! 2. Each node owns the immediately following node through the `next` pointer.
//!
//! As a result of (2), getting a mutable reference to the next node through
//! [`next_as_mut`][Node::next_as_mut] requires that no other mutable reference
//! to that node exists, which is why the method is marked `unsafe`.
//!
//! ## Pointers
//!
//! When managing pointers, it is also important to ensure that they are not
//! invalidated. There are a few ways this can happen:
//!
//! 1. If the node is dropped without updating the appropriate links, the
//!    pointers will be left dangling.
//! 2. If the node is moved. This can happen when the node is moved to the heap
//!    through a [`Box`], or when the node is moved from one function's stack to
//!    another.
//!    - This last point is particularly critical. It is _not_ safe to have a
//!      function return a [`Node`] unless that node is detached from the list.
//!
//! ## Linking
//!
//! In addition to the immediate `prev` and `next` pointers, each node has a
//! list of links. These links are used to skip over nodes at higher levels.
//!
//! The links never own the nodes they point to.
//!
//! Some important considerations/observations (especially when considering
//! safety):
//!
//! - A node's 'level' is the number of links it has (excluding the
//!   `prev`/`next` links). In the above example, node (1) has a level of 0,
//!   node (2) a level of 1 and node (5) a level of 2.
//!   **A node at level 0 has no skip links and participates only in the
//!   sequential base layer** (reachable via `prev`/`next` only).  This is
//!   the most common case for a well-tuned generator.
//! - The head node always has the maximum number of levels. In the example
//!   above, the head node has a level of 4, even if it doesn't contain a fourth
//!   link. That fourth link will be created when a new node of level 4 is
//!   inserted.
//! - If a node is linked to at level `n` (as numbered above), then the
//!   following are true:
//!   - The node has at least `n` links.
//!   - The node is reachable for all levels `0..=n`.
//!
//! There are methods to pop the current node, or to insert a new node before or
//! after the current node. These methods _only_ work on regular nodes and do
//! _not_ alter the links of the node, or surrounding nodes. As a result  while
//! traversing the list to find a specific node, it is important to keep track
//! of the links to the node and links over the node.
//!
//! The implementation of the node has some similarities to the way the standard
//! library's [`LinkedList`][std::collections::LinkedList] is implemented, with
//! the node being similar to
                                                                                                      
//!
//! ## Pointer and Provenance Safety
//!
//! `Node` exposes three accessor families for `next` and `prev`:
//!
//! | Method | Returns | Provenance | When to use |
//! |--------|---------|------------|-------------|
//! | [`next`][Node::next] / [`prev`][Node::prev] | `Option<NonNull<Self>>` | Original (Reserved/Active) | **Default choice.** Any time the pointer is stored, passed to a function, used across loop iterations, or may later be written through. |
//! | [`next_as_ref`][Node::next_as_ref] / [`prev_as_ref`][Node::prev_as_ref] | `Option<&Self>` | Frozen (shared reborrow) | **Inline, read-only access only.** Safe when the result is consumed within the same expression and never converted back to a raw pointer. Example: `node.next_as_ref()?.value()`. |
//! | [`next_as_mut`][Node::next_as_mut] / [`prev_as_mut`][Node::prev_as_mut] | `Option<&mut Self>` | Exclusive reborrow | Short-lived inline mutation; see individual method safety docs. |
//!
//! ### The Frozen anti-pattern
//!
//! **Never** write `node.next_as_ref().map(NonNull::from)` (or the `prev`
//! equivalent).  Calling `next_as_ref()` performs a *shared* reborrow of the
//! neighbouring node, which Tree Borrows records with a **Frozen** provenance
//! tag.  Converting the resulting `&Node` back to `NonNull` via `NonNull::from`
//! silently carries that Frozen tag into the raw pointer.  Any subsequent write
//! through that pointer, or through any child pointer derived from it, is
//! undefined behaviour under Tree Borrows.
//!
//! If you need a raw pointer to the next/previous node, use `next()` / `prev()`
//! directly: they return the stored `NonNull` without creating any reborrow.

#![expect(dead_code, reason = "library is still being implemented")]

use core::{
    fmt::{self, Debug, Write},
    iter,
    ptr::NonNull,
};
#[cfg(any(debug_assertions, test))]
use std::collections::HashMap;

use arrayvec::ArrayVec;

use crate::node::link::Link;

pub(crate) mod link;
pub(crate) mod visitor;

/// The type of node in the skip list.
#[derive(Debug)]
pub(crate) enum NodeType {
    /// A head node.
    ///
    /// This is identified by having no `prev` pointer and no value. In most
    /// circumstances, this node will have a `next` pointer, but this is not
    /// strictly necessary (e.g., for an empty skip list).
    Head,
    /// A tail node.
    ///
    /// This is identified by having a `prev` pointer, but no `next` pointer. It
    /// also _must_ have a value.
    Tail,
    /// A body node.
    ///
    /// This is identified by having both a `prev` and `next` pointer, and
    /// _must_ have a value.
    Body,
    /// A detached node.
    ///
    /// This is identified by having neither a `prev` nor `next` pointer, and
    /// having a value. This is typically encountered when a node has been
    /// popped from a list, or when a new node has been created and is yet to
    /// be inserted into a list.
    ///
    /// Note that if it has no value, it is categorized as a head node.
    Detached,
}

/// A node in the skip list.
pub(crate) struct Node<V, const N: usize> {
    /// Owning reference to the next node.
    next: Option<NonNull<Self>>,
    /// Non-owning reference to the previous node.
    prev: Option<NonNull<Self>>,
    /// Links to subsequent nodes.
    ///
    /// Uses a fixed-capacity inline array (no separate heap allocation) for
    /// better cache locality and fewer allocations per node.
    links: ArrayVec<Option<Link<V, N>>, N>,
    /// The value of the node.
    value: Option<V>,
}

// Node interface methods.
impl<V, const N: usize> Node<V, N> {
    /// Create a new head-sentinel node with the given number of skip-link slots.
    ///
    /// # Parameters
    ///
    /// * `max_levels` - The number of skip-link slots to initialise. Must be
    ///   `<= N`. Passing a value greater than `N` panics in debug builds
    ///   and truncates silently in release builds.
    #[inline]
    #[must_use]
    pub(crate) fn new(max_levels: usize) -> Self {
        debug_assert!(
            max_levels <= N,
            "max_levels ({max_levels}) exceeds node capacity ({N})"
        );
        Self {
            next: None,
            prev: None,
            links: iter::repeat_with(|| None).take(max_levels).collect(),
            value: None,
        }
    }

    /// Create a new data node that already holds a value.
    ///
    /// # Arguments
    ///
    /// * `height` - The number of skip-link slots to initialise. Must be
    ///   `<= N`. Same semantics as the `max_levels` parameter of
    ///   [`Node::new`].
    /// * `value` - The value the node will hold.
    #[inline]
    #[must_use]
    pub(crate) fn with_value(height: usize, value: V) -> Self {
        debug_assert!(height <= N, "height ({height}) exceeds node capacity ({N})");
        Self {
            next: None,
            prev: None,
            links: iter::repeat_with(|| None).take(height).collect(),
            value: Some(value),
        }
    }

    /// Get the node's level.
    ///
    /// The level of a node corresponds to how many links it has (excluding the
    /// `prev`/`next` links).
    #[inline]
    pub(crate) fn level(&self) -> usize {
        self.links.len()
    }

    /// Get a shared reference to the next node.
    ///
    /// The returned reference has **Frozen** provenance under Tree Borrows.
    /// Use it for **inline, read-only access only**: consume the result in the
    /// same expression and never convert it back to a raw pointer.
    ///
    /// > ⚠ **Do not call `.map(NonNull::from)` on the result.**  Doing so
    /// > silently captures the Frozen provenance tag; any subsequent write
    /// > through that pointer is UB.  Use [`next`][Self::next] instead when a
    /// > raw pointer is needed.
    #[inline]
    pub(crate) fn next_as_ref(&self) -> Option<&Self> {
        // SAFETY: The pointer can never be null, and the value is
                                                                                                              
        self.next.map(|ptr| unsafe { ptr.as_ref() })
    }

    /// Get a mutable reference to the next node.
    ///
    /// # Safety
    ///
    /// The caller must ensure that no other mutable references to the next
    /// node exist while this reference is held. Borrowing `self` mutably is
    /// necessary but not sufficient: the same next node can be reached through
    /// a different parent's `next` pointer, creating aliasing `&mut`
    /// references.
    ///
    /// > ⚠ **Do not convert the result to `NonNull` and store it.**  Use
    /// > [`next`][Self::next] when a storable raw pointer is needed.
    #[inline]
    pub(crate) unsafe fn next_as_mut(&mut self) -> Option<&mut Self> {
        // SAFETY: The pointer can never be null, and the value is
                                                                                                              
        self.next.map(|mut ptr| unsafe { ptr.as_mut() })
    }

    /// Returns the raw `NonNull` pointer to the next node, preserving its
    /// original provenance.
    ///
    /// Unlike [`next_as_ref`][Self::next_as_ref], no shared reborrow is created
    /// and the provenance tag is not downgraded to Frozen under Tree Borrows.
    /// Use this method any time the pointer is stored, passed to a function,
    /// used across loop iterations, or may later be written through.
    #[inline]
    pub(crate) fn next(&self) -> Option<NonNull<Self>> {
        self.next
    }

    /// Get a shared reference to the previous node.
    ///
    /// The returned reference has **Frozen** provenance under Tree Borrows.
    /// Use it for **inline, read-only access only**: consume the result in the
    /// same expression and never convert it back to a raw pointer.
    ///
    /// > ⚠ **Do not call `.map(NonNull::from)` on the result.**  Doing so
    /// > silently captures the Frozen provenance tag; any subsequent write
    /// > through that pointer is UB.  Use [`prev`][Self::prev] instead when a
    /// > raw pointer is needed.
    #[inline]
    pub(crate) fn prev_as_ref(&self) -> Option<&Self> {
        // SAFETY: The pointer can never be null, and the value is
                                                                                                              
        self.prev.map(|ptr| unsafe { ptr.as_ref() })
    }

    /// Get a mutable reference to the previous node.
    ///
    /// # Arguments
    ///
    /// Unlike [`next_as_mut`][Node::next_as_mut], the current node does _not_
    /// own the previous node. The fact that `self` is borrowed mutably does not
    /// imply that the previous node is not being used elsewhere. As a result,
    /// the caller must ensure that the previous node is not being used
    /// elsewhere.
    ///
    /// > ⚠ **Do not convert the result to `NonNull` and store it.**  Use
    /// > [`prev`][Self::prev] when a storable raw pointer is needed.
    #[inline]
    pub(crate) unsafe fn prev_as_mut(&mut self) -> Option<&mut Self> {
        // SAFETY: The pointer can never be null, and the value is
                                                                                                              
        self.prev.map(|mut ptr| unsafe { ptr.as_mut() })
    }

    /// Returns the raw `NonNull` pointer to the previous node, preserving its
    /// original provenance.
    ///
    /// Unlike [`prev_as_ref`][Self::prev_as_ref], no shared reborrow is created
    /// and the provenance tag is not downgraded to Frozen under Tree Borrows.
    /// Use this method any time the pointer is stored, passed to a function,
    /// used across loop iterations, or may later be written through.
    #[inline]
    pub(crate) fn prev(&self) -> Option<NonNull<Self>> {
        self.prev
    }

    /// Get a reference to the value.
    #[inline]
    pub(crate) fn value(&self) -> Option<&V> {
        self.value.as_ref()
    }

    /// Get a mutable reference to the value.
    #[inline]
    pub(crate) fn value_mut(&mut self) -> Option<&mut V> {
        self.value.as_mut()
    }

    /// Take the value out of the node, leaving `None` in its place.
    ///
    /// Used by removal operations (e.g. [`SkipList::pop_front`]) to transfer
    /// ownership of the stored value after the node has been unlinked.
    #[inline]
    pub(crate) fn take_value(&mut self) -> Option<V> {
        self.value.take()
    }

    /// Returns the skip-link slots for this node.
    ///
    /// Each slot at index `l` holds the link to the next node reachable at
    /// skip level `l`, or `None` if no such forward node exists at that level.
    #[inline]
    pub(crate) fn links(&self) -> &[Option<Link<V, N>>] {
        &self.links
    }

    /// Returns a mutable view of the skip-link slots for this node.
    ///
    /// Used when wiring or clearing skip links during insertion, removal,
    /// or a full link rebuild.
    #[inline]
    pub(crate) fn links_mut(&mut self) -> &mut [Option<Link<V, N>>] {
        &mut self.links
    }

    /// Classifies this node based on its `prev`, `next`, and `value` fields.
    ///
    /// Classification rules:
    /// - No `prev`, no value: [`NodeType::Head`] (sentinel; may or may not have `next`).
    /// - No `prev`, no `next`, has value: [`NodeType::Detached`] (unlinked data node).
    /// - Has `prev` and `next`, has value: [`NodeType::Body`].
    /// - Has `prev`, no `next`, has value: [`NodeType::Tail`].
    /// - Any other combination is unreachable given correct node construction.
    #[inline]
    fn node_type(&self) -> NodeType {
        match (
            self.prev.is_some(),
            self.next.is_some(),
            self.value.is_some(),
        ) {
            (false, _, false) => NodeType::Head,
            (false, false, true) => NodeType::Detached,
            (true, true, true) => NodeType::Body,
            (true, false, true) => NodeType::Tail,
            _ => unreachable!("Invalid node state"),
        }
    }

    /// Remove the node from the list.
    ///
    /// This method removes the node from the list, returning the node on its
    /// own. It modifies the immediately preceding and following nodes so that
    /// their `next` and `prev` pointers are updated to point to each other. It
    /// also transfers the ownership of the node to the caller, and ensures that
    /// the ownership of the following node is transferred to the preceding
    /// node.
    ///
    /// This method must not be called on the head node, as it will result in
    /// the rest of the list becoming unreachable.
    ///
    /// # Safety
    ///
    /// The caller must uphold **all** of the following:
    ///
    /// 1. **Heap allocation**: `self` must have been originally allocated via
    ///    [`Box::new`] and then stored (e.g. via [`Box::into_raw`] into a
    ///    [`NonNull`] pointer).
    /// 2. **Node type**: `self` must not be a [`NodeType::Head`] or
    ///    [`NodeType::Detached`] node.  Popping the head would make the rest
    ///    of the list unreachable; popping a detached node has no well-defined
    ///    meaning.
    /// 3. **Links**: This method does not update the skip links of the node or
    ///    the surrounding nodes. The caller must update those links afterwards
    ///    so that no dangling link pointers remain.
    #[expect(
        clippy::unnecessary_box_returns,
        reason = "pop() recovers the existing Box allocation created by insert_after(); \
                  returning Box<Self> signals heap ownership to callers"
    )]
    #[inline]
    pub(crate) unsafe fn pop(&mut self) -> Box<Self> {
        let _node_type = self.node_type();
        debug_assert!(
            !matches!(self.node_type(), NodeType::Head | NodeType::Detached),
            "Cannot pop head or detached node"
        );

        let mut prev = self.prev.take();
        let mut next = self.next.take();

        if let Some(prev_ptr) = prev.as_mut() {
            // SAFETY: The pointer can never be null, and the value is
                                                                                                                  
            unsafe { prev_ptr.as_mut() }.next = next;
        }

        if let Some(next_ptr) = next.as_mut() {
            // SAFETY: The pointer can never be null, and the value is
                                                                                                                  
            unsafe { next_ptr.as_mut() }.prev = prev;
        }

        // SAFETY: The previous node's `next` pointer has been updated to point
        // to the next node, and it is now safe to transfer ownership of the
        // node to the caller.
        unsafe { Box::from_raw(self) }
    }

    /// Drops all nodes following `self` and sets `self.next` to `None`.
    ///
    /// This is an `$O(k)$` iterative operation, where k is the number of nodes
    /// freed.  The caller is responsible for clearing any skip links that
    /// pointed to the freed nodes before or after this call.
    ///
    /// # Safety
    ///
    /// The caller must ensure that no live references (including non-owning
    /// skip-link pointers that will be dereferenced) to the nodes being freed
    /// remain after this call.
    #[inline]
    pub(crate) unsafe fn truncate_next(&mut self) {
        // Same iterative pattern as `Drop for Node<V>`, applied to the tail
        // of the chain rather than the node itself.
        let mut current = self.next.take();
        while let Some(ptr) = current {
            // SAFETY: Every node reachable via `next` was heap-allocated via
            // `Box::new` and then stored via `Box::into_raw` in
            // `insert_after`.  We take ownership by removing the pointer from
            // the previous node's `next` before reconstructing the `Box`, so
            // no other owner exists.
            let mut boxed: Box<Self> = unsafe { Box::from_raw(ptr.as_ptr()) };
            current = boxed.next.take();
            // Drop `boxed` here.  Because `next` was already taken, the
            // node's own `Drop` impl will do nothing further.
            drop(boxed);
        }
    }

    /// Joins a head node to a tail node, creating a single sequence of nodes.
    ///
    /// This method takes ownership of `head` (consuming it) and splices the
    /// nodes that follow it onto `self` (the tail).  After the call, `self` is
    /// no longer a tail node, it now points to what was the first real node
    /// after `head`.
    ///
    /// # Safety
    ///
    /// This method does not alter the skip links of the nodes. The caller must
    /// update those links afterwards so that no dangling link pointers remain.
    #[inline]
    pub(crate) unsafe fn join(&mut self, mut head: Self) {
        debug_assert!(
            matches!(self.node_type(), NodeType::Tail),
            "Can only join to tail node"
        );
        debug_assert!(
            matches!(head.node_type(), NodeType::Head),
            "Can only join with head node"
        );

        // Copy the head's `next` pointer to the tail node, which transfers the
        // ownership of the `head.next` reference to `self.next`.
        self.next = head.next.take();

        // Update the `prev` pointer of the next node in the sequence to point
        // to the tail node.
        if let Some(mut head_next) = self.next {
            // SAFETY: The pointer can never be null, and the value is
                                                                                                                  
            unsafe { head_next.as_mut() }.prev = Some(NonNull::from(&mut *self));
        }
        // `head` is dropped here; it has already had its `next` taken so only
        // the now-empty sentinel is freed and no nodes are lost.
    }

    /// Insert a new node after the current node.
    ///
    /// The new node to be inserted must be a standalone node and not part of a
    /// list (i.e., it must not have a `prev` or `next` pointer).
    ///
    /// Inserts `node` into the list immediately after `self_ptr`.
    ///
    /// Takes ownership of the node to insert and updates the `next`/`prev`
    /// pointers of the predecessor, the new node, and the former successor so
    /// that they form a consistent doubly-linked sequence.
    ///
    /// # Safety
    ///
    /// - `self_ptr` must be a valid, exclusively-accessible pointer to a live
    ///   `Node`.  No other `&mut` borrow of that node may exist when this
    ///   function is called.
    /// - This function does not update the skip-links of any node; the caller
    ///   is responsible for keeping skip-link distances consistent.
    ///
    /// # Tree Borrows note
    ///
    /// `self_ptr` is stored directly in `node.prev` (no reborrow), and the new
    /// node is allocated via `Box::into_raw` (preserves root provenance).
    /// See [`crate::docs::internals`] for the full explanation.
    #[inline]
    pub(crate) unsafe fn insert_after(
        mut self_ptr: NonNull<Self>,
        mut node: Self,
    ) -> NonNull<Self> {
        debug_assert!(
            matches!(node.node_type(), NodeType::Detached),
            "Can only insert detached nodes."
        );

        // SAFETY: caller guarantees self_ptr is valid and exclusively accessible.
        let self_ref = unsafe { self_ptr.as_mut() };

        // Store self_ptr directly: no new child reborrow tag is created.
        node.prev = Some(self_ptr);
        node.next = self_ref.next;

        // Box::into_raw preserves root provenance; see crate::docs::internals.
        // SAFETY: Box::into_raw returns a non-null pointer.
        let node_ptr = unsafe { NonNull::new_unchecked(Box::into_raw(Box::new(node))) };

        // If self has a 'next' node, update its 'prev' pointer to point to the
        // new node.
        if let Some(next_ptr) = self_ref.next.as_mut() {
            // SAFETY: The pointer can never be null, and the value is
                                                                                                                  
            unsafe { next_ptr.as_mut() }.prev = Some(node_ptr);
        }

        // Update the predecessor's `next` pointer.  Writing through self_ref
        // (a child of self_ptr) is NOT foreign to self_ptr, so the tag stored
        // in node.prev above is never Disabled.
        self_ref.next = Some(node_ptr);
        node_ptr
    }

    /// Detaches the chain of nodes that follow `self` and returns a raw
    /// pointer to the first detached node, or `None` if there is no successor.
    ///
    /// After this call:
    /// - `self.next` is `None`.
    /// - The returned node's `prev` is `None`.
    ///
    /// The caller takes ownership of the detached chain and must eventually
    /// free it (typically by passing it to [`Node::set_head_next`] to attach
    /// it to a fresh head sentinel).
    ///
    /// # Safety
    ///
    /// The caller must hold exclusive access to `self` and to all nodes in
    /// the detached chain.  No other live reference to those nodes may exist
    /// after this call.
    #[inline]
    pub(crate) unsafe fn take_next_chain(&mut self) -> Option<NonNull<Self>> {
        let first = self.next.take()?;
        // SAFETY: `first` is a live, heap-allocated node.  We took ownership
        // via `self.next.take()`, establishing exclusive access before
        // clearing the back-pointer.
        unsafe { &mut *first.as_ptr() }.prev = None;
        Some(first)
    }

    /// Wires `first` as the immediate successor of this head sentinel.
    ///
    /// After this call, `self.next = Some(first)` and
    /// `first.prev = Some(NonNull(self))`.
    ///
    /// # Safety
    ///
    /// - `self.next` must be `None` before this call.
    /// - `first` must point to a live, heap-allocated node with `prev == None`.
    #[inline]
    pub(crate) unsafe fn set_head_next(&mut self, first: NonNull<Self>) {
        debug_assert!(self.next.is_none(), "set_head_next: self.next must be None");
        let self_nn = NonNull::from(&mut *self);
        // SAFETY: `first` is a live, heap-allocated node with `prev == None`.
        // We are the exclusive owner of both `self` and `first` at this point.
        unsafe { &mut *first.as_ptr() }.prev = Some(self_nn);
        self.next = Some(first);
    }

    /// Filter and rebuild skip links in a single `$O(n)$` forward pass.
    ///
    /// Walks the `next` chain starting from `head` (the head sentinel).
    /// For each data node:
    ///
    /// - If `keep(raw_ptr)` returns `true`, the node is retained and its skip
    ///   links are re-wired into the rebuilt list.
    /// - If `keep(raw_ptr)` returns `false`, `on_drop(boxed_node)` is called
    ///   and the node is removed from the chain.
    ///
    /// Returns `(new_len, new_tail)` where `new_len` is the count of retained
    /// nodes and `new_tail` is the last retained node, or `None` if all nodes
    /// were removed.
    ///
    /// # Safety
    ///
    /// - `head` must be the exclusively-owned head sentinel of a valid
    ///   prev/next chain of heap-allocated [`Node<V>`] instances.
    /// - No other live reference to any node in the chain may exist during the
    ///   call.
    /// - The `keep` closure must not structurally modify the chain (no
    ///   insertion, removal, or pointer update).  It may read or mutate node
    ///   values before returning.
    #[expect(
        clippy::expect_used,
        reason = "Link::new(dist) returns Err only when dist == 0; \
                  dist = new_rank - pred_rank and new_rank > pred_rank \
                  whenever a predecessor is recorded, so dist >= 1 always"
    )]
    #[expect(
        clippy::indexing_slicing,
        reason = "l < node_height <= max_levels = predecessors.len() = self.level(); \
                  l indexes both predecessors[l] and links_mut()[l] so a plain index \
                  loop is the clearest expression"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "raw-pointer traversal, link clearing, optional pop, and link wiring \
                  all touch provably disjoint heap nodes; grouping them avoids \
                  unsafe-crossing raw-pointer variables"
    )]
    pub(crate) unsafe fn filter_rebuild<F, D>(
        head: NonNull<Self>,
        mut keep: F,
        mut on_drop: D,
    ) -> (usize, Option<NonNull<Self>>)
    where
        F: FnMut(*mut Self) -> bool,
        D: FnMut(Box<Self>),
    {
        let head_ptr: *mut Self = head.as_ptr();
        // SAFETY: head is a valid, exclusively-owned head sentinel per the
        // function's safety contract.
        let max_levels = unsafe { (*head_ptr).level() };
        let mut predecessors: ArrayVec<(*mut Self, usize), N> =
            iter::repeat_n((head_ptr, 0_usize), max_levels).collect();
        let mut new_rank: usize = 0;
        let mut new_tail: Option<NonNull<Self>> = None;

        // SAFETY: head_ptr and all nodes reachable via next are live,
        // exclusively-owned, heap-allocated Node<V> instances.  `keep` does
        // not structurally modify the chain before returning.
        unsafe {
            for link in (*head_ptr).links_mut() {
                *link = None;
            }

            let mut current_opt = (*head_ptr).next();
            while let Some(cur_nn) = current_opt {
                let cur: *mut Self = cur_nn.as_ptr();
                // Save successor before any structural mutation.
                let next_opt = (*cur).next();

                if keep(cur) {
                    new_rank = new_rank.saturating_add(1);
                    new_tail = Some(cur_nn);

                    // Clear this node's forward links; they will be re-wired.
                    for link in (*cur).links_mut() {
                        *link = None;
                    }

                    let height = (*cur).level();
                    for l in 0..height {
                        let (pred_ptr, pred_rank) = predecessors[l];
                        let dist = new_rank.saturating_sub(pred_rank);
                        (*pred_ptr).links_mut()[l] = Some(
                            Link::new(NonNull::new_unchecked(cur), dist)
                                .expect("dist >= 1 by construction"),
                        );
                        predecessors[l] = (cur, new_rank);
                    }
                } else {
                    on_drop((*cur).pop());
                }

                current_opt = next_opt;
            }
        }

        (new_rank, new_tail)
    }

    /// Rebuilds all skip links in a single `$O(n)$` forward pass, retaining every
    /// node.
    ///
    /// This is the keep-all specialisation of [`filter_rebuild`](Self::filter_rebuild).
    /// Returns the last data node as a [`NonNull`], or `None` if the chain is empty.
    ///
    /// # Safety
    ///
    /// Same as [`filter_rebuild`](Self::filter_rebuild): `head` must be the
    /// exclusively-owned head sentinel of a valid prev/next chain, with no
    /// other live references to any node in the chain.
    #[inline]
    pub(crate) unsafe fn rebuild(head: NonNull<Self>) -> Option<NonNull<Self>> {
        // SAFETY: forwarded from caller.
        let (_, tail) = unsafe { Self::filter_rebuild(head, |_| true, |_| {}) };
        tail
    }
}

#[cfg(any(debug_assertions, test))]
#[allow(
    clippy::allow_attributes,
    clippy::use_debug,
    dead_code,
    reason = "Used for debugging"
)]
impl<V: Debug, const N: usize> Node<V, N> {
    /// Generate a map of pointers to node indices.
    #[inline]
    fn ptr_index_map(&self) -> HashMap<NonNull<Self>, usize> {
        let mut hm = HashMap::new();
        let mut current = self;
        let mut index = 0_usize;
        loop {
            hm.insert(NonNull::from(current), index);
            if let Some(next) = current.next_as_ref() {
                current = next;
                index = index.saturating_add(1);
            } else {
                break;
            }
        }
        hm
    }

    /// Display the node and all subsequent nodes.
    ///
    /// This is only used for debugging purposes. If the node or its links are
    /// not properly initialized or contain invalid links, this method may
    /// result in undefined behavior.
    ///
    /// The output will be of the form:
    ///
               
                                                                 
                                                                 
                                                                 
                                                                 
                                                                 
       
               
                  
                    
           
                  
           
    #[inline]
    pub(crate) fn display(&self) -> Result<String, fmt::Error> {
        let mut output = String::new();
        write!(
            output,
            "{}\n\n{}",
            self.display_links()?,
            self.display_values()?
        )?;
        Ok(output)
    }

    /// Display the links of the node.
    ///
    /// This is only used for debugging purposes. If the node or its links are
    /// not properly initialized or contain invalid links, this method may
    /// result in undefined behavior.
    ///
    /// The output will be of the form:
    ///
               
               
                                             
                                             
                                                   
                                                   
       
                    
                        
                        
                        
                        
                        
                        
           
    ///
    /// The first section displays the links between nodes at each level. The
    /// `[->]` level displays the sequence of `next` pointers, while the `[<-]`
    /// level displays the sequence of `prev` pointers. The numbers indicate the
    /// positions of the index within the list (with `00` being the head).
    ///
    /// The second section displays the value of each node, in the form
    /// `[index|level] value`.
    #[inline]
    fn display_links(&self) -> Result<String, fmt::Error> {
        let hm = self.ptr_index_map();
        let mut output = String::new();

        for level in (0..self.level()).rev() {
            write!(output, "[{:02}]: ", level.saturating_add(1))?;

            let mut current = self;
            loop {
                if let Some(index) = hm.get(&NonNull::from(current)) {
                    write!(output, "{index:02}")?;
                } else {
                    writeln!(output, "??")?;
                    break;
                }

                if let Some(Some(link)) = current.links().get(level) {
                    write!(
                        output,
                        " {}-> ",
                        "------".repeat(link.distance().get().saturating_sub(1))
                    )?;
                    // SAFETY: link.node() is a valid heap-allocated node.
                    current = unsafe { link.node().as_ref() };
                } else {
                    writeln!(output)?;
                    break;
                }
            }
        }

        write!(output, "[->]: ")?;
        let mut current = self;
        loop {
            if let Some(index) = hm.get(&NonNull::from(current)) {
                write!(output, "{index:02}")?;
            } else {
                write!(output, "??")?;
            }

            if let Some(next) = current.next_as_ref() {
                write!(output, " -> ")?;
                current = next;
            } else {
                break;
            }
        }

        // Display the lowest level of reverse links. Since we're going
        // backwards, we build the string in reverse and prepend to it.
        let mut rev_string = String::new();
        loop {
            if let Some(index) = hm.get(&NonNull::from(current)) {
                rev_string.insert_str(0, &format!("{index:02}"));
            } else {
                rev_string.insert_str(0, "??");
            }

            if let Some(prev) = current.prev_as_ref() {
                rev_string.insert_str(0, " <- ");
                current = prev;
            } else {
                break;
            }
        }
        write!(output, "\n[<-]: {rev_string}")?;

        Ok(output)
    }

    /// Display the value of each node.
    ///
    /// This is only used for debugging purposes. If the node or its links are
    /// not properly initialized or contain invalid links, this method may
    /// result in undefined behavior.
    ///
    /// The output will be of the form:
    ///
               
                    
                       
                       
                       
           
    ///
    /// which is of the form `[index|level] value`.
    #[inline]
    fn display_values(&self) -> Result<String, fmt::Error> {
        let mut output = String::new();
        let mut current = self;
        let mut index = 0_usize;
        loop {
            writeln!(
                output,
                "[{:02}|{:02}] {:?}",
                index,
                current.level(),
                current.value()
            )?;
            if let Some(node) = current.next_as_ref() {
                current = node;
                index = index.saturating_add(1);
            } else {
                break;
            }
        }
        Ok(output)
    }

    /// Display the pointer addresses of the nodes.
    ///
    /// This is only used for debugging purposes. If the node or its links are
    /// not properly initialized or contain invalid links, this method may
    /// result in undefined behavior.
    #[inline]
    fn display_ptrs(&self) -> Result<String, fmt::Error> {
        let mut output = String::new();
        let mut current = self;
        let mut index = 0_usize;
        loop {
            writeln!(
                output,
                "[{:02}] {:?} <- {:?} -> {:?}",
                index,
                current.prev,
                NonNull::from(current),
                current.next
            )?;
            if let Some(node) = current.next_as_ref() {
                current = node;
                index = index.saturating_add(1);
            } else {
                break;
            }
        }
        Ok(output)
    }
}

impl<V: Debug, const N: usize> Debug for Node<V, N> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Node")
            .field("next", &self.next)
            .field("prev", &self.prev)
            .field("links", &self.links)
            .field("value", &self.value)
            .finish()
    }
}

impl<V, const N: usize> Drop for Node<V, N> {
    /// Drop a node and all subsequent nodes in the chain.
    ///
    /// `NonNull<T>` does not own its pointee, so without this implementation
    /// every node after the head would be leaked when the head is dropped.
    ///
    /// # Implementation note
    ///
    /// We iterate using raw pointers (`NonNull::as_ptr`) rather than the safe
    /// `next_as_mut()` method.  Using `next_as_mut()` inside `drop` would
    /// create a `&mut Node<V>` that aliases the `Box<Node<V>>` we are about to
    /// construct, which is undefined behaviour.  Working at the raw-pointer
    /// level avoids that aliasing entirely.
    fn drop(&mut self) {
        // Walk the chain, reconstructing each heap-allocated node as a `Box`
        // and immediately dropping it.  Each `Box::from_raw` is safe because:
        //   1. Every node reachable via `next` was allocated with `Box::new`
        //      and stored via `Box::into_raw` (see `insert_after`).
        //   2. We take `next` out of the node before reconstructing it as a
        //      `Box`, so this path is only visited once per node.
        // Skip links become dangling as nodes are freed, but they are owned by
        // the nodes themselves and are freed together with each node.
        while let Some(next_ptr) = self.next.take() {
            // SAFETY: `next_ptr` points to a heap-allocated `Node<V>` that
            // was created via `Box::new` + `Box::into_raw` in `insert_after`.
            // We have taken ownership by removing it from `self.next`, so no
            // other `Box` wraps this pointer.
            let mut next_box: Box<Node<V, N>> = unsafe { Box::from_raw(next_ptr.as_ptr()) };
            // Take `next_box.next` so that *its* drop does not recurse further
            // (the loop will handle it in the next iteration instead).
            self.next = next_box.next.take();
            drop(next_box);
        }
    }
}

         
                                       
                                          
                             
                                                                              
  
            
                      
                           

                       
                               
                                                       
                                  

                                                  

                                           

                

           
                   
                                                           
                                     
                                     
                                                 
                                      
     

           
                              
                                                               

                                              
                                                         

                                              
                                                         

                                        
                                            
     

                                                             
       
                                 
       
            
                              
                                    
                                    
              
                                                                       
                                                                         
                                                                           
                                                                       
                                                                         
                                                                            
                                                                           
                                                                       
                          
                                  
                                                                                      
                           
                
          

                                                    
                                                    
                                                    
                                                    

                            
                            
                            
                            

                
                                                                              
                                                                               
                                                                          
                                                
                                                         
                                                            
                                                            
                                                        

                                                                                
                                                                              
                                                                                
              
                                     
                                           
                                           
                                                                    
                                                                    
                                                                   
                                                                   
         

                   
     

                    

             
                                                                                    
                             

                                          
                        
                             
                                                    
                  
                        
                                          
                                                
                                                
                                                

                            
                                
                                
                                
                                
                 
              
         

                                                      
              
     

             
                                                                                       
                             
                                                

                                                              
                                        

                                                                     
                                                          
                                    

                                                         
                                                          
                                    

                                                         
                                                          
                                    

                                                         
                                                          
                                    

                                                      
              
     

                

             
                                                                                
                             

                                                                
                                                                                  
                                                              
                                                                    
                                                

                                                  
                                                                         

                                          
                        
                                                                               
                                                                                   
                     
                             
                                                    
                  
                        
                                          
                                    
                                          
                                          

                            
                                
                                
                                
                 
              
         

                                                      
              
     

                         

             
                                                                                              
                             
                                                                   
                                   

                                                      

                                          
                        
                                                                              
                                                                     
                             
                                                    
                  
                        
                                          
                                                
                                                      
                                                      

                            
                                 
                                
                                
                                
                                
                 
              
         

                                                      
              
     

             
                                                                                              
                             
                                                                   
                                   

                                                                
                                                                                  
                                                                                            
                                                                       

                                          
                        
                                                                              
                                                                     
                             
                                                    
                  
                        
                                          
                                                
                                                      
                                                      

                            
                                
                                 
                                
                                
                                
                 
              
         

                                                      
              
     

             
                                                                                              
                             
                                                                   
                                   

                                                                          
                                                                                  
                                                                    
                                                                    
                                                                    
                                                                                            
                                                                       

                                          
                        
                                                                              
                                                                     
                             
                                                    
                  
                        
                                          
                                                
                                                      
                                                      

                            
                                
                                
                                
                                
                                 
                 
              
         

                                                      
              
     

                           

             
                                    
                                                                         
                                 
                                                                                             
                               
                                    
                                              
     

             
                                                                                               
                             
                                                                                          

                               
                             
                                   
                                                                 
                                     
                                                       
                                      
             
             
          
                                           
                                                                         
                    
                      
                                       

                                          
                        
                                                                               
                                                                           
                                                                     
                             
                                                    
                  
                        
                        
                                          
                                                
                                                

                            
                                
                                
                                
                                
                 
              
         
                                                      
              
     

             
                                                                                                
                                                   
                             
                                          
                                 
                     
                          
                                                                              
             
          

                               
                                    
                                                                  
                                             
                                                   

                                          
                        
                                                                      
                             
                                                    
                  
                        
                        
                        
                        
                        

                            
                 
              
         
                                                      
              
     

             
                                           
                                                        
                     
                                                                
                             
                                          
                                 
                     
                       
                                                    
                                                  
                  
                       
             
          

                               
                             
                                   
                                                                 
                                     
                                                       
                                      
             
             
          
                                   
                                                                         
                    
                      
                                       

                                          
                        
                                                                                
                             
                                                    
                  
                        
                        
                                    
                                    
                                    

                            
                                
                                
                 
              
         
                                                      
              
     

             
                                                      
                                                        
                     
                                              
                             
                                          
                
                                 
                     
                       
                                                    
                                                  
                  
                                                                         
              
         

                                                                     
                                      
                                                      
              
     

                                                                            
                                                               
             
                                                          
                                                        
                     
                             
                                                                                
                
                                 
                     
                       
                                                    
                                                  
                  
                       
              
         

                                          
                             
                                   
                                                                 
                                     
                                                       
                                      
             
             
          
                                   
                                                                             
                                                      
                                                                     
         

                                          
                        
                                                                                       
                             
                                                    
                  
                        
                        
                        
                                    
                                    

                            
                                
                                
                 
              
         
                                                      
              
     

                                                                                  
             
                                             
                                                        
                     
                                                        
          
                                    
                                                                                                   
                                                                         
                                                                         
                                              
                                                                                                   
                             
                
                                                         
         

                                                       
                     
                                                  
                                                                                
                                              

                
                                                          
                                        
          
                
                                                          
                                        
          

                                         
                          
                         
                          
                          
                                                                                 
                   
                                                                 
                    
          
                                                 

                                               
                                                                     

                                          
                        
                                                                  
                             
                                                    
                  
                        
                        
                                          
                                                
                                                

                            
                                
                                
                                
                                
                 
              
         
                                                      
              
     

                 

           
                                                
                                                                                  
                                                                          
                
                                                                                           
                               
                                                                    
                                           
              
         

                                                                                  
                                                                          
                
                                                                                           
                               
                                                                    
                                           
              
         

                
                                                                             
                                                                              
                                                                      
                                                                                 
                                                                    
                            
         

                             
                                   
                                              
                                     
                                                       
                                      
             
             
          
                                           

                                          
                        
                                                           
                             
                                 
                  
                        
                        
                        
                                                
                                                

                            
                                
                                
                                
                                
                 
              
         
              
     

           
                                               
                                                                  
                                                                          
                
                                                                                           
                               
                                                                    
                                           
              
         

                                                                        
                                                                      
                                                                                 
                                          
                
                                                                                 
                                                                    
                            
         

                             
                                   
                                              
                                     
                                                       
                                      
             
             
          
                                   

                                          
                        
                             
                                 
                  
                        
                        
                        
                                    
                                    

                            
                                
                                
                 
              
         
              
     

                          

           
                                                     
                                                                                     
                                                                         
                
                                                                                          
                               
                                                                   
                                           
              
                               
                                                                                              
                                           
              
         

                                                  
                                                                                  
                                                                   

                             
                                   
                                             
                                     
                                                       
                                      
             
             
          
                               

                                          
                        
                             
                                
                  
                        
                        
                        
                              
                              

                            
                                
                 
              
         
              
     

           
                                                   
                                           
                                                                         
                                                                                                 

                                                  
                                                                                 
                
                                 
         

                                              

                                          
                        
                             
                                
                  
                        
                        
                        
                        
                        

                            
                 
              
         
              
     

                                            

           
                                                     
                                                                         
                                                                          
                                                       
                                  
                                              
     

             
                                                    
                                                        
                     
                             

                                      
                                                                          
                                                                                                    

                
                                                             
                                           
          
                                                                               
                                                
                
                                                                 
                                                   
          

                                            
                                                                          
                                                                            
                                       
                                                 

                             
                                   
                                              
                                     
                                                       
                                      
             
             
          
                                           

                                          
                        
                                                                           
                                                                              
                                                      
                             
                                 
                  
                        
                        
                        
                                                
                                                

                            
                                
                                
                                
                                
                 
              
         
                                                      
              
     

                    

             
                                      
                                                        
                     
                                 

                                                                          
                                                          
                         
         
                                                                
                                 
                                       
                             
             
                                             
         

                                                                          
                                                        
                                                  

                   
                                                        
                        
                          
                    
          

                                          
                        
                                                                                        
                             
                                                    
                  
                        
                        
                                          
                                                
                                                

                            
                                
                                
                                
                                
                 
              
         
                                                      
              
     
 
