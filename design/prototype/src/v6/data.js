import {reactive,computed,ref} from 'vue'
import {INGS,ING as ING0,price} from './food'
export const ING=ING0
export const activities={'Sedentary':1.2,'Light':1.375,'Moderate':1.55,'Active':1.725,'Very active':1.9},goals=['Maintain weight','Lose weight','Gain weight','General health']
// All people, weights and meals are made up. The plan writer is a small rule-based stand-in for the AI.
export const P=(id,name,dob,sex,h,act,goal,allergies,cond,adj,w,o={})=>({id,name,dob,sex,h,act,goal,allergies,cond,adj,log:w,g:null,diet:'No restriction',likes:[],avoid:[],budget:900,...o,get w(){return this.log.length?this.log[this.log.length-1]:''},get age(){return this.dob?Math.floor((new Date(2026,11,26)-new Date(this.dob))/31557600000):null}})
export const weeks=['7 Nov','14 Nov','21 Nov','28 Nov','5 Dec','12 Dec','19 Dec','26 Dec']
export const patients=reactive([
P(1042,'Ayesha Khan','1992-03-14','Female',162,'Light','Lose weight',['Peanuts','Shellfish'],'',-355,[76.4,76.1,75.8,75.9,75.2,74.9,74.5,74],{g:[180,100,53],likes:['Daal','Chicken'],avoid:['Beef']}),
P(1021,'Omar Farooq','1974-09-11','Male',178,'Sedentary','Lose weight',['Eggs'],'High blood pressure',-300,[90.6,90.1,89.7,89.8,89,88.7,88.3,88],{g:[179,134,60],likes:['Chicken'],news:'Omar reported an egg allergy yesterday'}),
P(1036,'Hamza Sheikh','1996-11-02','Male',181,'Active','Gain weight',[],'',250,[71.2,71.4,71.5,71.9,72,72.3,72.6,73],{g:[410,165,94]}),
P(1038,'Bilal Ahmed','1985-07-02','Male',175,'Moderate','Gain weight',[],'',null,[66.9,67,67.2,67.1,67.5,67.6,67.9,68]),
P(1045,'Sana Tariq','1999-01-21','',158,'Active','General health',['Milk'],'',null,[55.2,55.1,55.3,55,55.1,54.9,55,55]),
P(1033,'Maryam Iqbal','1988-05-30','Female',166,'Moderate','Maintain weight',['Wheat'],'',0,[61.3,61.2,61.4,61.1,61,61.2,61.1,61],{likes:['Fish','Chickpeas'],avoid:['Beef'],budget:1100,g:[251,100,67]}),
P(1031,'Farah Siddiqui','1979-06-18','Female',160,'Sedentary','Maintain weight',['Milk','Eggs','Wheat'],'Type 2 diabetes',0,[66.2,66.1,66.3,66,66.1,65.9,66,66],{g:[1,1,1],diet:'Vegetarian',budget:600}),
P(1030,'Usman Ghani','1990-10-09','Male',170,'Light','Lose weight',['Peanuts'],'',null,[82],{self:true}),
P(1047,'Zain Malik','','','','','',null,'',null,[])])
export const byId=id=>patients.find(p=>p.id===+id)
export const initials=n=>n.split(' ').map(x=>x[0]).slice(0,2).join(''),first=p=>p.name.split(' ')[0],fmt=n=>Math.round(n).toLocaleString('en-US')
export const D=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],Full=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],dates=['28 Dec','29 Dec','30 Dec','31 Dec','1 Jan','2 Jan','3 Jan'],slots=['Breakfast','Lunch','Snack','Dinner']
export function energy(p){if(!p.sex||!p.w||!p.h||!p.age||!p.act)return null;const r=10*p.w+6.25*p.h-5*p.age+(p.sex==='Male'?5:-161),f=activities[p.act];return{rest:Math.round(r),f,maint:Math.floor(r*f+.5)}}
export const target=p=>{const e=energy(p);return e&&p.adj!==null?e.maint+p.adj:null}
// allergens the checker knows, matched on ingredients in the meal name
const K={Peanuts:/peanut/i,'Tree nuts':/almond|walnut/i,Milk:/yogurt|milk|cheese|raita/i,Eggs:/egg|omelette/i,Wheat:/roti|paratha|wrap|dalia|wheat/i,Fish:/fish|rohu/i,Shellfish:/prawn/i,Sesame:/hummus/i}
export const known=Object.keys(K);const norm=a=>known.find(k=>k.toLowerCase().replace(/s$/,'')===a.toLowerCase().replace(/s$/,''))
export const unknown=p=>(p.allergies||[]).filter(a=>!norm(a))
const words=m=>m.n+' '+(m.ing||[]).map(x=>x[0]).join(' ')
export const clash=(m,p)=>(p.allergies||[]).filter(a=>norm(a)&&K[norm(a)].test(words(m)))
export const L=[
[['Vegetable omelette, 1 roti',390,'2 eggs, 1 roti'],['Oats with banana and milk',360,'50 g oats, 1 cup milk'],['Besan chilla, mint yogurt',380,'2 small chilla'],['Egg bhurji, 1 roti',400,'2 eggs, 1 roti'],['Dalia with milk and dates',370,'1 cup dalia, 2 dates'],['Poha with peas and potato',375,'1½ cups'],['Aloo paratha, yogurt',430,'1 paratha, ½ cup yogurt'],['Besan chilla, tomato chutney',385,'2 small chilla'],['Fruit bowl with almonds',365,'1½ cups fruit, 20 g almonds']],
[['Daal masoor, rice, salad',480,'1 cup daal, ¾ cup rice'],['Chicken wrap, cucumber salad',500,'1 wrap'],['Palak chicken, 1 roti',520,'1 cup, 1 roti'],['Chana masala, yogurt',455,'1½ cups chana'],['Fish curry, rice',515,'120 g fish, ¾ cup rice'],['Chicken pulao, raita',545,'1¼ cups pulao'],['Grilled chicken salad',450,'150 g chicken'],['Chicken biryani, kachumber',510,'1¼ cups biryani'],['Aloo gosht, rice',505,'1 cup curry, ¾ cup rice']],
[['Guava and plain yogurt',160,'1 guava, ½ cup yogurt'],['Boiled egg, orange',155,'1 egg, 1 orange'],['Roasted chana and peanut mix',150,'30 g'],['Pear and cheese',165,'1 pear, 25 g cheese'],['Carrot sticks, hummus',145,'1 cup, 3 tbsp'],['Fruit chaat',155,'1 cup'],['Apple slices, milk',170,'1 apple, ½ cup milk'],['Roasted chana, plain',145,'35 g'],['Banana and dates',160,'1 small banana, 2 dates']],
[['Grilled chicken, 1 roti, raita',560,'150 g chicken, 1 roti'],['Lobia salan, brown rice',570,'1 cup lobia, ¾ cup rice'],['Baked rohu, vegetables',545,'150 g fish, 1½ cups vegetables'],['Beef and vegetable stew, 1 roti',580,'1½ cups stew, 1 roti'],['Moong daal, 1 roti, salad',560,'1¼ cups daal, 1 roti'],['Aloo palak, 1 roti, yogurt',500,'1½ cups aloo palak, 1 roti'],['Daal chawal, kachumber',555,'1 cup daal, ¾ cup rice'],['Grilled chicken, vegetable rice',560,'150 g chicken, ¾ cup rice'],['Beef stew, rice',575,'1½ cups stew, ¾ cup rice']]]
const M=[[[20,45],[15,22],[20,27],[22,48],[14,18],[9,25],[11,36],[19,27],[10,35]],[[18,14],[28,30],[32,34],[19,20],[27,25],[23,27],[44,36],[23,28],[24,33]],[[13,18],[19,30],[21,42],[15,43],[14,42],[5,5],[10,16],[22,18],[4,3]],[[36,27],[17,14],[34,27],[31,32],[20,13],[13,28],[17,13],[34,24],[30,29]]]
const I=[['omelette','oats','chilla','bhurji','dalia','poha','aloop','chilla','fruitbowl'],['masoor','wrap','palak','chaat','fishcurry','pulao','salad','biryani','gosht'],['guava','egg','chanapeanut','pear','hummus','fruitchaat','apple','rchana','banana'],['tikka','lobia','fish','stew','moong','tinda','chawal','crice','stew']]
L.forEach((l,s)=>l.forEach((m,i)=>m.push(M[s][i],I[s][i],INGS[s][i])))
const size=(m,f)=>{const s=Math.round(f*20)/20,k=Math.round(m[1]*s/5)*5,[p,t]=m[3];return{n:m[0],img:m[4],f:s,ing:m[5].map(([n,q])=>[n,q*s]),cost:Math.round(price(m[5])*s),g:[Math.round(k*(100-p-t)/400),Math.round(k*p/400),Math.round(k*t/900)],k,portion:s===1?m[2]:`${s} servings (one is ${m[2]})`}}
const share=[.24,.31,.1,.35],meat=/chicken|beef|fish/i
export const diets=['No restriction','Vegetarian','No beef','No fish']
export const disliked=(m,p)=>(p.avoid||[]).filter(a=>words(m).toLowerCase().includes(a.toLowerCase().replace(/e?s$/,'')))
export const offDiet=(m,p)=>{const w=words(m);return p.diet==='Vegetarian'?meat.test(w):p.diet==='No beef'?/beef/i.test(w):p.diet==='No fish'?/fish|rohu/i.test(w):false}
const fits=(m,p)=>!clash(m,p).length&&!offDiet(m,p)&&!disliked(m,p).length
export const options=(p,s,not=[])=>{const goal=target(p)*share[s];return L[s].filter(m=>!not.includes(m[0])).map(m=>size(m,goal/m[1])).filter(m=>fits(m,p))}
// why a week can't be built: too few dishes for a meal, or the budget is below the cheapest day
export function problems(p,o={}){const {rep=3,days=7,budget=p.budget}=o,out=[];slots.forEach((n,s)=>{const all=L[s].map(m=>size(m,1)),ok=all.filter(m=>fits(m,p)),need=Math.ceil(days/rep);if(ok.length<need)out.push({slot:n,have:ok,need,total:all.length,al:all.filter(m=>clash(m,p).length).length,diet:all.filter(m=>!clash(m,p).length&&offDiet(m,p)).length,avoid:all.filter(m=>!clash(m,p).length&&!offDiet(m,p)&&disliked(m,p).length).length})})
 const low=slots.reduce((a,_,s)=>a+Math.min(...options(p,s).map(m=>m.cost)),0);if(isFinite(low)&&budget&&low>budget)out.push({low});return out}
