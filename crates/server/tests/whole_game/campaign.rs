use ff_save::State;
// Play the server's numbered action log directly, so a long walk or a long
// recipe only costs simulation steps. No edits to content or progress.
use ff_api::{Axis,Box3,BuildKind,EntityId,Event,Ground,PlayerCommand as Cmd,PlayerId,PortRef,QuarterTurn,Refusal,Stack,TeamId};
use ff_base::Pos;
use ff_content::{Content,Form,ItemId,MachineId,MachineKind,RecipeId,UnlockId,PortKind,Flow,Source};
use ff_protocol::Answer;
use ff_server::{Entry,Game};
use ff_terrain::Map;
use std::{sync::Arc,collections::BTreeSet};

const TEAM:TeamId=TeamId(0);
struct Run {
    game:Game,
    c:Arc<Content>,
    map:Arc<Map>,
    player:PlayerId,
    payer:PlayerId,
    number:u32,
    made:BTreeSet<ItemId>,
    built:BTreeSet<MachineId>,
    ran:BTreeSet<RecipeId>,
    yard:Pos,
}

impl Run {
    fn new(size:usize)->Self {
        let c=Arc::new(ff_client_core::content().unwrap());
        let map=Arc::new(Map::from_pack(&c,&super::pack("FF_MAP")).unwrap());
        let mut game=Game::new(c.clone(),map.clone(),7).unwrap();
        for name in ["Ada","Bob"].into_iter().take(size){
            game.carry_out(&Entry::Join{name:name.into(),team:TEAM,token:[0;32],run:1,code:None}).unwrap();
        }
        let player=game.person("Ada").unwrap().player;
        let payer=game.person("Bob").map_or(player,|p|p.player);
        let yard=map.start(TEAM).plus(Pos::new(0,0,100_000));
        Self{game,c,map,player,payer,number:0,made:BTreeSet::new(),built:BTreeSet::new(),ran:BTreeSet::new(),yard}
    }

    fn send(&mut self,player:PlayerId,command:Cmd)->Result<(),Refusal>{
        self.number+=1;
        let number=self.number;
        self.game.carry_out(&Entry::Act{player,number,command}).unwrap();
        let name=if player==self.player{"Ada"}else{"Bob"};
        match &self.game.person(name).unwrap().answer(number).unwrap().answer{
            Answer::Done{}=>Ok(()), Answer::Refused{why}=>Err(why.clone()), Answer::Forgotten{}=>unreachable!()
        }
    }

    #[track_caller]
    fn act(&mut self,command:Cmd){
        self.send(self.player,command.clone()).unwrap_or_else(|e|panic!("{command:?}: {e:?}"));
    }

    fn step(&mut self,n:u64){
        for _ in 0..n {self.game.world.advance();}
    }

    fn feet(&self)->Pos{self.game.world.players().get(self.player).unwrap().pos}

    fn move_for(&mut self,turn:u16,forward:i8,jump:bool,n:u64){
        let command=Cmd::Move{right:Axis::new(0),forward:Axis::new(forward),turn,jump,sprint:true};
        self.game.carry_out(&Entry::Move{player:self.player,command}).unwrap();
        self.step(n);
    }

