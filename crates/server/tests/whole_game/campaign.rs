//! Play the server's numbered action log directly, so a long walk or a long
//! recipe only costs simulation steps. No edits to content or progress.
use ff_api::{
    Axis, Box3, BuildKind, EntityId, Event, Ground, PlayerCommand as Cmd, PlayerId, PortRef, QuarterTurn, Refusal,
    Stack, TeamId,
};
use ff_base::Pos;
use ff_content::{Content, Flow, Form, ItemId, MachineId, MachineKind, PortKind, RecipeId, Source, UnlockId};
use ff_protocol::Answer;
use ff_save::State;
use ff_server::{Entry, Game};
use ff_terrain::Map;
use std::{collections::BTreeSet, sync::Arc};

#[path = "discoveries.rs"]
mod discoveries;
#[path = "walk.rs"]
mod walk;
#[path = "workshop.rs"]
mod workshop;

const TEAM: TeamId = TeamId(0);

struct Run {
    game: Game,
    c: Arc<Content>,
    map: Arc<Map>,
    player: PlayerId,
    payer: PlayerId,
    made: BTreeSet<ItemId>,
    built: BTreeSet<MachineId>,
    ran: BTreeSet<RecipeId>,
    yard: Pos,
}

impl Run {
    fn new(size: usize) -> Self {
        let c = Arc::new(ff_client_core::content().unwrap());
        let map = Arc::new(Map::from_pack(&c, &super::pack("FF_MAP")).unwrap());
        let mut game = Game::new(c.clone(), map.clone(), 7).unwrap();
        for name in ["Ada", "Bob"].into_iter().take(size) {
            game.carry_out(&Entry::Join { name: name.into(), team: TEAM, token: [0; 32], run: 1, code: None }).unwrap();
        }
        let player = game.person("Ada").unwrap().player;
        let payer = game.person("Bob").map_or(player, |p| p.player);
        let yard = map.start(TEAM).plus(Pos::new(0, 0, 100_000));
        Self { game, c, map, player, payer, made: BTreeSet::new(), built: BTreeSet::new(), ran: BTreeSet::new(), yard }
    }

    fn send(&mut self, player: PlayerId, command: Cmd) -> Result<(), Refusal> {
        let name = if player == self.player { "Ada" } else { "Bob" };
        let number = self.game.person(name).unwrap().done + 1;
        self.game.carry_out(&Entry::Act { player, number, command }).unwrap();
        match &self.game.person(name).unwrap().answer(number).unwrap().answer {
            Answer::Done {} => Ok(()),
            Answer::Refused { why } => Err(why.clone()),
            Answer::Forgotten {} => unreachable!(),
        }
    }

    #[track_caller]
    fn act(&mut self, command: Cmd) {
        self.send(self.player, command.clone()).unwrap_or_else(|e| panic!("{command:?}: {e:?}"));
    }

    fn step(&mut self, n: u64) {
        for _ in 0..n {
            self.game.world.advance();
        }
    }

    fn feet(&self) -> Pos {
        self.game.world.players().get(self.player).unwrap().pos
    }

    // Exchange bulk stock between jobs. Nothing enters this set by being
    // listed in a recipe, only by harvesting it or seeing a finished batch.
    fn stock(&mut self, who: PlayerId, items: &[(ItemId, u32)]) {
        let stacks: Vec<_> = items
            .iter()
            .map(|&(item, amount)| {
                assert!(self.made.contains(&item), "never obtained {}", self.c.item(item).unwrap().id);
                Stack { item, amount }
            })
            .collect();
        self.game.world.stock_bag(who, &stacks);
    }

    fn gather(&mut self, item: ItemId) {
        let c = self.c.clone();
        let id = c.resources.iter().position(|r| r.item == item).unwrap();
        let (deposit, at) = self
            .map
            .deposits()
            .filter(|(_, d)| usize::from(d.resource.0) == id)
            .map(|(i, d)| (i, d.pos))
            .min_by_key(|(_, p)| p.distance(self.feet()))
            .unwrap();
        println!("dig {} at {at:?}", c.item(item).unwrap().id);
        self.walk(at, 2500);
        self.stock(self.player, &[]);
        self.act(Cmd::Mine { deposit });
        self.step(120);
        assert!(self.game.world.players().get(self.player).unwrap().bag.count(item) > 0);
        self.made.insert(item);
    }

    fn hand(&mut self, id: RecipeId) {
        let c = self.c.clone();
        let r = c.recipe(id).unwrap();
        self.stock(self.player, &r.inputs);
        self.act(Cmd::CraftByHand { recipe: id, times: 1 });
        self.step((u64::from(r.ticks) + 1) * ff_base::STEPS_PER_TICK);
        for &(item, n) in &r.outputs {
            assert!(self.game.world.players().get(self.player).unwrap().bag.count(item) >= n, "{}", r.id);
            self.made.insert(item);
        }
    }