export function draft(p,off=0,o={}){const {rep=3,budget=0}=o,t=target(p),raw=D.map((_,d)=>L.map((l,s)=>{const m=l[(d+off)%7];return size(m,t*share[s]/m[1])})),used={},fixes=[]
 raw.flat().forEach(m=>{if(fits(m,p))used[m.n]=(used[m.n]||0)+1})
 const days=raw.map((r,d)=>r.map((m,s)=>{if(fits(m,p))return m;const c=clash(m,p),near=[raw[d-1]?.[s].n,raw[d+1]?.[s].n],a=options(p,s).sort((x,y)=>(used[x.n]||0)-(used[y.n]||0)||near.includes(x.n)-near.includes(y.n))[0];if(!a)return m;used[a.n]=(used[a.n]||0)+1;const why=c[0]||(offDiet(m,p)?'diet':'dislike');fixes.push({d,s,why,was:m.n});return{...a,was:m.n,why}}))
 if(budget)days.forEach(r=>{for(let g=0;g<4&&cost(r)>budget;g++){let best;r.forEach((m,s)=>options(p,s).forEach(x=>{const save=m.cost-x.cost;if(save>0&&(used[x.n]||0)<rep&&(!best||save>best.save))best={s,x,save,m}}));if(!best)break;used[best.m.n]--;used[best.x.n]=(used[best.x.n]||0)+1;r[best.s]={...best.x}}})
 return{raw,days,fixes}}
