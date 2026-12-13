## Creating an ordered lock system

### Pre-word

### What is an oredered/ticketed lock

### Why is it needed

## Implementation

### First try

Let's start thinking on how we store the information about locks. Each lock can either be a read lock, in which case it needs to keep track of the number of concurrent readers, or a write lock with a single exclusive writer:

```rust
enum LockInfo {
  Write,
  Read(usize),
}
```
That number needs to be modified from multiple threads, so this enum will need to be wrapped into an `Arc<Mutex<_>>` or something... or, the counter could be an atomic. The threads also need to wait for the counter to reach zero, and spin-locking on an atomic count is not a good wait technique... hmm. There is also [pulse](https://github.com/slide-rs/pulse), which is very powerful, provides similar functionality with `Barrier` and can block. So many questions and choices :(

### Second try

Ok, let's start over, but this time start from the bits we know on periphery and try to converge to the core slowly.

We know a thread running the ticket client has to block/wait (without burning CPU cycles) until that ticket is available. What methods of blocking a thread do we have? Mostly logic associated with `Mutex` and `RwLock` come to mind, but the latter seems to be an overkill.

It appears that we only need a `CondVar` with `Mutex` for a ticket, although we can add some info for etter debugging experience and peace of mind. The read/write distinction is good to have defined at compile time, so we'll add a simple generic parameter:

```rust
pub type Read = ();
pub struct Write;

#[derive(Clone)]
pub struct Ticket<A> {
    link: Arc<Link>,
    legacy: Arc<Mutex<Legacy>>,
    access: A,
}

pub struct LockGuard {
    _legacy: Arc<Mutex<Legacy>>,
}

impl<A> Ticket<A> {
    pub fn wait(self) -> LockGuard {
        // block until the seal is broken
        let mut lock = self.link.mutex.lock().unwrap();
        while !*lock {
            lock = self.link.cond_var.wait(lock).unwrap();
        }
        // transform to a guard
        LockGuard {
            _legacy: self.legacy,
        }
    }
}
```

Notice that `Read` is clonable while `Write` is not. This will be handy ;)

Now, some code needs to actually call `Condvar::notify_all` when this ticket reaches the start of the queue. And that needs to happen when all locks for the previous tickets have perished. Hmmm... it does seem familiar: this happens when we have a destructor for a reference-counted object! So we just need a struct that is going to be `Arc<_>` wrapped and referenced by all previous tickets and locks. We also need some sort of a flag to know when a ticket is done. Since that flag is only managed on the same thread, we can simply do `Rc<Cell<bool>>`:

```rust
struct LockKey {
  cond_var: Arc<Condvar>,
  is_active: Rc<Cell<bool>>,
}

impl Drop for LockKey {
  fn drop(&mut self) {
    self.cond_var.notify_all();
    self.is_active.set(false);
  }
}
```

When a new ticket is requested, we create a lock key and reference-count it in all of the already issued tickets. The ordered lock shoud keep track all the active tickets.

```rust
struct TicketInfo {
  future_keys: Vec<Arc<LockKey>>,
  is_active: Rc<Cell<bool>>,
  ticket: Ticket,
}

struct OrderedLock {
  active: Vec<TicketInfo>,
  next_id: usize,
}

impl OrderedLock {
  pub fn cleanup(&mut self) {
    // filter out the inactive tickets
    self.active.retain(|info| info.is_active.get());
  }

  fn issue(&mut self, write: bool) -> Arc<LockKey> {
    self.cleanup();
    // update future key sets of the active tickets
    let key = Arc::new(LockKey {
      cond_var: Arc::new(Condvar::new()),
      is_active: Rc::new(Cell::new(true)),
    });
    for info in self.active.iter_mut() {
      info.future_keys.push(key.clone());
    }
    // add the new info to the list
    self.active.push(TicketInfo {
      future_keys: Vec::new(),
      is_active: key.is_active.clone(),
      index: self.next_id,
      write: write,
    });
    self.next_id += 1;
    // done
    key
  }
}
```

Notice how the `issue` returns `LockKey`, which is a private type. We need a way to create those read/write tickets:

```rust
impl OrderedLock {
  pub fn read(&mut self) -> Ticket<Read> {
    let key = self.issue(false);
    Ticket {
      cond_var: key.cond_var.clone(),
      index: self.next_id - 1,
      access: (),
    }
  }
  
  pub fn write(&mut self) -> Ticket<Write> {
    let key = self.issue(true);
    Ticket {
      cond_var: key.cond_var.clone(),
      index: self.next_id - 1,
      access: Write,
    }
  }
}
```
S