use blade::{core::*, data::*, math::*};
fn main(){ let d=Data::load(); let k=Kit{w:d.weapons["sword"].clone(),a:d.armour.sets["none"].clone(),dmg_pct:100,soak_pct:100}; let ks=[k.clone(),k];
 for part in [0usize,1,2,3,5] { for th in [0i64,4500,9000,13500,18000] { let mut out=String::new(); let mut any=0;
  for gp in [6000i64,3000,0,-3000,-5000] { for gy in [-6000i64,-3000,0,3000,6000] {
   let mut a=fighter(&d,0,0,0,0); let mut b=fighter(&d,1,1300,0,18000); let (p,q,_)=capsule(&b,blade(&d,&ks[1],&b).h,part); let g=to_local(&a,lerp(p,q,1,2)); let ay=atan2(g[1],g[0]); let ap=atan2(g[2]-SHOULDER,isqrt(g[0]*g[0]+g[1]*g[1]));
   a.guard=0; a.yaw=(ay+7000*cos(th)/Q)*SUB; a.pitch=(ap+7000*sin(th)/Q)*SUB; b.yaw=gy*SUB; b.pitch=gp*SUB; b.roll=atan2(-gy,gp-d.control.guard_pitch_zero);
   let ia=Input{yaw:ay-6500*cos(th)/Q,pitch:ap-6500*sin(th)/Q,full:true,face:0,..Default::default()}; let ib=Input{yaw:gy,pitch:gp,guard:true,face:18000,..Default::default()};
   let mut s=State{t:0,f:vec![a,b],pend:vec![],ev:vec![]}; let mut r='.'; for _ in 0..45 { s=step(&d,&ks,&s,&[Some(ia),Some(ib)]); for e in &s.ev { match e { Event::Clash{..} if r=='.'||r=='c' => r='B', Event::Touch(h) if h.att==0 && r!='h' => { r=if r=='B' {'x'} else {'h'}; break }, _=>{} } } if r!='.' && r!='B' {break} } if r=='B'||r=='.' {any+=1} out.push(r); } out.push(' '); }
  println!("part {part} from {:>5}: {} covered {any}/25", th/100, out); } } }