export const cost=d=>d.reduce((a,m)=>a+m.cost,0)
patients.forEach(p=>{const k=target(p);if(p.g&&k)p.g=[Math.round(k*.5/4),Math.round(k*.22/4),Math.round(k*.28/9)]})
export const plans=reactive({});
{const o=byId(1021),old=o.allergies;o.allergies=[];plans[1021]={status:'approved',days:draft(o).days};o.allergies=old;plans[1033]={status:'approved',days:draft(byId(1033),2).days.map(d=>d.map(({was,why,...m})=>m))};plans[1036]={status:'draft',days:draft(byId(1036),4).days}}
export const whyText=m=>m.why==='diet'?'which doesn’t fit the diet':m.why==='dislike'?'which has a disliked food':`which contains ${m.why.toLowerCase()}`
export const total=d=>d.reduce((a,m)=>a+m.k,0)
export const conflicts=p=>plans[p.id]?plans[p.id].days.flatMap((r,d)=>r.flatMap((m,s)=>clash(m,p).map(why=>({d,s,why,m})))):[]
export const steps=['Invited','Profile','Targets','Write plan','Review','Active']
export const stage=p=>p.allergies===null?0:!energy(p)?1:p.adj===null?2:!plans[p.id]?3:plans[p.id].status==='draft'||conflicts(p).length?4:5
export const status=p=>{const n=conflicts(p).length;return n?['Allergy conflict','bad']:[['Invite sent','mute'],['Profile unfinished','warn'],['Needs targets','info'],['Ready to write','info'],['Draft to review','info'],['Plan active','good']][stage(p)]}
export const replaceAll=p=>{const pl=plans[p.id];conflicts(p).forEach(({d,s})=>{const o=options(p,s,[pl.days[d-1]?.[s].n,pl.days[d+1]?.[s].n]);const m=pl.days[d][s];if(o.length)pl.days[d][s]={...o[(d+s)%o.length],was:m.n,why:clash(m,p)[0]}});pl.status='draft'}
export const ui=reactive({route:location.hash.slice(1)||'screens',toast:'',me:1033,pend:null})
addEventListener('hashchange',()=>{ui.route=location.hash.slice(1)||'screens';if(ui.route==='signin')ui.toast='';scrollTo(0,0)})
let t;export const toast=s=>{ui.toast=s;clearTimeout(t);t=setTimeout(()=>ui.toast='',3500)};export const go=r=>{location.hash=r}
export const macros=(p,g=p.g)=>{if(!g)return[];const k=g.map((x,i)=>x*[4,4,9][i]),s=k.reduce((a,b)=>a+b,0)||1;let o=0;return k.map((v,i)=>{const r={i,g:g[i],k:v,f:v/s,o,n:['Carbohydrate','Protein','Fat'][i]};o+=v/s;return r})}

