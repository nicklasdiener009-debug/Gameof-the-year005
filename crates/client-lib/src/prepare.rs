//! Builds something before the first picture, from a list of steps: to film and to test, where nobody
//! can build by hand. Every step is an ordinary wish, checked like that of a player.

use ff_api::{BuildKind, EntityId, Ground, PlayerCommand, PortRef, QuarterTurn};
use ff_base::Pos;
use ff_client_core::{Client, Note, Shape, State};
use serde_json::Value;
use std::collections::BTreeMap;

const FRAME: u64 = 16_667;
/// Seconds that the game may run ahead.
const MOST_AHEAD: f64 = 600.0;

/// `text` is what `ff_prepare` in `include/ff_game.h` explains.
pub fn prepare(client: &mut Client, text: &str) -> Result<(), String> {
    let file: Value = serde_json::from_str(text).map_err(|e| e.to_string())?;
    let yard = file.get("yard").ok_or("there is no \"yard\"")?;
    if *client.state() != State::Playing {
        return Err("the game hasn't begun; only a game without a server can be prepared".into());
    }
    let middle = client.me().pos;
    let mut work = Work { client, middle, names: BTreeMap::new() };
    for (n, step) in yard["steps"].as_array().ok_or("there are no \"steps\"")?.iter().enumerate() {
        work.step(step).map_err(|why| format!("step {}, {step}: {why}", n + 1))?;
    }
    let ahead = yard["ahead"].as_f64().unwrap_or(0.0).clamp(0.0, MOST_AHEAD);
    for _ in 0..(ahead * 60.0) as u32 {
        client.update(FRAME);
    }
    client.notes();
    Ok(())
}

struct Work<'a> {
    client: &'a mut Client,
    /// Where the player stands.
    middle: Pos,
    names: BTreeMap<String, EntityId>,
}

fn text<'a>(step: &'a Value, field: &str) -> Result<&'a str, String> {
    step[field].as_str().ok_or_else(|| format!("\"{field}\" is missing"))
}

impl Work<'_> {
    fn step(&mut self, step: &Value) -> Result<(), String> {
        let content = self.client.content().clone();
        let unknown = |id: &str| format!("there is no {id}");
        let command = if let Some(id) = step["build"].as_str() {
            let machine = content.find_machine(id).map(|id| BuildKind::Machine { id });
            let structure = || content.find_structure(id).map(|id| BuildKind::Structure { id });
            let kind = machine.or_else(structure).ok_or_else(|| unknown(id))?;
            let mm = |field: &str| (step[field].as_f64().unwrap_or(0.0) * 1000.0).round() as i32;
            let (x, z) = (self.middle.x + mm("east"), self.middle.z + mm("north"));
            let pos = Pos::new(x, self.client.land().height(x, z) + mm("up"), z);
            let turn = (step["turn"].as_u64().unwrap_or(0) % 4) as u8;
            PlayerCommand::Place { kind, pos, turn: QuarterTurn::new(turn) }
        } else if let Some(id) = step["line"].as_str() {
            let kind = content.find_transport(id).ok_or_else(|| unknown(id))?;
            let (from, to) = (self.port(text(step, "from")?)?, self.port(text(step, "to")?)?);
            PlayerCommand::PlaceLine { kind, from, to, via: vec![] }
        } else if let Some(id) = step["recipe"].as_str() {
            let recipe = Some(content.find_recipe(id).ok_or_else(|| unknown(id))?);
            PlayerCommand::SetRecipe { entity: self.named(text(step, "in")?)?, recipe }
        } else if let Some(id) = step["put"].as_str() {
            let item = content.find_item(id).ok_or_else(|| unknown(id))?;
            let amount = step["amount"].as_u64().and_then(|n| u32::try_from(n).ok()).ok_or("\"amount\" is missing")?;
            PlayerCommand::Put { entity: self.named(text(step, "in")?)?, item, amount }
        } else {
            return Err("it is no build, line, recipe or put".into());
        };
        let built = self.send(command)?;
        if let (Some(name), Some(entity)) = (step["as"].as_str(), built) {
            self.names.insert(name.to_owned(), entity);
        }
        Ok(())
    }

    fn named(&self, name: &str) -> Result<EntityId, String> {
        self.names.get(name).copied().ok_or_else(|| format!("nothing is called {name}"))
    }

    /// Such as "ore.1": the opening with this place in the content's list, from 0.
    fn port(&self, name: &str) -> Result<PortRef, String> {
        let (thing, port) = name.split_once('.').ok_or_else(|| format!("{name} names no opening"))?;
        let entity = self.named(thing)?;
        let Some(Shape::Block { kind: BuildKind::Machine { id }, .. }) =
            self.client.building().get(entity).map(|b| &b.shape)
        else {
            return Err(format!("{thing} is no machine"));
        };
        let machine = self.client.content().machine(*id).ok_or("it is unknown")?;
        let place = port.parse().ok().filter(|&n: &u8| usize::from(n) < machine.ports.len());
        let port = place.ok_or_else(|| format!("{thing} has no opening {port}"))?;
        Ok(PortRef { entity, port })
    }

    /// Without a server every wish is answered in the next step.
    fn send(&mut self, command: PlayerCommand) -> Result<Option<EntityId>, String> {
        let ours = self.client.send(command);
        self.client.update(FRAME);
        let (mut built, mut done) = (None, false);
        for note in self.client.notes() {
            match note {
                Note::Built { entity, .. } => built = Some(entity),
                Note::Done { number } if number == ours => done = true,
                Note::Refused { number, why } if number == ours => return Err(format!("refused, {why:?}")),
                _ => {}
            }
        }
        if done {
            Ok(built)
        } else {
            Err("nobody answered".into())
        }
    }
}
