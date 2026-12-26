//! The ledger on a thread of its own, so that no step waits for its two disks.
//!
//! What this side reads is a copy of the book, and only what is on both disks gets into it. A
//! request that changes nothing is answered at once. Any other goes to the thread, and whoever
//! asked asks again: the ledger gives the same answer to the same request, however often it comes.

use crate::place::Place;
use crate::server::say;
use ff_ledger::{Asker, Book, Ledger};
use ff_protocol::{LedgerAnswer, LedgerRequest};
use std::collections::VecDeque;
use std::fs;
use std::path::PathBuf;
use std::sync::mpsc::{channel, Receiver, Sender, TryRecvError};
use std::thread::{sleep, JoinHandle};
use std::time::Duration;

enum Job {
    Write(Asker, LedgerRequest),
    /// A round that is over: closes its files and deletes its folder.
    Bury(Box<Place>, PathBuf),
    /// For tests: from now on every job takes this much longer.
    Slow(Duration),
}

pub(crate) struct Clerk {
    book: Book,
    jobs: Option<Sender<Job>>,
    /// One for each job, in their order.
    done: Receiver<Result<(), String>>,
    /// What the jobs under way write. `None`: nothing.
    under_way: VecDeque<Option<(Asker, LedgerRequest)>>,
    thread: Option<JoinHandle<()>>,
}

impl Clerk {
    pub fn start(mut ledger: Ledger) -> Result<Self, String> {
        let book = ledger.book().clone();
        let (jobs, todo) = channel();
        let (tell, done) = channel();
        let work = move || {
            let mut slow = Duration::ZERO;
            for job in todo {
                sleep(slow);
                let result = match job {
                    Job::Write(asker, request) => ledger.handle(asker, &request).map(drop).map_err(|e| e.to_string()),
                    Job::Bury(place, path) => {
                        bury(*place, path);
                        Ok(())
                    }
                    Job::Slow(by) => {
                        slow = by;
                        Ok(())
                    }
                };
                if tell.send(result).is_err() {
                    return;
                }
            }
        };
        let thread = std::thread::Builder::new().name("ff-ledger".into()).spawn(work).map_err(|e| e.to_string())?;
        Ok(Self { book, jobs: Some(jobs), done, under_way: VecDeque::new(), thread: Some(thread) })
    }

    /// Everything that is on both disks.
    pub fn book(&self) -> &Book {
        &self.book
    }

    /// `None`: it is being written. Ask again in a later tick.
    pub fn ask(&mut self, asker: Asker, request: &LedgerRequest) -> Result<Option<LedgerAnswer>, String> {
        if self.under_way.iter().flatten().any(|(a, r)| *a == asker && r == request) {
            return Ok(None);
        }
        let (answer, change) = self.book.judge(asker, request);
        if change.is_none() {
            return Ok(Some(answer));
        }
        self.give(Job::Write(asker, request.clone()), Some((asker, request.clone())))?;
        Ok(None)
    }

    pub fn bury(&mut self, place: Place, path: PathBuf) -> Result<(), String> {
        self.give(Job::Bury(Box::new(place), path), None)
    }

    pub fn slow_down(&mut self, by: Duration) {
        let _ = self.give(Job::Slow(by), None);
    }

    fn give(&mut self, job: Job, writes: Option<(Asker, LedgerRequest)>) -> Result<(), String> {
        self.jobs.as_ref().and_then(|jobs| jobs.send(job).ok()).ok_or("the thread of the ledger is gone")?;
        self.under_way.push_back(writes);
        Ok(())
    }

    /// Takes in what is written by now. After an error the server must stop: nothing can be said
    /// about what is on the disks.
    pub fn collect(&mut self) -> Result<(), String> {
        loop {
            match self.done.try_recv() {
                Ok(result) => self.finished(result)?,
                Err(TryRecvError::Empty) => return Ok(()),
                Err(TryRecvError::Disconnected) => return Err("the thread of the ledger is gone".into()),
            }
        }
    }

    /// Waits until everything is written.
    pub fn wait(&mut self) -> Result<(), String> {
        while !self.under_way.is_empty() {
            let result = self.done.recv().map_err(|_| "the thread of the ledger is gone")?;
            self.finished(result)?;
        }
        Ok(())
    }

    fn finished(&mut self, result: Result<(), String>) -> Result<(), String> {
        result.map_err(|e| format!("the ledger: {e}"))?;
        // The same requests in the same order make the same book.
        if let Some((asker, request)) = self.under_way.pop_front().flatten() {
            if let (_, Some(change)) = self.book.judge(asker, &request) {
                self.book.apply(change);
            }
        }
        Ok(())
    }
}

impl Drop for Clerk {
    /// The files are free again afterwards.
    fn drop(&mut self) {
        self.jobs = None;
        if let Some(thread) = self.thread.take() {
            let _ = thread.join();
        }
    }
}

fn bury(mut place: Place, path: PathBuf) {
    while place.store.wait_save().is_some() {}
    drop(place);
    // In one step out of the way: half a folder would stop the next start.
    let gone = path.with_extension("gone");
    if let Err(e) = fs::rename(&path, &gone).and_then(|()| fs::remove_dir_all(&gone)) {
        say(&format!("a round that is over is still there: {}: {e}", path.display()));
    }
}