export const dayG=d=>[0,1,2].map(i=>d.reduce((a,m)=>a+m.g[i],0))

const T=[['#F9DCE6','#7E2B50'],['#D5E6F5','#1F527B'],['#FBE6BF','#6F4700'],['#DCE8D2','#3B5A22'],['#E5DFF6','#4C3B86'],['#FADDD3','#7F3820'],['#E1E8E7','#40524F'],['#F2E3C9','#664713']],O={1042:0,1021:1,1036:2,1038:3,1045:4,1033:5,1047:6}
export const tone=p=>{const t=T[O[p.id]??p.id%8];return{background:t[0],color:t[1]}}
export const list3=a=>a.length<2?a.join(''):a.slice(0,-1).join(', ')+' and '+a[a.length-1]
export const next=x=>{const n=conflicts(x);return n.length?[`${n.length} meal${n.length>1?'s contain':' contains'} ${list3([...new Set(n.map(c=>c.why.toLowerCase()))])}`,'bad']:[['Waiting for sign-up',''],['Complete profile','do'],['Set energy target','do'],['Write meal plan','do'],['Review draft plan','do'],['Plan active','ok']][stage(x)]}
export const needs=x=>['bad','do'].includes(next(x)[1])
export const contains=(n,ing=[])=>known.filter(k=>K[k].test(n+' '+ing.map(x=>x[0]).join(' ')))
export const library=L.flatMap((l,s)=>l.map(m=>({...size(m,1),slot:slots[s],has:contains(m[0],m[5])}))).sort((a,b)=>a.n.localeCompare(b.n))
export const C=['var(--carb)','var(--prot)','var(--fat)'],N=['Carbohydrate','Protein','Fat']
export const split=g=>{const k=[g[0]*4,g[1]*4,g[2]*9],t=k[0]+k[1]+k[2];return k.map(x=>x/t*100)}
export const setTarget=(p,a)=>{p.adj=+a;const k=target(p);p.g=[Math.round(k*.5/4),Math.round(k*.22/4),Math.round(k*.28/9)]}
export const invite=(name,email)=>{const p=P(Math.max(...patients.map(x=>x.id))+1,name,'','','','','',null,'',null,[],{email});patients.push(p);return patients[patients.length-1]}

