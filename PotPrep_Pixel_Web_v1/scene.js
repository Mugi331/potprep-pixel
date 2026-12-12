/** PotPrep pixel canvas. All business events come from the archived/fresh simulator.
 * Canvas provides a visualisation; it never invents a guest arrival or service.
 */
const ASSET='/static/assets/';
const SKINS=['boy1','boy2','boy3','girl1','girl2','girl3'];
const W=1280,H=720;
function clock(minute){const n=600+Math.floor(minute);return `${String(Math.floor(n/60)).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`;}
function clamp(n,min,max){return Math.min(max,Math.max(min,n));}
function lerp(a,b,t){return a+(b-a)*t;}
function rounded(ctx,x,y,w,h,r,color){ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fill();}
function seatPosition(index){
  const row=Math.floor(index/10); // 0 is closest to the entrance
  const fillOrder=[4,5,3,6,2,7,1,8,0,9];
  const col=fillOrder[index%10]; // nearest-to-door seats receive the earliest IDs
  const x=col<5 ? 104+col*114 : 720+(col-5)*114;
  const y=528-row*100;
  return {x,y,row,col,tableId:index+1};
}
const SEATS=Array.from({length:50},(_,i)=>seatPosition(i));
function isActive(c,t){return c.arrival<=t && (c.exit===null || c.exit>t);}