    // When the straight path hits a cliff or a tree, preview short runs using
    // the same collision and jumping rules as a player. Replay the way out.
    fn detour(&mut self,to:Pos)->bool{
        let distance=|p:Pos|p.distance(Pos::new(to.x,p.y,to.z));
        let start=distance(self.feet());
        let mut queue=std::collections::BinaryHeap::new();
        let mut seen=BTreeSet::new();
        let mut paths=vec![(self.feet(),self.game.world.players().motion(self.player).unwrap(),vec![])];
        queue.push((std::cmp::Reverse(start),0usize));
        while let Some((_,k))=queue.pop(){
            let (at,motion,path)=paths[k].clone();
            if distance(at)+3000<start||distance(at)<1500{
                for turn in path{self.move_for(turn,127,true,30);}
                return true
            }
            if paths.len()>10000{break}
            for i in 0..8{
                let turn=i*8192;
                let input=ff_players::Input{forward:127,turn,jump:true,sprint:true,right:0};
                let (mut p,mut m)=(at,motion);
                for _ in 0..30{ff_players::walk(&mut p,&mut m,&input,100,&*self.map,&(&*self.map,self.game.world.building()));}
                if !seen.insert((p.x/2000,p.z/2000)){continue}
                let mut next=path.clone();
                next.push(turn);
                queue.push((std::cmp::Reverse(distance(p)+next.len() as u64*1800),paths.len()));
                paths.push((p,m,next));
            }
        }
        false
    }

    fn walk(&mut self,to:Pos,near:i32){assert!(self.try_walk(to,near),"stuck {:?} -> {to:?}",self.feet());}
    fn try_walk(&mut self,to:Pos,near:i32)->bool{
        let mut best=u64::MAX;
        for i in 0..20000{
            let at=self.feet();
            let (x,z)=(f64::from(to.x-at.x),f64::from(to.z-at.z));
            if x.hypot(z)<f64::from(near){self.move_for(0,0,false,6);return true}
            if i%5==0{
                let distance=at.distance(Pos::new(to.x,at.y,to.z));
                if distance+200>=best{if !self.detour(to){return false}best=u64::MAX;continue}
                best=distance;
            }
            let turn=(x.atan2(z)/std::f64::consts::TAU*65536.0).round() as i32 as u16;
            self.move_for(turn,127,false,6);
        }
        false
    }

    fn stock(&mut self,who:PlayerId,items:&[(ItemId,u32)]){
        let stacks:Vec<_>=items.iter().map(|&(item,amount)|{
            assert!(self.made.contains(&item),"never obtained {}",self.c.item(item).unwrap().id);
            Stack{item,amount}
        }).collect();
        self.game.world.stock_bag(who,&stacks);
    }

    fn gather(&mut self,item:ItemId){
        let c=self.c.clone();
        let id=c.resources.iter().position(|r|r.item==item).unwrap();
        let (deposit,at)=self.map.deposits().filter(|(_,d)|usize::from(d.resource.0)==id)
            .map(|(i,d)|(i,d.pos)).min_by_key(|(_,p)|p.distance(self.feet())).unwrap();
        println!("dig {} at {at:?}",c.item(item).unwrap().id);
        self.walk(at,2500);
        self.stock(self.player,&[]);
        self.act(Cmd::Mine{deposit});
        self.step(120);
        assert!(self.game.world.players().get(self.player).unwrap().bag.count(item)>0);
        self.made.insert(item);
    }

    fn hand(&mut self,id:RecipeId){
        let c=self.c.clone();
        let r=c.recipe(id).unwrap();
        self.stock(self.player,&r.inputs);
        self.act(Cmd::CraftByHand{recipe:id,times:1});
        self.step(u64::from(r.ticks)*3+3);
        for &(item,n) in &r.outputs{
            assert!(self.game.world.players().get(self.player).unwrap().bag.count(item)>=n,"{}",r.id);
            self.made.insert(item);
        }
    }

    fn pay(&mut self,unlock:Option<UnlockId>,items:&[(ItemId,u32)]){
        for &(item,mut left) in items{
            while left>0{
                let amount=left.min(self.c.item(item).unwrap().stack);
                self.stock(self.payer,&[(item,amount)]);
                let cmd=match unlock{
                    Some(unlock)=>Cmd::GiveForUnlock{unlock,item,amount},
                    None=>Cmd::GiveForStage{item,amount}
                };
                self.send(self.payer,cmd).unwrap();
                left-=amount;
            }
        }
    }
}

#[derive(Clone,Copy)]
struct Block{entity:EntityId,id:MachineId,pos:Pos}