export const resize=(m,f)=>{const b=L.flat().find(x=>x[0]===m.n);return{...m,...size(b,f),was:undefined,why:undefined}}
// saved plan versions, newest first
export const versions=reactive({1033:[{v:3,at:'19 Dec, 16:20',by:'Hina Saleem',st:'Approved',note:'More fish this week, Maryam. Keep the portions as shown.'},{v:2,at:'12 Dec, 11:05',by:'Hina Saleem',st:'Replaced',note:'Changed Tuesday and Friday dinners.'},{v:1,at:'5 Dec, 15:40',by:'Hina Saleem',st:'Replaced',note:''}],1021:[{v:2,at:'22 Dec, 09:50',by:'Hina Saleem',st:'Approved',note:'Go easy on salt this week.'},{v:1,at:'15 Dec, 14:12',by:'Hina Saleem',st:'Replaced',note:''}],1036:[{v:1,at:'Today, 09:15',by:'Hina Saleem',st:'Draft',note:''}]})
Object.entries(versions).forEach(([id,l])=>l.forEach((x,i)=>x.days=i?draft({...byId(id),allergies:id==='1021'?[]:byId(id).allergies},i+3).days:plans[id].days))
export const saveVersion=(p,st,note='')=>{const l=versions[p.id]||(versions[p.id]=[]),days=plans[p.id].days.map(d=>d.map(m=>({...m})));if(l[0]?.st==='Draft')Object.assign(l[0],{st,note,days,at:'Today, 14:20'});else l.unshift({v:(l[0]?.v||0)+1,at:'Today, 14:20',by:'Hina Saleem',st,note,days});if(st==='Approved')l.slice(1).forEach(x=>{if(x.st==='Approved')x.st='Replaced'})}
// activity history, newest first
export const history=reactive([['Hina Saleem','Approved the meal plan for patient 1033','Plan','19 Dec, 16:20'],['Imran Aziz','Approved recipe Lobia salan, brown rice','Recipe','18 Dec, 10:02'],['Imran Aziz','Deactivated the account of Saad Rehman','Account','17 Dec, 12:31'],['Hina Saleem','Changed the energy target for patient 1021','Patient','15 Dec, 14:01'],['Imran Aziz','Imported 412 foods, 9 rows rejected','Food data','12 Dec, 09:20'],['Imran Aziz','Approved dietitian access for Hina Saleem','Account','2 Dec, 10:15']].map(([who,what,kind,at])=>({who,what,kind,at})))
export const act=(who,what,kind)=>history.unshift({who,what,kind,at:'Today, 14:20'})
// recommendation score: energy fit, protein, likes. A stand-in for the trained model.
export const suggest=(p,s,not=[])=>{const goal=target(p)*share[s];return options(p,s,not).map(m=>{const like=(p.likes||[]).find(l=>(m.n+' '+m.ing.map(x=>x[0]).join(' ')).toLowerCase().includes(l.toLowerCase().replace(/s$/,''))),pr=m.g[1]*4/m.k,near=1-Math.min(1,Math.abs(m.k-goal)/goal*5);const sc=Math.round(52+near*18+Math.min(1,pr/.3)*16+(like?12:0));return{...m,sc,like,rs:[like&&`Has ${like.toLowerCase()}, a food ${p.name.split(' ')[0]} likes`,pr>.25&&'High in protein',near>.8&&'Close to the energy target for this meal',m.cost<120&&'Low cost'].filter(Boolean)}}).sort((a,b)=>b.sc-a.sc)}
export const checks=(p,days)=>{const t=target(p),k=days.map(total),off=k.filter(x=>Math.abs(x-t)/t>.05).length,g=[0,1,2].map(i=>days.reduce((a,d)=>a+dayG(d)[i],0)/7),far=g.map((x,i)=>(x-p.g[i])/p.g[i]),cnt={},cf=days.flat().filter(m=>clash(m,p).length).length;days.flat().forEach(m=>cnt[m.n]=(cnt[m.n]||0)+1);const top=Object.entries(cnt).sort((a,b)=>b[1]-a[1])[0],c=days.reduce((a,d)=>a+cost(d),0)/7,un=unknown(p),bad=far.map((x,i)=>Math.abs(x)>.15?`${['Carbohydrate','Protein','Fat'][i]} is ${Math.round(Math.abs(x)*100)}% ${x>0?'over':'under'}`:'').filter(Boolean)
 return[['Allergies',cf?'bad':un.length?'warn':'ok',cf?`${cf} meals are unsafe`:un.length?`Check ${list3(un).toLowerCase()} by hand`:p.allergies.length?`No ${list3(p.allergies).toLowerCase()} in 28 meals`:'No allergies recorded'],['Energy',off?'warn':'ok',off?`${off} days are more than 5% from target`:'Every day is within 5% of target'],['Carbohydrate, protein, fat',bad.length?'warn':'ok',bad.length?list3(bad):'All within 15% of target'],['Variety',top[1]>3?'warn':'ok',top[1]>1?`${top[0]} appears ${top[1]} times`:'No dish repeats'],['Budget',!p.budget?'ok':c>p.budget?'warn':'ok',`About Rs ${fmt(c)} a day${p.budget?` of Rs ${fmt(p.budget)}`:''}`],...(p.cond?[['Condition: '+p.cond,'warn','Recipes have no salt or sugar values yet. Check by hand.']]:[])]}
