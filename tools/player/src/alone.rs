//! Players in the real world of the server, without a server: nothing waits for the clock,
//! so hours of play pass in seconds. One JSON object a line in, one line back for each.
//!
//!     ff-alone [--content DIR] [--map FILE]        "two-stages" is the test map with the ores of stage 2
//!
//! {"join": NAME, "team": 0}     gives the number of the player
//! {"player": N, "send": "Put", ...}   a wish, in the words of ff-player; "refused" says why not
//! {"player": N, "walk": [x, z], "near": mm}   sets off in a straight line, around what is in the way
//! {"wait": steps, "until": {...}}   lets time pass, and stops early when all of this is so:
//!     "arrived": N   "bag": [N, item, amount]   "inside": [entity, item, amount]
//!     with "any": [{...}, ...] instead of "until" it stops as soon as one of them is so; "hit" says which
//! {"player": N, "look": true}   where it stands, what it has, what stands there, what happened
//! {"player": N, "wants": UNLOCK}   what that unlock still costs; null asks for the stage
//! {"ground": [[x, z], ...]}   how high the land is there
//! {"possible": true}   what the factory rules can do today: recipes in some machine, and what can be dug or grown
//! {"check": true}   items that came from nowhere or were lost; has to be empty
//!
//! All lengths are millimetres. 60 steps are a second.

use ff_api::{Audience, Command, Deposit, EntityId, PlayerId, ServerCommand, SiteChange, SiteId, TeamId};
use ff_client_core::Shape;
use ff_content::{Content, MachineId, RecipeId};
use ff_factory::Factory;
use ff_player::legs::Legs;
use ff_player::words::{self, whole as number};
use ff_progress::Goal;
use ff_terrain::Map;
use ff_world::World;
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};
use std::io::{BufRead, Write};
use std::path::Path;
use std::sync::Arc;
use std::time::Duration;

const STEP: Duration = Duration::from_micros(16_667);

struct Alone {
    world: World,
    legs: BTreeMap<PlayerId, Legs>,
    news: Vec<(Audience, Value)>,
}

fn open(words: &[String]) -> Result<Alone, String> {
    let after = |key: &str| words.iter().position(|w| w == key).and_then(|i| words.get(i + 1));
    let content = Arc::new(match after("--content") {
        Some(folder) => Content::load(Path::new(folder))?,
        None => ff_client_core::content()?,
    });
    let map = match after("--map") {
        Some(two) if two == "two-stages" => ff_player::map::two_stages(&content)?,
        Some(file) => {
            let bytes = std::fs::read(file).map_err(|e| format!("{file}: {e}"))?;
            Map::from_pack(&content, &bytes).map_err(|e| format!("{file}: {e}"))?
        }
        None => Map::test_map(&content),
    };
    let mut world = World::new(content, Arc::new(map), 1)?;
    let begin = Command::Server { command: ServerCommand::Started { epoch: 1 } };
    world.apply(&begin).map_err(|e| format!("{e:?}"))?;
    Ok(Alone { world, legs: BTreeMap::new(), news: vec![] })
}

impl Alone {
    fn step(&mut self) -> Result<(), String> {
        for (&player, legs) in &mut self.legs {
            let (Some(p), Some(m)) = (self.world.players().get(player), self.world.players().motion(player)) else {
                continue;
            };
            let command = legs.step(p.pos, p.input.turn, m.up == 0, STEP);
            self.world.apply(&Command::Player { player, command }).map_err(|e| format!("{e:?}"))?;
        }
        self.world.advance();
        let content = self.world.content().clone();
        let events = self.world.take_events_with_audience();
        self.news.extend(events.into_iter().map(|(who, e)| (who, words::event(&content, &e))));
        self.world.take_changes(); // meant for copies of the factory, and there are none
        Ok(())
    }

