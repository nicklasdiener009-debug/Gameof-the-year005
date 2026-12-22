//! A client that speaks the protocol by itself, and so can say what the real one never would.

use crate::common::Stage;
use ff_api::*;
use ff_net::{Channel, Connection, Event, Limits};
use ff_protocol::{Answer, Answered, ClientMessage, JoinCode, Numbered, Opening, Reply, ServerMessage, Token};

pub struct Raw {
    pub line: Connection,
    pub opened: bool,
    pub heard: Vec<ServerMessage>,
    pub over: bool,
}

impl Raw {
    /// Opens the connection as everybody does.
    pub fn new(s: &mut Stage) -> Self {
        let address = s.server().invitation();
        let (at, fingerprint) = address.split_once('#').unwrap();
        let mut line = Connection::open(at.parse().unwrap(), fingerprint.parse().unwrap(), Limits::client()).unwrap();
        line.send(Channel::Reliable, Opening::ours(s.content.hash).encode()).unwrap();
        let mut new = Self { line, opened: false, heard: vec![], over: false };
        new.until(s, "reply", |c| c.opened);
        new
    }

    pub fn join(s: &mut Stage, name: &str, team: u16) -> Self {
        let mut new = Self::new(s);
        new.say(&hello(name, team, "a secret that is long enough"));
        new.until(s, "welcome", |c| c.heard.iter().any(|m| matches!(m, ServerMessage::Bag { .. })));
        new
    }

    pub fn say(&mut self, message: &ClientMessage) {
        let (channel, bytes) = message.encode().unwrap();
        let _ = self.line.send(channel, bytes);
    }

    pub fn command(&mut self, number: u32, command: PlayerCommand) {
        self.say(&ClientMessage::Commands { list: vec![Numbered { number, after: 0, command }] });
    }

    pub fn poll(&mut self) {
        for event in self.line.poll() {
            match event {
                Event::Message { channel, bytes } if self.opened => {
                    self.heard.push(ServerMessage::decode(channel, &bytes).unwrap());
                }
                Event::Message { bytes, .. } => self.opened = Reply::decode(&bytes).unwrap().refusal.is_none(),
                Event::Disconnected { .. } => self.over = true,
                Event::Connected => {}
            }
        }
    }

    #[track_caller]
    pub fn until(&mut self, s: &mut Stage, what: &str, so: impl Fn(&Self) -> bool) {
        for _ in 0..1200 {
            if so(self) {
                return;
            }
            s.frame();
            self.poll();
        }
        panic!("no {what}: {:?}", self.heard.iter().rev().take(5).collect::<Vec<_>>());
    }

    pub fn answers(&self) -> Vec<Answered> {
        let lists = self.heard.iter().filter_map(|m| match m {
            ServerMessage::Answers { list } => Some(list.clone()),
            _ => None,
        });
        lists.flatten().collect()
    }

    pub fn answer(&self, number: u32) -> Option<Answer> {
        self.answers().iter().find(|a| a.number == number).map(|a| a.answer.clone())
    }

    /// The reason that the server gave when it ended the connection.
    pub fn end(&mut self, s: &mut Stage) -> String {
        self.until(s, "end", |c| c.over);
        let last = self.heard.iter().find_map(|m| match m {
            ServerMessage::Bye { reason, again, .. } => Some((reason.clone(), *again)),
            _ => None,
        });
        let (reason, again) = last.expect("a reason");
        assert!(!again);
        reason
    }
}

pub fn hello(name: &str, team: u16, token: &str) -> ClientMessage {
    ClientMessage::Hello {
        name: name.into(),
        team: TeamId(team),
        token: Token(token.into()),
        run: 1,
        code: JoinCode::default(),
    }
}