export const pwErr=(a,b)=>a.length<8||!/[A-Z]/.test(a)||!/[^A-Za-z0-9\s]/.test(a)?'Use 8 or more characters, with a capital letter and a symbol such as ! or #':b!==undefined&&a!==b?'The passwords don’t match':''
export const pwHint='8 or more characters, with a capital letter and a symbol such as ! or #'

export const conditions={'High blood pressure':['Salt under 5 g a day','salt','WHO healthy diet guidance'],'Type 2 diabetes':['Free sugars under 10% of energy','sugar','WHO healthy diet guidance'],'High cholesterol':['Saturated fat under 10% of energy','saturated fat','WHO healthy diet guidance']}
export const conds=p=>(p.cond||'').split(',').map(x=>x.trim()).filter(Boolean)
// food diary for 20 to 26 December. Day 6 is today.
export const past=['Sun 20','Mon 21','Tue 22','Wed 23','Thu 24','Fri 25','Sat 26']
export const lastWeek=reactive({});export const diary=reactive({})
const times=['08:10','13:20','16:45','20:15']
;[[1033,3,['1-2','3-3','5-2','6-2','6-3']],[1021,2,['0-3','2-1','2-2','4-3','6-2','6-3']],[1036,1,['0-2','3-2','6-1','6-2','6-3']]].forEach(([id,off,skip])=>{const p=byId(id),w=draft(p,off).days;lastWeek[id]=w;diary[id]=w.flatMap((r,d)=>r.flatMap((m,s)=>skip.includes(d+'-'+s)?[]:[{d,s,n:m.n,img:m.img,k:m.k,g:m.g,sv:1,time:times[s],plan:true}]))
 if(id===1033)diary[id].push({d:3,s:3,n:'Chicken pulao, raita',img:'pulao',k:760,g:[88,51,22],sv:1.4,time:'21:05',plan:false},{d:5,s:2,n:'Tea with sugar, 2 biscuits',img:'',k:180,g:[28,3,6],sv:1,time:'17:10',plan:false})})
