"""Puts Satisfactory 1.0 into our data format, so that the content checker can estimate a game whose real length is known.
Usage: yardstick.py <data1.0.json of github.com/greeny/SatisfactoryTools> <new output folder, will be replaced>
Reference only. None of it goes into our game."""
import json,re,pathlib,sys

d=json.load(open(sys.argv[1]));I=d['items'];B=d['buildings'];R=d['recipes']
sid=lambda s:'x'+re.sub('[^a-z0-9]+','_',s.lower()).strip('_')[:44].strip('_')
liq=lambda i:bool(I[i]['liquid']); q=lambda p:max(1,round(p['amount']*(10 if liq(p['item']) else 1)))
P={1:{'Smart Plating':50},2:{'Smart Plating':1000,'Versatile Framework':1000,'Automated Wiring':100},3:{'Versatile Framework':2500,'Modular Engine':500,'Adaptive Control Unit':100},4:{'Assembly Director System':500,'Magnetic Field Generator':500,'Thermal Propulsion Rocket':250,'Nuclear Pasta':100},5:{'Nuclear Pasta':1000,'Biochemical Sculptor':1000,'AI Expansion Server':256,'Ballistic Warp Drive':200}}
byname={v['name']:k for k,v in I.items()}
stage=lambda t:1 if t<=2 else 2 if t<=4 else 3 if t<=6 else 4 if t<=8 else 5
recs={k:r for k,r in R.items() if r['inMachine'] and not r['alternate'] and r['ingredients'] and B[r['producedIn'][0]]['name']!='Packager' and not(B[r['producedIn'][0]]['name']=='Converter' and r['products'][0]['item'] in d['resources'])}
cost={}
for r in R.values():
    if r['forBuilding']:
        for p in r['products']: cost.setdefault(p['item'],[(c['item'],c['amount']) for c in r['ingredients']])
made={p['item'] for r in recs.values() for p in r['products']}
use={p['item'] for r in recs.values() for p in r['ingredients']}
raws=sorted(i for i in use if i in d['resources'] or i not in made)
ms=sorted([s for s in d['schematics'].values() if s['type'] in('EST_Milestone','EST_Tutorial') and s['name']],key=lambda s:(s['tier'],s['name']))
# stage of a recipe: walk the game in milestone order, take the first milestone giving it, else the first stage in which its inputs exist
first={}
for s in ms:
    for r in s['unlock']['recipes']:
        if r in recs: first.setdefault(r,stage(s['tier']))
need={}  # by need: first stage whose goals ask for the item
goals=[]
for n in P:
    for s in ms:
        if stage(s['tier'])==n: goals.append((s['tier'],s['className'],n,{c['item']:c['amount'] for c in s['cost']}))
for n in P:
    todo=[i for g in goals if g[2]==n for i in g[3]]+[byname[x] for x in P[n]]
    while todo:
        i=todo.pop()
        if i in need: continue
        need[i]=n
        for k,r in recs.items():
            if any(p['item']==i for p in r['products']) and (n>=first.get(k,1)): todo+=[p['item'] for p in r['ingredients']]
rst={k:max(1,min(need.get(p['item'],5) for p in r['products'])) for k,r in recs.items()}
ist={i:min([rst[k] for k,r in recs.items() if any(p['item']==i for p in r['products']+r['ingredients'])] or [1]) for i in made|use}
O=pathlib.Path(sys.argv[2])
import shutil;shutil.rmtree(O,ignore_errors=True)
S=lambda n:f'x{n}'
def put(k,l): (O/k).mkdir(parents=True);(O/k/'a.json').write_text(json.dumps(l))
O.mkdir();(O/'format.json').write_text('{"format":1}')
its=made|use
allcost={i for g in goals for i in g[3]}|{byname[x] for p in P.values() for x in p}
its|=allcost
put('items',[dict(id=sid(i),name=i,form='liquid' if liq(i) else 'solid',stage=S(ist.get(i,1)),category='c',**({'color':'#3f7fa6'} if liq(i) else {'stack':100}),**({'raw':True} if i in raws else {}),**({} if liq(i) else {'disposable':True})) for i in sorted(its)])
mach={}
src=(pathlib.Path(__file__).resolve().parents[1]/"source/build.py").read_text();exec(src[src.index("def ports("):src.index("machines = []")])
used={r['producedIn'][0] for r in recs.values()}
def bc(b,st): return [dict(item=sid(i),amount=int(a)) for i,a in cost.get(b,[]) if i in made and ist.get(i,9)<st] or [dict(item=sid(byname['Iron Plate']),amount=5)]
M=[]
for b in sorted(used):
    st=min(rst[k] for k,r in recs.items() if r['producedIn'][0]==b)
    M.append(dict(id=sid(b),name=b,stage=S(st),kind='crafter',size_cm=[1000,1000,1000],ports=ports((1000,1000,1000),4,4,3,3,"in"),power_w=1000,build_cost=bc(b,st)))
resr=[]
for i in raws:
    st=ist[i]; resr.append(dict(id='r'+sid(i),name=i,item=sid(i),basic=True,purity_pct=[100]))
    M.append(dict(id='m'+sid(i)[:40],name=i,stage=S(st),kind='extractor',size_cm=[900,900,900],ports=ports((900,900,900),0,0,0 if liq(i) else 1,1 if liq(i) else 0,None),extracts=['r'+sid(i)],extract_per_min=1200 if liq(i) else 60,build_cost=[dict(item=sid(byname['Iron Plate']),amount=20)]))
M.append(dict(id='gen',name='gen',stage=S(1),kind='generator',source='wind',generates_w=10**9,size_cm=[900,900,900],ports=ports((900,900,900),0,0,0,0,'out'),build_cost=[dict(item=sid(byname['Iron Plate']),amount=20)]))
put('machines',M);put('resources',resr);put('transports',[]);put('balance',[])
put('regions',[dict(id='all',name='All',special=resr[0]['id'],resources=[dict(resource=r['id'],share_pct=100) for r in resr])])
hand={'Iron Plate','Iron Rod','Iron Ingot','Wire','Cable','Concrete','Copper Ingot','Screw'}
put('recipes',[dict(id=sid(k),name=k,stage=S(rst[k]),machines=[sid(r['producedIn'][0])],duration_ms=max(50,round(r['time']*20)*50),inputs=[dict(item=sid(p['item']),amount=q(p)) for p in r['ingredients']],outputs=[dict(item=sid(p['item']),amount=q(p),**({'by_product':True} if n else {})) for n,p in enumerate(r['products'])],**({'by_hand':True} if all(I[p['item']]['name'] in hand for p in r['products']) else {})) for k,r in recs.items()])
hrs={1:8,2:12,3:18,4:27,5:25}
put('stages',[dict(id=S(n),name=S(n),order=n,planned_hours=hrs[n],delivery=[dict(item=sid(byname[x]),amount=a) for x,a in P[n].items()]) for n in P])
U=[];prev=None
for n in P:
    U.append(dict(id=f'open_{n}',name='o',stage=S(n),how='start' if n==1 else 'milestone',gives={k:v for k,v in dict(recipes=[sid(k) for k in recs if rst[k]==n],machines=[m['id'] for m in M if m['stage']==S(n)]).items() if v},**({} if n==1 else dict(order=1,cost=[]))))
    if n>1: U[-1].pop('cost')
    o=1
    for g in goals:
        if g[2]==n: o+=1;U.append(dict(id='u'+sid(g[1]),name=g[1],stage=S(n),how='milestone',order=o,cost=[dict(item=sid(i),amount=int(a)) for i,a in g[3].items()],gives={}))
put('unlocks',U)
