//! The thread that writes the log, so that the game doesn't stand still while the disk is
//! slow. It gets one piece of work at a time and hands it back when it is done.

use crate::disk::Disk;
use crate::log::{Batch, LogFile};
use crate::{Error, LogHead};
use std::sync::mpsc::{self, Receiver, RecvTimeoutError, Sender};
use std::sync::Arc;
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

/// The log that goes on after this batch.
pub(crate) struct Next {
    pub disk: Arc<dyn Disk>,
    pub name: String,
    pub head: LogHead,
    pub step: u64,
}

pub(crate) struct Work {
    /// The log. Afterwards the one that goes on.
    pub file: LogFile,
    pub batch: Batch,
    next: Option<Next>,
    /// The disk takes this much longer. For tests.
    slow: Duration,
    /// Whether the batch is on disk. `None` before it was tried.
    pub result: Option<Result<(), Error>>,
    /// Whether the next log goes on. `None` if there is none or the batch failed.
    pub turned: Option<Result<(), Error>>,
    /// The disk was full before anything of the batch was flushed, so it may be tried again.
    pub is_full: bool,
    pub took: Duration,
}

impl Work {
    pub fn new(file: LogFile, batch: Batch, next: Option<Next>, slow: Duration) -> Self {
        Self { file, batch, next, slow, result: None, turned: None, is_full: false, took: Duration::ZERO }
    }

    pub fn run(mut self) -> Self {
        let start = Instant::now();
        std::thread::sleep(self.slow);
        self.is_full = false;
        let result = self.file.append(&mut self.batch.bytes, || {
            self.is_full = true;
            false
        });
        if result.is_ok() {
            self.turned =
                self.next.take().map(|next| match LogFile::create(&*next.disk, &next.name, &next.head, next.step) {
                    Ok(new) => {
                        std::mem::replace(&mut self.file, new).close();
                        Ok(())
                    }
                    Err(e) => {
                        let _ = next.disk.remove(&next.name);
                        Err(e)
                    }
                });
        }
        self.result = Some(result);
        self.took = start.elapsed();
        self
    }
}

struct Thread {
    /// Gone when the thread is to end.
    work: Option<Sender<Work>>,
    done: Receiver<Work>,
    thread: Option<JoinHandle<()>>,
}

impl Thread {
    fn start() -> std::io::Result<Self> {
        let (work, todo) = mpsc::channel::<Work>();
        let (finished, done) = mpsc::channel();
        let run = move || {
            for work in todo {
                // Nobody asks any more once the store is dropped.
                let _ = finished.send(work.run());
            }
        };
        let thread = std::thread::Builder::new().name("log".into()).spawn(run)?;
        Ok(Self { work: Some(work), done, thread: Some(thread) })
    }
}

/// Ends the thread after its work.
impl Drop for Thread {
    fn drop(&mut self) {
        self.work = None;
        if let Some(thread) = self.thread.take() {
            let _ = thread.join();
        }
    }
}

#[derive(Default)]
pub(crate) struct Writer {
    thread: Option<Thread>,
    /// Done at once, because there is no thread.
    here: Option<Work>,
    /// Tests decide when the work is done.
    #[cfg(test)]
    pub hold: bool,
    #[cfg(test)]
    held: Option<Work>,
}

impl Writer {
    pub fn start(&mut self, work: Work) {
        #[cfg(test)]
        if self.hold {
            self.held = Some(work);
            return;
        }
        if self.thread.is_none() {
            self.thread = Thread::start().ok();
        }
        let sender = self.thread.as_ref().and_then(|t| t.work.as_ref());
        let left = match sender {
            Some(sender) => sender.send(work).err().map(|e| e.0),
            None => Some(work),
        };
        self.here = left.map(Work::run);
    }

    /// What was started, once it is done. `most`: how long to wait, `None` for as long as it
    /// takes.
    pub fn done(&mut self, most: Option<Duration>) -> Result<Option<Work>, Error> {
        #[cfg(test)]
        if self.held.is_some() {
            return Ok(if most == Some(Duration::ZERO) { None } else { self.held.take().map(Work::run) });
        }
        if let Some(work) = self.here.take() {
            return Ok(Some(work));
        }
        let Some(thread) = &self.thread else { return Err(Error::LogThread) };
        match most {
            None => thread.done.recv().map(Some).map_err(|_| Error::LogThread),
            Some(most) => match thread.done.recv_timeout(most) {
                Ok(work) => Ok(Some(work)),
                Err(RecvTimeoutError::Timeout) => Ok(None),
                Err(RecvTimeoutError::Disconnected) => Err(Error::LogThread),
            },
        }
    }

    /// The disk does what is held now.
    #[cfg(test)]
    pub fn let_go(&mut self) {
        if let Some(work) = self.held.take() {
            self.here = Some(work.run());
        }
    }

    /// Waits for the work at hand and ends the thread.
    pub fn stop(&mut self) {
        self.thread = None;
    }
}