impl Run{
    fn machine(&self,name:&str)->MachineId{self.c.find_machine(name).unwrap()}

    fn floor(&self,x:i32,z:i32,size:Pos)->Pos{
        let b=Box3::standing(Pos::new(x,0,z),size,0);
        let y=[b.low.x,x,b.high.x].into_iter().flat_map(|x|[b.low.z,z,b.high.z].map(|z|self.map.height(x,z))).max().unwrap();
        Pos::new(x,y,z)
    }

    fn place(&mut self,id:MachineId,x:i32,z:i32)->Block{
        let c=self.c.clone();
        let m=c.machine(id).unwrap();
        self.stock(self.player,&m.build_cost);
        let pos=self.floor(x,z,m.size);
        let cmd=Cmd::Place{kind:BuildKind::Machine{id},pos,turn:QuarterTurn::default()};
        self.send(self.player,cmd).unwrap_or_else(|e|panic!("placing {} at {pos:?} from {:?}: {e:?}",m.id,self.feet()));
        let entity=self.game.world.building().all().last().unwrap().0;
        self.built.insert(id);
        Block{entity,id,pos}
    }

    fn remove(&mut self,b:Block){
        self.stock(self.player,&[]);
        let aisle=self.feet();
        let far=b.id==self.machine("cistern")&&aisle.distance(b.pos)>25000;
        let corner=Pos::new(aisle.x,aisle.y,b.pos.z+2000);
        if far{self.walk(corner,500);self.walk(Pos::new((b.pos.x+aisle.x)/2,aisle.y,corner.z),500);}
        self.act(Cmd::Remove{entity:b.entity});
        if far{self.walk(corner,500);self.walk(aisle,500);}
    }

    fn line(&mut self,name:&str,from:PortRef,to:PortRef){
        let kind=self.c.find_transport(name).unwrap();
        let plan=self.game.world.building().plan_line(&self.c,&*self.map,TEAM,kind,from,to,&[]).unwrap();
        self.stock(self.player,&plan.cost);
        self.act(Cmd::PlaceLine{kind,from,to,via:vec![]});
    }

    fn liquid(&mut self,b:Block,item:ItemId,index:usize)->Block{
        self.tank(b,item,index,Flow::In)
    }

    fn tank(&mut self,b:Block,item:ItemId,index:usize,flow:Flow)->Block{
        let feeding=flow==Flow::In;
        let c=self.c.clone();
        let ports=&c.machine(b.id).unwrap().ports;
        let mut ins=ports.iter().enumerate().filter(|(_,p)|p.kind==PortKind::Pipe&&p.flow==flow);
        let count=ins.clone().count();
        let (port,p)=ins.nth(index).unwrap();
        let tank=self.machine("cistern");
        let (out,q)=c.machine(tank).unwrap().ports.iter().enumerate().find(|(_,p)|p.flow!=flow).unwrap();
        let offset=if count<2{0}else if index==0{-2000}else{2000};
        let x=b.pos.x+p.pos.x-q.pos.x+offset;
        let z=b.pos.z+p.pos.z-q.pos.z+if feeding{-4500}else{4500};
        let aisle=self.feet();
        let far=aisle.distance(Pos::new(x,aisle.y,z))>25000;
        let corner=Pos::new(aisle.x,aisle.y,z+2000);
        let side=Pos::new((aisle.x+x)/2,aisle.y,z+2000);
        if far{self.walk(corner,500);self.walk(side,500);}
        let tank=self.place(tank,x,z);
        let machine_port=PortRef{entity:b.entity,port:port as u8};
        let tank_port=PortRef{entity:tank.entity,port:out as u8};
        if feeding{
            assert!(self.made.contains(&item));
            self.game.world.stock_tank(tank.entity,item);
            self.line("pipe_1",tank_port,machine_port);
        }else{
            self.line("pipe_1",machine_port,tank_port);
            self.step(120);
            let held=self.game.world.factory().view(&c,tank.entity).unwrap().inside;
            assert!(held.iter().any(|s|s.item==item&&s.amount>0),"no {} from {}: {held:?}",c.item(item).unwrap().id,c.machine(b.id).unwrap().id);
        }
        if far{self.walk(corner,500);self.walk(aisle,500);}
        tank
    }