    /// Is all of this so?
    fn so(&self, until: &Value) -> Result<bool, String> {
        let enough = |stacks: Value, name: &Value, amount: &Value| -> Result<bool, String> {
            let name = name.as_str().ok_or("an item has a name")?;
            self.world.content().find_item(name).ok_or(format!("{name} is unknown"))?;
            Ok(stacks[name].as_u64().unwrap_or(0) >= u64::from(number(amount)?))
        };
        if let Some(n) = until.get("arrived") {
            if !self.legs.get(&PlayerId(number(n)?)).ok_or("no such player")?.arrived() {
                return Ok(false);
            }
        }
        if let Some(b) = until.get("bag") {
            if !enough(self.bag(PlayerId(number(&b[0])?))?, &b[1], &b[2])? {
                return Ok(false);
            }
        }
        if let Some(i) = until.get("inside") {
            let all = self.world.factory().contents(self.world.content(), EntityId(number(&i[0])?));
            if !enough(words::stacks(self.world.content(), all.iter()), &i[1], &i[2])? {
                return Ok(false);
            }
        }
        Ok(true)
    }

    fn bag(&self, player: PlayerId) -> Result<Value, String> {
        let p = self.world.players().get(player).ok_or("no such player")?;
        Ok(words::stacks(self.world.content(), p.bag.slots().iter().flatten()))
    }

    fn look(&mut self, player: PlayerId) -> Result<Value, String> {
        let bag = self.bag(player)?;
        let (w, c) = (&self.world, self.world.content());
        let p = w.players().get(player).ok_or("no such player")?;
        let team = w.progress().team(p.team).ok_or("no such team")?;
        let things = w.building().all().map(|(e, b)| {
            let carries = if matches!(b.shape, Shape::Line { .. }) { w.factory().belt_items(e).len() } else { 0 };
            (e.0.to_string(), words::thing(c, &b.shape, carries, w.factory().view(c, e)))
        });
        let raising = w.outlines().iter().filter(|(_, o)| o.team == p.team);
        let raising = raising.map(|(e, o)| (e.0.to_string(), words::place(o.pos)));
        let mine = |who: &Audience| match who {
            Audience::World {} => true,
            Audience::Team { team } => *team == p.team,
            Audience::Player { player: one } => *one == player,
            _ => false,
        };
        let seen = json!({
            "step": w.step(),
            "pos": words::place(p.pos),
            "arrived": self.legs.get(&player).is_some_and(Legs::arrived),
            "bag": bag,
            "things": things.collect::<serde_json::Map<_, _>>(),
            "outlines": raising.collect::<serde_json::Map<_, _>>(),
            "deposits": words::deposits(c, w.map()),
            "unlocked": team.unlocked().iter().filter_map(|u| c.unlock(*u)).map(|u| &u.id).collect::<Vec<_>>(),
            "finished": team.finished(),
            "notes": self.news.iter().filter(|(who, _)| mine(who)).map(|(_, e)| e).collect::<Vec<_>>(),
        });
        self.news.clear();
        Ok(seen)
    }