    fn pay(&mut self, unlock: Option<UnlockId>, items: &[(ItemId, u32)]) {
        for &(item, mut left) in items {
            assert!(self.c.item(item).unwrap().stack > 0);
            while left > 0 {
                let amount = left.min(self.c.item(item).unwrap().stack);
                self.stock(self.payer, &[(item, amount)]);
                let cmd = match unlock {
                    Some(unlock) => Cmd::GiveForUnlock { unlock, item, amount },
                    None => Cmd::GiveForStage { item, amount },
                };
                self.send(self.payer, cmd).unwrap_or_else(|e| {
                    panic!("payment for {unlock:?}, {} x {amount}: {e:?}", self.c.item(item).unwrap().id)
                });
                left -= amount;
            }
        }
    }
}

impl Run {
    fn available(&self, cost: &[(ItemId, u32)]) -> bool {
        cost.iter().all(|(i, _)| self.made.contains(i))
    }

    // A milestone can give both a machine and recipes for its construction
    // materials. Keep working until another unlock or delivery is needed.
    fn work(&mut self) {
        let c = self.c.clone();
        loop {
            let before = (self.built.len(), self.ran.len());
            for (i, m) in c.machines.iter().enumerate() {
                let id = MachineId(i as u16);
                if m.kind == MachineKind::Extractor
                    && !self.built.contains(&id)
                    && self.game.world.progress().team(TEAM).unwrap().may_build_machine(id)
                    && self.available(&m.build_cost)
                {
                    self.dig(id);
                }
            }
            for (i, r) in c.recipes.iter().enumerate() {
                let id = RecipeId(i as u16);
                let team = self.game.world.progress().team(TEAM).unwrap();
                if self.ran.contains(&id) || !team.may_make(id) || !self.available(&r.inputs) {
                    continue;
                }
                if let Some(&m) = r
                    .machines
                    .iter()
                    .find(|&&m| team.may_build_machine(m) && self.available(&c.machine(m).unwrap().build_cost))
                {
                    self.workshop(m, Some(id));
                }
            }
            for (i, m) in c.machines.iter().enumerate() {
                let id = MachineId(i as u16);
                if self.built.contains(&id)
                    || !self.game.world.progress().team(TEAM).unwrap().may_build_machine(id)
                    || !self.available(&m.build_cost)
                {
                    continue;
                }
                match m.kind {
                    MachineKind::Extractor => continue,
                    _ if m.source == Some(Source::Water) => self.wheel(id),
                    MachineKind::Generator if m.source == Some(Source::Fuel) => {
                        if self.made.contains(&m.fuels[0].item) {
                            self.drive_bench(&m.id);
                        }
                    }
                    _ => self.workshop(id, None),
                }
            }
            if before == (self.built.len(), self.ran.len()) {
                break;
            }
        }
    }

    fn gates(&mut self, step: &str) {
        let team = self.game.world.progress().team(TEAM).unwrap();
        let has = |name: &str| team.unlocked().contains(&self.c.find_unlock(name).unwrap());
        for (machine, goal) in [("expedition_gate", "great_foundations"), ("raid_gate", "the_raid_gate")] {
            assert_eq!(team.may_build_machine(self.machine(machine)), has(goal));
        }
        let id = self.c.find_structure("alarm_bell").unwrap();
        assert_eq!(team.may_build_structure(id), has("the_great_alarm"));
        if step == "the_great_alarm" {
            self.walk(self.yard, 500);
            let c = self.c.clone();
            let bell = c.structure(id).unwrap();
            self.stock(self.player, &bell.build_cost);
            let pos = self.floor(self.yard.x - 10000, self.yard.z, bell.size);
            self.act(Cmd::Place { kind: BuildKind::Structure { id }, pos, turn: QuarterTurn::default() });
            let entity = self.game.world.building().all().last().unwrap().0;
            self.act(Cmd::Remove { entity });
        }
    }