    fn put(&mut self,b:Block,item:ItemId,amount:u32){
        self.stock(self.player,&[(item,amount)]);
        self.act(Cmd::Put{entity:b.entity,item,amount});
    }

    // Stand in the aisle between the driven machine to the west and its engine.
    fn power(&mut self,b:Block,engine:&str)->Vec<Block>{
        let c=self.c.clone();
        let id=self.machine(engine);
        let m=c.machine(id).unwrap();
        let load=c.machine(b.id).unwrap();
        let x=b.pos.x+load.size.x/2+8000+m.size.x/2;
        let gen=self.place(id,x,b.pos.z);
        let mut blocks=vec![gen];
        let shaft=|b:Block,dir:i32|{
            let ports=&c.machine(b.id).unwrap().ports;
            let port=ports.iter().position(|p|p.kind==PortKind::Shaft&&p.out.x.signum()==dir).unwrap();
            PortRef{entity:b.entity,port:port as u8}
        };
        let drive=["shaft_3","shaft_2","shaft_1"].into_iter().find(|s|{
            let t=c.find_transport(s).unwrap();
            self.game.world.progress().team(TEAM).unwrap().may_build_transport(t)&&self.available(&c.transport(t).unwrap().build_cost)
        }).unwrap();
        self.line(drive,shaft(gen,-1),shaft(b,1));
        for &(item,_) in &m.needs{blocks.push(self.liquid(gen,item,0));}
        if let Some(f)=m.fuels.first(){
            let i=c.item(f.item).unwrap();
            if i.form==Form::Liquid{blocks.push(self.liquid(gen,f.item,0));}
            else{self.put(gen,f.item,i.stack);}
        }
        blocks
    }