    fn answer(&mut self, line: &str) -> Result<Value, String> {
        let ask: Value = serde_json::from_str(line).map_err(|e| e.to_string())?;
        if let Some(name) = ask["join"].as_str() {
            let team = TeamId(number(&ask["team"]).unwrap_or(0) as _);
            let join = ServerCommand::Join { name: name.into(), team };
            let player = self.world.apply(&Command::Server { command: join }).map_err(|e| format!("{e:?}"))?;
            let player = player.ok_or("nobody joined")?;
            self.legs.insert(player, Legs::default());
            return Ok(json!({ "player": player.0 }));
        }
        if !ask["wait"].is_null() {
            let from = self.world.step();
            if let Some(any) = ask["any"].as_array() {
                for left in (0..=number(&ask["wait"])?).rev() {
                    let mut hit = vec![];
                    for (i, until) in any.iter().enumerate() {
                        if !until.is_null() && self.so(until)? {
                            hit.push(i);
                        }
                    }
                    if left == 0 || !hit.is_empty() {
                        return Ok(json!({ "waited": self.world.step() - from, "hit": hit }));
                    }
                    self.step()?;
                }
            }
            let mut so = false;
            for _ in 0..number(&ask["wait"])? {
                so = !ask["until"].is_null() && self.so(&ask["until"])?;
                if so {
                    break;
                }
                self.step()?;
            }
            so = so || !ask["until"].is_null() && self.so(&ask["until"])?;
            return Ok(json!({ "waited": self.world.step() - from, "so": so }));
        }
        if let Some(places) = ask["ground"].as_array() {
            return words::ground(self.world.map(), places);
        }
        if ask["possible"] == true {
            return Ok(possible(self.world.content()));
        }
        if ask["check"] == true {
            let wrong = self.world.imbalance();
            let c = self.world.content();
            return Ok(json!(wrong
                .iter()
                .map(|(i, n)| json!([c.item(*i).map(|i| &i.id), n.to_string()]))
                .collect::<Vec<_>>()));
        }
        let player = PlayerId(number(&ask["player"])?);
        if let Some(what) = ask["send"].as_str() {
            let command = words::command(self.world.content(), what, &ask)?;
            let refused = self.world.apply(&Command::Player { player, command }).err();
            let why = refused.map(|why| format!("{why:?}").split([' ', '{']).next().unwrap_or_default().to_owned());
            return Ok(json!({ "refused": why }));
        }
        if let Some(to) = ask["walk"].as_array() {
            let at = |i: usize| to.get(i).and_then(Value::as_f64).ok_or("walk needs [x, z]");
            let legs = Legs::to(at(0)?, at(1)?, ask["near"].as_f64().unwrap_or(2000.0));
            *self.legs.get_mut(&player).ok_or("no such player")? = legs;
            return Ok(json!({}));
        }
        if let Some(unlock) = ask.get("wants") {
            let (w, c) = (&self.world, self.world.content());
            let goal = match unlock.as_str() {
                Some(name) => Goal::Unlock(c.find_unlock(name).ok_or(format!("{name} is unknown"))?),
                None => Goal::Stage,
            };
            let team = w.players().get(player).ok_or("no such player")?.team;
            let wants = w.progress().wants(c, team, goal).map_err(|e| format!("{e:?}"))?;
            let name = |i| c.item(i).map_or("?", |i| &i.id).to_owned();
            let all = wants.iter().map(|&(i, n)| (name(i), json!(n)));
            return Ok(Value::Object(all.collect()));
        }
        if ask["look"] == true {
            return self.look(player);
        }
        Err("nothing I know".into())
    }
}

/// Asks the factory itself, so this list can't fall behind it. The world adds rules of its own
/// about where something stands; those are not in here.
fn possible(c: &Content) -> Value {
    let (site, entity, team) = (SiteId(0), EntityId(1), TeamId(0));
    let (mut recipes, mut resources) = (BTreeSet::new(), BTreeSet::new());
    for (kind, machine) in (0u16..).map(MachineId).zip(&c.machines) {
        for resource in machine.extracts.iter().filter_map(|r| c.resource(*r)) {
            let deposit = Some(Deposit { item: resource.item, purity_pct: 100 });
            let add = SiteChange::AddMachine { entity, kind, deposit, team };
            if Factory::new(c, 1).check(c, site, &add).is_ok() {
                resources.insert(&resource.id);
            }
        }
        let mut factory = Factory::new(c, 1);
        if factory.change(c, site, &SiteChange::AddMachine { entity, kind, deposit: None, team }).is_err() {
            continue;
        }
        for (id, recipe) in (0u16..).map(RecipeId).zip(&c.recipes) {
            let set = SiteChange::SetRecipe { entity, recipe: Some(id) };
            if recipe.machines.contains(&kind) && factory.check(c, site, &set).is_ok() {
                recipes.insert(&recipe.id);
            }
        }
    }
    json!({ "recipes": recipes, "resources": resources })
}

fn main() {
    let words: Vec<String> = std::env::args().skip(1).collect();
    let mut alone = open(&words).unwrap_or_else(|e| {
        eprintln!("{e}");
        std::process::exit(2);
    });
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines().map_while(Result::ok) {
        let back = alone.answer(&line).unwrap_or_else(|e| json!({ "wrong": e }));
        if writeln!(out, "{back}").and_then(|()| out.flush()).is_err() {
            return;
        }
    }
}