export class RestaurantScene {
  constructor(canvas,onClick){
    this.canvas=canvas;this.ctx=canvas.getContext('2d');
    this.onClick=onClick;this.day=null;this.people=[];this.time=-30;this.selectedId=null;
    this.images={};this.ready=false;this.hitboxes=[];
    const urls={table:'props/table.webp',hotpot:'props/hotpot.webp',...Object.fromEntries(SKINS.map(s=>[s,'characters/'+s+'_sprite.webp']))};
    for(const [key,file] of Object.entries(urls)){
      const image=new Image();image.src=ASSET+file;
      image.onload=()=>{this.images[key]=image;this.draw();};
      image.onerror=()=>{console.warn('Missing visual asset:',file);this.images[key]=null;this.draw();};
    }
    canvas.addEventListener('click',e=>{
      if(!this.day)return;
      const r=canvas.getBoundingClientRect(),mx=(e.clientX-r.left)*W/r.width,my=(e.clientY-r.top)*H/r.height;
      const hit=[...this.hitboxes].reverse().find(b=>mx>=b.x-24&&mx<=b.x+24&&my>=b.y-30&&my<=b.y+30);
      if(hit){this.selectedId=hit.person.id;this.onClick?.(hit.person);this.draw();}
    });
    canvas.addEventListener('mousemove',e=>{
      const r=canvas.getBoundingClientRect(),x=(e.clientX-r.left)*W/r.width,y=(e.clientY-r.top)*H/r.height;
      canvas.style.cursor=this.hitboxes.some(b=>Math.abs(x-b.x)<24&&Math.abs(y-b.y)<30)?'pointer':'default';
    });
    this.draw();
  }
  setDay(day){
    this.day=day;this.time=-30;this.selectedId=null;this.people=[];
    const occupied=new Map();
    const events=[...(day?.events||[])].sort((a,b)=>a.minute-b.minute);
    const idToPerson=new Map();
    for(const ev of events){
      const id=Number(ev.customer_id);
      if(ev.event==='admitted'){
        const free=SEATS.find((_,i)=>!occupied.has(i));
        if(!free){console.warn('Seating overflow in archived data',ev);continue;}
        const i=free.tableId-1;
        let skinHash=Math.imul((id ^ Math.imul(Number(day.seed||0),7919)),0x9e3779b1);
        skinHash=(skinHash ^ (skinHash>>>16))>>>0;
        const skin=SKINS[skinHash%SKINS.length];
        const person={id,name:`cust${id}`,seat:i,skin,arrival:Number(ev.minute),patience:Number(ev.patience)||25,served:null,waitAtService:null,exit:null,exitType:null};
        occupied.set(i,id);idToPerson.set(id,person);this.people.push(person);
      }else if(ev.event==='served'){
        const p=idToPerson.get(id);if(p){p.served=Number(ev.minute);p.waitAtService=Number(ev.wait_minutes)||0;}
      }else if(ev.event==='finished_dining'||ev.event==='ingredient_abandoned'||ev.event==='unfulfilled_at_close'){
        const p=idToPerson.get(id);if(p){p.exit=Number(ev.minute);p.exitType=ev.event;occupied.delete(p.seat);}
      }
    }
    this.people.sort((a,b)=>a.seat-b.seat);this.draw();
  }
  setMinute(minute){this.time=clamp(Number.isFinite(Number(minute))?Number(minute):-30,-30,720);this.draw();}
  select(id){this.selectedId=id;this.draw();}
  status(p,t=this.time){
    if(t<p.arrival)return 'Not arrived';
    if(p.exit!==null && t>=p.exit)return p.exitType==='ingredient_abandoned'?'Abandoned':'Finished';
    if(p.served!==null && t>=p.served)return 'Dining · served';
    return 'Waiting · unserved';
  }
  getPerson(id){return this.people.find(p=>p.id===id)||null;}
  patienceFraction(p,t=this.time){
    const waited=(p.served!==null && p.served<=t)?p.waitAtService:Math.max(0,t-p.arrival);
    return clamp((p.patience-waited)/p.patience,0,1);
  }
  _route(p,progress,reverse=false){
    const at=SEATS[p.seat],start={x:638,y:655};
    const target={x:at.x,y:at.y+43};
    let t=clamp(progress,0,1);if(reverse)t=1-t;
    if(t<.67)return{x:start.x,y:lerp(start.y,target.y,t/.67)};
    return{x:lerp(start.x,target.x,(t-.67)/.33),y:target.y};
  }
  draw(){
    const c=this.ctx;
    c.clearRect(0,0,W,H);
    c.fillStyle='#6C4431';c.fillRect(0,0,W,H);
    // Cream plaster accent along the upper wall; restrained, softly textured wood floor.
    c.fillStyle='#B58662';c.fillRect(12,12,1256,694);
    c.fillStyle='#CDA47A';c.fillRect(25,21,1230,665);
    c.fillStyle='#865D46';c.fillRect(25,82,1230,604);
    c.fillStyle='#AA7957';c.fillRect(34,92,1212,582);
    for(let y=98;y<675;y+=22){
      c.fillStyle=y%44<22?'#B48764':'#B18360';c.fillRect(34,y,1212,20);
      c.fillStyle='#7E533F';c.globalAlpha=.11;c.fillRect(34,y+19,1212,2);c.globalAlpha=1;
      const shift=(Math.floor(y/22)%2)*49;
      for(let x=34-shift;x<1246;x+=98){c.fillStyle='rgba(100,60,43,.13)';c.fillRect(x,y,1,20);}
    }
    // Bottom door and a central unobstructed aisle between the two five-column banks.
    rounded(c,618,90,43,572,8,'rgba(239,202,162,.11)');
    rounded(c,589,651,102,69,6,'#503225');
    rounded(c,599,654,82,66,4,'#D4AB7E');
    rounded(c,605,660,70,60,3,'#6B4230');
    c.fillStyle='#EDC188';c.fillRect(638,660,4,60);
    c.fillStyle='#DDA774';c.beginPath();c.arc(649,697,4,0,Math.PI*2);c.fill();
    // Top room sign.
    rounded(c,432,34,416,44,8,'#654332');
    c.fillStyle='#FFE6B4';c.textAlign='center';c.font='bold 20px ui-rounded, system-ui';c.fillText('✿  THE LITTLE HOTPOT SHOP  ✿',640,62);
    // Tables are never sprite-generated; only recorded occupancy determines people/hotpots.
    for(const seat of SEATS){
      const {x,y,tableId}=seat;
      c.fillStyle='rgba(56,29,19,.25)';c.beginPath();c.ellipse(x,y+28,37,10,0,0,Math.PI*2);c.fill();
      const img=this.images.table;
      if(img)c.drawImage(img,x-38,y-40,76,77);
      else{rounded(c,x-32,y-29,64,62,9,'#F3D8AA');c.strokeStyle='#8B5B43';c.strokeRect(x-30,y-27,60,58);}
      c.fillStyle='rgba(84,46,30,.7)';c.font='bold 11px monospace';c.textAlign='center';c.fillText(String(tableId).padStart(2,'0'),x,y-28);
    }
    this.hitboxes=[];
    if(this.day){
      const visible=this.people.filter(p=>isActive(p,this.time));
      // Hotpot is an indicator of actual SERVED state, not random table decoration.
      for(const p of visible){
        if(p.served!==null && this.time>=p.served){
          const {x,y}=SEATS[p.seat],img=this.images.hotpot;
          if(img)c.drawImage(img,x-23,y-27,46,37); // 0.6 × 76px table width
          else{c.fillStyle='#AB6342';c.beginPath();c.arc(x,y-5,18,0,2*Math.PI);c.fill();}
        }
      }
      for(const p of visible){
        const age=this.time-p.arrival;
        const animation=clamp(age/2.2,0,1);
        const pos=this._route(p,animation);
        this._drawPerson(c,p,pos.x,pos.y,this.time);
      }
      // Tiny exit animation after abandonment or finishing dining.
      for(const p of this.people.filter(p=>p.exit!==null && this.time>=p.exit && this.time-p.exit<1.5)){
        const pos=this._route(p,(this.time-p.exit)/1.5,true);
        this._drawPerson(c,p,pos.x,pos.y,this.time,true);
      }
    }
    // UI indicators above the scene, still inside the painted restaurant.
    rounded(c,43,35,231,36,8,'rgba(67,39,26,.72)');
    c.font='bold 15px ui-rounded, sans-serif';c.textAlign='left';c.fillStyle='#FFF3E0';
    c.fillText(`${clock(this.time)}  ·  ${this.time<0?'Prep time':this.time>=660?'Last orders closed':'Guests welcome'}`,58,59);
  }
  _drawPerson(c,p,x,y,t,exiting=false){
    // x,y is the character centre just below its assigned table; no overlapping rows.
    const image=this.images[p.skin];
    const selected=this.selectedId===p.id;
    const bounce=this.time<0?0:Math.sin((t-p.arrival)*2.2+p.id)*.8;
    const cy=y+bounce;
    if(selected){c.fillStyle='rgba(255,240,176,.7)';c.beginPath();c.ellipse(x,cy+26,28,7,0,0,2*Math.PI);c.fill();}
    if(image)c.drawImage(image,x-20,cy-29,40,50);
    else{rounded(c,x-15,cy-20,30,39,5,'#FFEBD7');rounded(c,x-18,cy-29,36,18,7,'#483B34');}
    const waiting=!exiting && (p.served===null || t<p.served);
    if(waiting){
      const waited=t-p.arrival,frac=this.patienceFraction(p,t);
      const emoji=waited<=5?'😋':frac>=.50?'😐':'☹️';
      c.font='21px sans-serif';c.textAlign='left';c.fillText(emoji,x+13,cy-22);
      rounded(c,x-20,cy+24,40,6,2,'#61402F');
      rounded(c,x-19,cy+25,38*frac,4,2,frac>.5?'#9BBF77':frac>.25?'#EBC068':'#ED8D87');
    }else if(exiting && p.exitType==='ingredient_abandoned'){
      c.font='21px sans-serif';c.fillText('😡',x+13,cy-22);
    }
    if(!exiting)this.hitboxes.push({x,y:cy,person:p});
  }
}