    fn workshop(&mut self,id:MachineId,recipe:Option<RecipeId>){
        let c=self.c.clone();
        let m=c.machine(id).unwrap();
        let r=recipe.map(|i|c.recipe(i).unwrap());
        println!("{} {}",m.id,r.map_or("",|r|&r.id));
        self.walk(self.yard,500);
        let b=self.place(id,self.yard.x-4000-m.size.x/2,self.yard.z);
        let entity=b.entity;
        let mut blocks=vec![b];
        let watts=r.and_then(|r|r.power_w).unwrap_or(m.power_w);
        if watts>0||m.stores_kj>0{
            let engine=["horse_mill","coal_engine","oil_engine","great_engine"].into_iter().find(|name|c.machine(self.machine(name)).unwrap().generates_w>=watts).unwrap_or("great_engine");
            blocks.extend(self.power(b,engine));
        }
        if let Some(r)=r{
            self.act(Cmd::SetRecipe{entity,recipe});
            let mut pipe=0;
            for &(item,n) in &r.inputs{
                if c.item(item).unwrap().form==Form::Solid{self.put(b,item,n);}
                else{blocks.push(self.liquid(b,item,pipe));pipe+=1;}
            }
            let output=r.outputs[0].0;
            let made=|game:&Game|game.world.factory().flows().get(&output).map_or(0,|f|f.made);
            let before=made(&self.game);
            let engine=blocks[1];
            let motor=c.machine(engine.id).unwrap();
            let fuel=motor.fuels[0].item;
            
            let clinker=c.find_item("clinker").unwrap();
            for _ in 0..r.ticks*2+200{
                self.step(3);
                if self.game.world.tick().is_multiple_of(100){
                    let v=self.game.world.factory().view(&c,engine.entity).unwrap();
                    let stock=|item|v.inside.iter().filter(|s|s.item==item).map(|s|s.amount).sum::<u32>();
                    if stock(clinker)>0{
                        self.stock(self.player,&[]);
                        self.act(Cmd::Take{entity:engine.entity,item:clinker,amount:stock(clinker)});
                        self.made.insert(clinker);
                    }
                    if c.item(fuel).unwrap().form==Form::Solid&&stock(fuel)<10{self.put(engine,fuel,50);}
                    if let Some(&(item,_))=motor.needs.first(){
                        let tank=blocks[2];
                        if self.game.world.factory().view(&c,tank.entity).unwrap().inside.is_empty(){
                            self.remove(tank);
                            blocks[2]=self.liquid(engine,item,0);
                        }
                    }
                }
                if self.game.world.tick().is_multiple_of(10)&&made(&self.game)>before{break}
            }
            let view=self.game.world.factory().view(&c,entity).unwrap();
            assert!(made(&self.game)>before,"{}: {:?} {:?}",r.id,view.state,view.inside);
            for &(item,n) in &r.outputs{
                assert!(view.inside.iter().any(|s|s.item==item&&s.amount>=n),"{}: {:?} {:?} {:?}",r.id,view.state,view.inside,view.power_pct);
                self.made.insert(item);
                if c.item(item).unwrap().form==Form::Solid{
                    self.stock(self.player,&[]);
                    self.act(Cmd::Take{entity,item,amount:n});
                }
            }
            let liquids=r.outputs.iter().filter(|(i,_)|c.item(*i).unwrap().form==Form::Liquid);
            for (index,&(item,_)) in liquids.enumerate(){
                blocks.push(self.tank(b,item,index,Flow::Out));
            }
            self.ran.insert(recipe.unwrap());
        }else if watts>0||m.stores_kj>0{
            self.step(180);
            assert!(self.game.world.factory().power(entity).is_some_and(|p|p.supply>0),"{}",m.id);
            let v=self.game.world.factory().view(&c,entity).unwrap();
            assert_eq!(v.power_pct,100,"{}",m.id);
            assert!(self.game.world.factory().powered(entity),"{}",m.id);
        }
        for block in blocks.into_iter().rev(){self.remove(block);}
    }
}

impl Run{
    fn dig(&mut self,id:MachineId){
        let c=self.c.clone();
        let m=c.machine(id).unwrap();
        let resource=*m.extracts.iter().min_by_key(|&&r|self.map.deposits().filter(|(_,d)|d.resource==r).map(|(_,d)|d.pos.distance(self.yard)).min()).unwrap();
        self.extract(id,resource);
    }
    fn extract(&mut self,id:MachineId,resource:ff_content::ResourceId){
        let c=self.c.clone();
        let m=c.machine(id).unwrap();
        let item=c.resource(resource).unwrap().item;
        let engine=if m.power_w<=c.machine(self.machine("horse_mill")).unwrap().generates_w{"horse_mill"}else{"windmill"};
        let gen=self.machine(engine);
        let mut deposits:Vec<_>=self.map.deposits().filter(|(_,d)|d.resource==resource && self.game.world.owner(d.site).is_none_or(|t|t==TEAM))
            .map(|(_,d)|d.pos).collect();
        deposits.sort_by_key(|p|p.distance(self.feet()));
        let save=self.game.sections();
        let at=deposits.into_iter().find(|&at|{
            let x=at.x+m.size.x/2+4000;
            let mill_x=x+4000+c.machine(gen).unwrap().size.x/2;
            for (id,middle) in [(id,at.x),(gen,mill_x)]{
                let p=self.floor(middle,at.z,c.machine(id).unwrap().size);
                if self.map.site_at(middle,at.z)!=self.map.site_at(at.x,at.z)||self.game.world.building().may_stand(&c,&*self.map,&[],&BuildKind::Machine{id},p,0,false).is_err(){return false}
            }
            if self.try_walk(Pos::new(x,at.y,at.z),500){return true}
            self.game=Game::from_sections(c.clone(),self.map.clone(),save.clone()).unwrap();
            false
        }).unwrap();
        println!("{} at {at:?}",m.id);

        let b=self.place(id,at.x,at.z);
        let blocks=self.power(b,engine);
        self.step(600);
        let v=self.game.world.factory().view(&c,b.entity).unwrap();
        assert!(v.inside.iter().any(|s|s.item==item&&s.amount>0),"{}: {:?} {:?}",m.id,v.state,v.inside);
        if c.item(item).unwrap().form==Form::Liquid{
            let tank=self.tank(b,item,0,Flow::Out);
            self.remove(tank);
        }
        self.made.insert(item);
        for block in blocks.into_iter().rev(){self.remove(block);}
        self.remove(b);
    }