export const eaten=(id,d)=>(diary[id]||[]).filter(e=>e.d===d)
export const sumK=l=>l.reduce((a,e)=>a+e.k,0)
export const groceries=p=>{const t={};plans[p.id].days.flat().filter(m=>!clash(m,p).length).forEach(m=>m.ing.forEach(([n,q])=>t[n]=(t[n]||0)+q));const c={};Object.entries(t).forEach(([n,q])=>{const k=ING[n][0];(c[k]||(c[k]=[])).push([n,ING[n][2]?q:Math.ceil(q)])});return Object.keys(c).sort((a,b)=>order.indexOf(a)-order.indexOf(b)).map(k=>[k,c[k].sort((a,b)=>a[0].localeCompare(b[0]))])}
const order=['Vegetables','Fruit','Protein','Dairy','Grains','Pulses and nuts','Cupboard']
// admin
export const recipes=reactive([...library.map(m=>({...m,st:'Approved',serves:1})),
 {n:'Keema matar, 1 roti',img:'',k:560,g:[45,38,24],portion:'1 cup keema, 1 roti',slot:'Dinner',serves:4,ing:[['Beef',480],['Peas',240],['Onions',160],['Tomatoes',200],['Whole wheat flour',180],['Cooking oil',40]],has:['Wheat'],st:'Waiting',by:'Recipe upload',cost:0},
 {n:'Chicken haleem',img:'',k:430,g:[42,33,14],portion:'1½ cups',slot:'Lunch',serves:6,ing:[['Chicken',600],['Cracked wheat (dalia)',200],['Masoor daal',120],['Haleem masala mix',50],['Cooking oil',50]],has:['Wheat'],st:'Waiting',by:'Recipe upload',cost:0},
 {n:'Vermicelli kheer',img:'',k:260,g:[41,8,7],portion:'1 cup',slot:'Snack',serves:4,ing:[['Milk',900],['Dates',6]],has:['Milk'],st:'Draft',by:'Imran Aziz',cost:0}])
export const noData=r=>r.ing.map(x=>x[0]).filter(n=>n&&!ING[n])
export const allergensIn=(n,ing)=>contains(n,ing)
export const publish=r=>{const s=slots.indexOf(r.slot),i=L[s].findIndex(m=>m[0]===r.n);const e=r.g[0]*4+r.g[1]*4+r.g[2]*9||1,row=[r.n,r.k,r.portion,[r.g[1]*400/e,r.g[2]*900/e],r.img,r.ing.map(([n,q])=>[n,q/(r.serves||1)])];if(i>-1)L[s].splice(i,1);if(r.st==='Approved')L[s].push(row)}
export const people=reactive([{id:'a1',name:'Imran Aziz',email:'imran@example.com',role:'Administrator',on:true,seen:'Today'},{id:'d1',name:'Hina Saleem',email:'hina@example.com',role:'Dietitian',on:true,seen:'Today'},{id:'d2',name:'Kamran Yousaf',email:'kamran@example.com',role:'Dietitian',on:true,seen:'Yesterday'},{id:'d3',name:'Saad Rehman',email:'saad@example.com',role:'Dietitian',on:false,seen:'2 Nov'},
 ...patients.map(p=>({id:p.id,name:p.name,email:p.name.split(' ')[0].toLowerCase()+'@example.com',role:'Patient',on:true,seen:p.allergies?'This week':'Never',diet:p.self?'':'Hina Saleem'}))])
export const applications=reactive([{id:1,name:'Rabia Noor',email:'rabia@example.com',reg:'DEMO-20418',qual:'MS Clinical Nutrition',clinic:'Garden Town Nutrition Clinic, Lahore',at:'Today, 10:42',st:'Waiting'},{id:2,name:'Tariq Mehmood',email:'tariq@example.com',reg:'',qual:'Fitness trainer certificate',clinic:'None given',at:'Yesterday, 18:05',st:'Waiting'}])
export const clinic=reactive({name:'Model Town Diet Clinic',address:'14 Sample Road, Model Town',city:'Lahore',phone:'042 0000 0000',hours:'Monday to Saturday, 10:00 to 18:00'})
export const pro=reactive({name:'Hina Saleem',qual:'BS Human Nutrition and Dietetics',reg:'DEMO-11873',phone:'0300 0000000',about:'Weight management and family nutrition.'})

plans[1033].note=versions[1033][0].note;plans[1021].note=versions[1021][0].note

// patients assigned to the signed-in dietitian
export const own=computed(()=>patients.filter(p=>!p.self))