    fn play(&mut self) {
        let c = self.c.clone();
        let share = c.balance[&format!("team_delivery_pct_{}", self.game.members(TEAM))] as u64;
        let mut stages: Vec<_> = c.stages.iter().collect();
        stages.sort_by_key(|s| s.order);
        for s in stages {
            let stage = c.find_stage(&s.id).unwrap();
            let known = self.game.world.progress().team(TEAM).unwrap();
            assert_eq!(known.stage(), stage);
            assert!(!known.finished());
            let start = self.game.world.tick();
            for raw in &c.resources {
                let item = c.item(raw.item).unwrap();
                if item.stage == stage && item.form == Form::Solid {
                    self.gather(raw.item);
                }
            }
            let mut steps: Vec<_> = c
                .unlocks
                .iter()
                .filter(|u| u.stage == stage && (u.is_bought() || u.how == ff_content::How::Start))
                .collect();
            steps.sort_by_key(|u| u.order);
            for u in steps {
                let id = c.find_unlock(&u.id).unwrap();
                println!("unlock {}", u.id);
                if u.is_bought() {
                    self.pay(Some(id), &u.cost);
                }
                assert!(self.game.world.progress().team(TEAM).unwrap().unlocked().contains(&id));
                let mut hand: Vec<_> = u.recipes.iter().copied().filter(|&i| c.recipe(i).unwrap().by_hand).collect();
                while let Some(at) = hand.iter().position(|&i| self.available(&c.recipe(i).unwrap().inputs)) {
                    self.hand(hand.remove(at));
                }
                self.work();
                self.gates(&u.id);
            }
            let team = self.game.world.progress().team(TEAM).unwrap();
            let missing: Vec<_> = c
                .recipes
                .iter()
                .enumerate()
                .filter(|(i, _)| team.may_make(RecipeId(*i as u16)) && !self.ran.contains(&RecipeId(*i as u16)))
                .map(|(_, r)| &r.id)
                .collect();
            assert!(missing.is_empty(), "{missing:?}");
            for (i, m) in c.machines.iter().enumerate() {
                let id = MachineId(i as u16);
                assert!(!team.may_build_machine(id) || self.built.contains(&id), "never built {}", m.id);
            }
            assert_eq!(u64::from(team.delivery_pct()), share);
            let delivery: Vec<_> =
                s.delivery.iter().map(|&(i, n)| (i, (u64::from(n) * share).div_ceil(100) as u32)).collect();
            assert!(!delivery.is_empty());
            assert!(team.delivery(&c).iter().all(|(_, total, left)| total == left));
            self.game.world.take_events();
            self.pay(None, &delivery);
            let events = self.game.world.take_events();
            assert_eq!(
                events.iter().filter(|e| matches!(e, Event::StageReached { .. } | Event::Finished {})).count(),
                1
            );
            assert_eq!(u32::from(self.game.world.progress().great_clock(&c).built), s.order);
            let team = self.game.world.progress().team(TEAM).unwrap();
            if s.order as usize == c.stages.len() {
                assert!(team.finished() && events.contains(&Event::Finished {}));
            } else {
                assert!(events.contains(&Event::StageReached { stage: team.stage() }));
            }
            println!(
                "{} delivered in {} ticks; {} recipes, {} machines",
                s.id,
                self.game.world.tick() - start,
                self.ran.len(),
                self.built.len()
            );
        }
        assert_eq!(self.built.len(), c.machines.len());
        assert!(c.resources.iter().all(|r| self.made.contains(&r.item)));
        // Additionally prove automation for every resource, including those
        // already mined by hand. Keep exploration independent of this tour.
        let save = self.game.sections();
        for r in &c.resources {
            let resource = c.find_resource(&r.id).unwrap();
            let m = c.machines.iter().filter(|m| m.extracts.contains(&resource)).min_by_key(|m| m.power_w).unwrap();
            println!("automate {}", r.id);
            self.extract(self.machine(&m.id), resource);
        }
        self.game = Game::from_sections(c.clone(), self.map.clone(), save).unwrap();
        self.explore();
    }
}

#[test]
#[ignore = "needs FF_MAP from world/build_map.py"]
fn solo() {
    Run::new(1).play();
}
#[test]
#[ignore = "needs FF_MAP from world/build_map.py"]
fn pair() {
    Run::new(2).play();
}

// Check the planned stage and position even without a generated land pack.
// The playthrough also checks the actual permissions before and after each payment.
#[test]
fn gates_and_alarm_open_on_schedule() {
    let c = ff_client_core::content().unwrap();
    for (step, stage, order) in [("great_foundations", 1, 17), ("the_raid_gate", 3, 4), ("the_great_alarm", 4, 15)] {
        let u = c.unlock(c.find_unlock(step).unwrap()).unwrap();
        assert_eq!((c.stage(u.stage).unwrap().order, u.order), (stage, order));
        assert!(u.is_bought());
        match step {
            "great_foundations" => assert!(u.machines.contains(&c.find_machine("expedition_gate").unwrap())),
            "the_raid_gate" => assert!(u.machines.contains(&c.find_machine("raid_gate").unwrap())),
            _ => assert!(u.structures.contains(&c.find_structure("alarm_bell").unwrap())),
        }
    }
}