    fn available(&self,cost:&[(ItemId,u32)])->bool{cost.iter().all(|(i,_)|self.made.contains(i))}

    fn work(&mut self){
        let c=self.c.clone();
        loop{
            let before=(self.built.len(),self.ran.len());
            for (i,m) in c.machines.iter().enumerate(){
                let id=MachineId(i as u16);
                if m.kind==MachineKind::Extractor&&!self.built.contains(&id)&&self.game.world.progress().team(TEAM).unwrap().may_build_machine(id)&&self.available(&m.build_cost){self.dig(id);}
            }
            for (i,r) in c.recipes.iter().enumerate(){
                let id=RecipeId(i as u16);
                let team=self.game.world.progress().team(TEAM).unwrap();
                if self.ran.contains(&id)||!team.may_make(id)||!self.available(&r.inputs){continue}
                if let Some(&m)=r.machines.iter().find(|&&m|team.may_build_machine(m)&&self.available(&c.machine(m).unwrap().build_cost)){
                    self.workshop(m,Some(id));
                }
            }
            for (i,m) in c.machines.iter().enumerate(){
                let id=MachineId(i as u16);
                if self.built.contains(&id)||!self.game.world.progress().team(TEAM).unwrap().may_build_machine(id)||!self.available(&m.build_cost){continue}
                match m.kind{
                    MachineKind::Extractor=>continue,
                    _ if m.source==Some(Source::Water)=>self.wheel(id),
                    MachineKind::Generator if m.source==Some(Source::Fuel)=>continue,
                    _=>self.workshop(id,None),
                }
            }
            if before==(self.built.len(),self.ran.len()){break}
        }
    }

    fn wheel(&mut self,id:MachineId){
        let c=self.c.clone();let m=c.machine(id).unwrap();
        let mut best=None;
        for dx in (-1500..=1500).step_by(4){
            for dz in (-1500..=1500).step_by(4){
                let x=self.yard.x+dx*1000;
                let z=self.yard.z+dz*1000;
                if self.map.land().water(x,z).is_none(){continue}
                let pos=self.floor(x,z,m.size);
                if best.is_some_and(|p:Pos|p.distance(self.yard)<=pos.distance(self.yard)){continue}
                if self.map.turns_a_wheel(&Box3::standing(pos,m.size,0))&&
                    self.game.world.building().may_stand(&self.c,&*self.map,&[],&BuildKind::Machine{id},pos,0,false).is_ok(){best=Some(pos);}
            }
        }
        let p=best.unwrap();
        self.walk(p.plus(Pos::new(-6000,0,0)),700);
        let b=self.place(id,p.x,p.z);
        let bench=self.machine("shaping_bench");
        let at=self.place(bench,p.x-m.size.x/2-8000-self.c.machine(bench).unwrap().size.x/2,p.z);
        let port=|b:Block,dir:i32|PortRef{entity:b.entity,port:self.c.machine(b.id).unwrap().ports.iter().position(|p|p.kind==PortKind::Shaft&&p.out.x.signum()==dir).unwrap() as u8};
        self.line("shaft_1",port(b,-1),port(at,1));
        let recipe=self.c.find_recipe("plank").unwrap();
        let r=self.c.recipe(recipe).unwrap().clone();
        self.act(Cmd::SetRecipe{entity:at.entity,recipe:Some(recipe)});
        for (i,n) in r.inputs{self.put(at,i,n);}
        self.step(600);
        assert!(self.game.world.factory().view(&self.c,at.entity).unwrap().inside.iter().any(|s|s.item==r.outputs[0].0));
        self.remove(at);
        self.remove(b);
    }

    fn gates(&mut self,step:&str){
        let team=self.game.world.progress().team(TEAM).unwrap();
        let has=|name:&str|team.unlocked().contains(&self.c.find_unlock(name).unwrap());
        for (machine,goal) in [("expedition_gate","great_foundations"),("raid_gate","the_raid_gate")]{
            assert_eq!(team.may_build_machine(self.machine(machine)),has(goal));
        }
        let id=self.c.find_structure("alarm_bell").unwrap();
        assert_eq!(team.may_build_structure(id),has("the_great_alarm"));
        if step=="the_great_alarm"{
            self.walk(self.yard,500);
            let c=self.c.clone();
            let bell=c.structure(id).unwrap();
            self.stock(self.player,&bell.build_cost);
            let pos=self.floor(self.yard.x-10000,self.yard.z,bell.size);
            self.act(Cmd::Place{kind:BuildKind::Structure{id},pos,turn:QuarterTurn::default()});
            let entity=self.game.world.building().all().last().unwrap().0;
            self.act(Cmd::Remove{entity});
        }
    }

    fn play(&mut self){
        let c=self.c.clone();
        let mut stages:Vec<_>=c.stages.iter().collect();
        stages.sort_by_key(|s|s.order);
        for s in stages{
            let stage=c.find_stage(&s.id).unwrap();
            let known=self.game.world.progress().team(TEAM).unwrap();
            assert_eq!(known.stage(),stage);
            assert!(!known.finished());
            let start=self.game.world.tick();
            for raw in &c.resources{
                let item=c.item(raw.item).unwrap();
                if item.stage==stage&&item.form==Form::Solid{self.gather(raw.item);}
            }
            let mut steps:Vec<_>=c.unlocks.iter().filter(|u|u.stage==stage&&(u.is_bought()||u.how==ff_content::How::Start)).collect();
            steps.sort_by_key(|u|u.order);
            for u in steps{
                let id=c.find_unlock(&u.id).unwrap();
                println!("unlock {}",u.id);
                if u.is_bought(){self.pay(Some(id),&u.cost);}
                assert!(self.game.world.progress().team(TEAM).unwrap().unlocked().contains(&id));
                let mut hand:Vec<_>=u.recipes.iter().copied().filter(|&i|c.recipe(i).unwrap().by_hand).collect();
                while let Some(at)=hand.iter().position(|&i|self.available(&c.recipe(i).unwrap().inputs)){
                    self.hand(hand.remove(at));
                }
                self.work();
                self.gates(&u.id);
            }
            let team=self.game.world.progress().team(TEAM).unwrap();
            let missing:Vec<_>=c.recipes.iter().enumerate().filter(|(i,_)|team.may_make(RecipeId(*i as u16))&&!self.ran.contains(&RecipeId(*i as u16))).map(|(_,r)|&r.id).collect();
            assert!(missing.is_empty(),"{missing:?}");
            let delivery:Vec<_>=team.delivery(&c).into_iter().map(|(i,_,n)|(i,n)).collect();
            self.game.world.take_events();
            self.pay(None,&delivery);
            let events=self.game.world.take_events();
            assert_eq!(u32::from(self.game.world.progress().great_clock(&c).built),s.order);
            let team=self.game.world.progress().team(TEAM).unwrap();
            if s.order as usize==c.stages.len(){
                assert!(team.finished()&&events.contains(&Event::Finished{}));
            }else{
                assert!(events.contains(&Event::StageReached{stage:team.stage()}));
            }
            println!("{} delivered in {} ticks; {} recipes, {} machines",s.id,self.game.world.tick()-start,self.ran.len(),self.built.len());
        }
        assert_eq!(self.built.len(),c.machines.len());
        let save=self.game.sections();
        for r in &c.resources{
            let resource=c.find_resource(&r.id).unwrap();
            let m=c.machines.iter().filter(|m|m.extracts.contains(&resource)).min_by_key(|m|m.power_w).unwrap();
            println!("automate {}",r.id);
            self.extract(self.machine(&m.id),resource);
        }
        self.game=Game::from_sections(c.clone(),self.map.clone(),save).unwrap();
        self.explore();
    }
}

#[test]
#[ignore="needs FF_MAP from world/build_map.py"]
fn solo(){Run::new(1).play();}
#[test]
#[ignore="needs FF_MAP from world/build_map.py"]
fn pair(){Run::new(2).play();}

impl Run{
    fn explore(&mut self){
        let map=self.map.clone();
        let c=self.c.clone();
        let save=self.game.sections();let stock=self.made.clone();
        let mut covered=self.game.world.progress().team(TEAM).unwrap().unlocked().clone();
        for (i,p) in c.clocks.iter().enumerate(){println!("clock {i} {}",p.id);}
        let sites:Vec<_>=map.old_machines().collect();
        for i in [7,23,34,16,22,49,28,44,5,11,17,39,8,33,9,54,20,43]{
            let p=sites[i];
            self.walk(Pos::new(p.x,map.height(p.x,p.z),p.z),7500);
            self.step(2100);
        }
        covered.extend(self.game.world.progress().team(TEAM).unwrap().unlocked());
        println!("after search {}",covered.len());
        let mut order=[16,29,22,7,14,19,3,12,8,18,26,17,6,23,9,1];
        for route in ["F0110010100021121", "R1200122222011202", "R2112110201202020", "F1211100112021000", "F-222212220210112", "R-200200000120120", "F-21-1202121-000-", "R--2222---1--1010", "R--121--22----122", "F--110--1022-2-10", "F-000000-2021--0-", "F2-002011--21121-", "R----02-2----11-2", "F-102011222002002"]{
        self.game=Game::from_sections(c.clone(),map.clone(),save.clone()).unwrap();
        self.made=stock.clone();
        let reverse=route.starts_with('R');
        if reverse{order.reverse();}
        for (i,pick) in order.into_iter().zip(route.bytes().skip(1)){
            let p=&c.clocks[i];
            if reverse&&i==29{self.walk(Pos::new(0,0,1000000),20000);}
            println!("heading to {} {}",i,p.id);
            self.walk(Pos::new(p.x,map.height(p.x,p.z),p.z),16000);
            if pick==b'-'{continue}
            let clock=ff_content::ClockId(i as u16);
            for &(item,amount) in &p.goods{
                self.stock(self.player,&[(item,amount)]);
                self.act(Cmd::GiveForClock{clock,bonus:0,item,amount});
            }
            let drawings=self.game.world.progress().drawings(TEAM,clock);
            println!("{} {:?}",p.id,drawings);
            let unlock=drawings[usize::from(pick-b'0')];
            self.act(Cmd::KeepDrawing{clock,unlock});
        }
        self.walk(self.yard,500);
        self.work();
        covered.extend(self.game.world.progress().team(TEAM).unwrap().unlocked());
        println!("after {route} {} {}",covered.len(),self.ran.len());
        if reverse{order.reverse();}
        }
        let missing:Vec<_>=c.unlocks.iter().filter(|u|!covered.contains(&c.find_unlock(&u.id).unwrap())).map(|u|&u.id).collect();
        assert!(missing.is_empty(),"{missing:?}");
        assert_eq!(self.ran.len(),c.recipes.len());
    }
}
