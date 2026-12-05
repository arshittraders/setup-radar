const UNC={skin:'#c89068',hair:'grey',shirt:'#e8e4da',pants:'#5a6a7a',must:1,glasses:1};
const F1={skin:'#b8805a',hair:'bald',shirt:'#6aa0d0',pants:'#4a4a5a',must:1};
const F2={skin:'#d0a07a',hair:'grey',shirt:'#e0a050',pants:'#6a5a4a'};
function park(t,morning=1){bg(morning?'#bfe4f6':'#cfe8f0','#fff1d6');x.fillStyle='#ffd27a';x.beginPath();x.arc(820,620,80,0,7);x.fill();glow(820,620,260,'255,220,120',.5);
 x.fillStyle='#8ac46a';x.fillRect(0,1500,W,420);x.fillStyle='#e8d8b0';x.beginPath();x.moveTo(0,1700);x.quadraticCurveTo(540,1560,1080,1640);x.lineTo(1080,1760);x.quadraticCurveTo(540,1680,0,1820);x.fill();
 for(let k=0;k<4;k++){const tx=80+k*300;x.fillStyle='#6a4a2a';x.fillRect(tx-14,1280,28,230);x.fillStyle=k%2?'#4a9a3e':'#3e8a34';x.beginPath();x.arc(tx,1240,110,0,7);x.arc(tx-60,1290,70,0,7);x.arc(tx+60,1290,70,0,7);x.fill()}}
function bench(cx,by){x.fillStyle='#8a5a34';x.fillRect(cx-200,by-110,400,24);x.fillRect(cx-200,by-190,400,20);x.fillRect(cx-180,by-90,20,90);x.fillRect(cx+160,by-90,20,90)}
function gate(cx,by){x.fillStyle='#5a5a62';x.fillRect(cx-260,by-520,40,520);x.fillRect(cx+220,by-520,40,520);x.strokeStyle='#5a5a62';x.lineWidth=10;x.beginPath();x.arc(cx,by-520,240,Math.PI,0);x.stroke();T('पार्क 🌳',cx,by-640,60,'#3a4a3a',1)}
function docIcon(cx,cy,a){if(a<=0)return;x.save();x.globalAlpha=a;x.fillStyle='#fff';x.beginPath();x.arc(cx,cy,130,0,7);x.fill();x.strokeStyle='#4a9ad0';x.lineWidth=10;x.stroke();x.font='130px BD';x.textAlign='center';x.textBaseline='middle';x.fillText('🩺',cx,cy+6);x.restore()}
const SC=[
 (u,d,t)=>{park(t);const sh=-140+220*eo(cl(u/d));const w=t*5;person(300+sh,1740,1.05,F1,{walk:w+1,smile:1,t});person(520+sh,1720,1.1,UNC,{walk:w,smile:1,t});person(740+sh,1740,1.05,F2,{walk:w+2,smile:1,t});
  T('😄',560+sh,1180,80,'#000',pr(u,1.2,.3));T('रोज़ सुबह की सैर 🚶',540,330,92,'#1d5a2e',pr(u,.2,.4));T('5 किलोमीटर • दोस्तों के ठहाके',540,450,62,'#c8701a',pr(u,1.2,.4))},
 (u,d,t)=>{park(t);gate(620,1640);const p=eo(pr(u,0,1.2));person(380+150*p,1720,1.3,UNC,{walk:p<1?t*4:0,lean:p>=1?.08:0,armL:p>=1?.5:undefined,armLb:p>=1?-.9:undefined,smile:-1,t});pulse(560,1580,t,pr(u,1.2,.4),55);
  T('पर अब…',540,330,92,'#1d5a2e',pr(u,.2,.4));T('घुटने कहते हैं — बस!',540,450,72,'#b5341a',pr(u,1.4,.4))},
 (u,d,t)=>{park(t);bench(650,1660);person(560,1660,1.0,F1,{sit:1,armR:-2.4+.3*Math.sin(t*6),armRb:-.3,smile:1,t});person(760,1660,1.0,F2,{sit:1,smile:1,t});person(220,1760,1.2,UNC,{smile:u>d*.6?.3:-.6,head:.05,t});
  bubble('शर्मा जी, आज भी नहीं? 🙂',650,1050,54,pr(u,.4,.4),1);T('दोस्त बुलाते हैं…',540,330,92,'#1d5a2e',pr(u,.2,.4))},
 (u,d,t)=>{bg('#f2faee','#dcefd0');for(let k=0;k<12;k++){const a=k/12*6.283+t*.3;leaf(540+Math.cos(a)*330,1050+Math.sin(a)*330,1,a+1.57,k%2?'#5aa84a':'#3e8a34')}docIcon(380,1050,pr(u,.3,.4));T('+',540,1050,120,'#1d5a2e',pr(u,.9,.3));T('🌿',700,1060,170,'#000',pr(u,1.3,.4));
  T('डॉक्टर की सलाह',540,330,90,'#1d5a2e',pr(u,.2,.4));T('और आयुर्वेद का सहारा',540,450,70,'#2e7a3e',pr(u,1.2,.4))},
 (u,d,t)=>{bg('#fffaf0','#f6e2bc');rays(540,1000,t,'255,210,120',.1);glow(540,1000,600,'255,220,150',.6);card('joint',330,880,400,pr(u,.2,.5),-.04);card('carti',780,1120,300,pr(u,1.6,.5),.05);
  T('जॉइंट एंड नी केयर',540,330,84,'#1d5a2e',pr(u,.3,.4));T('+ कार्टी-शील्ड',540,445,76,'#c8701a',pr(u,1.6,.4));pill('जोड़ों की सेहत और लचीलेपन में सहायक',540,1560,48,'#1d5a2e','#fff',pr(u,2.4,.4))},
 (u,d,t)=>{park(t);const sh=-100+200*eo(cl(u/d)),w=t*5;person(300+sh,1740,1.05,F1,{walk:w+1,smile:1,t});person(520+sh,1720,1.1,UNC,{walk:w,smile:1,armR:-2.6,armRb:-.3,t});person(740+sh,1740,1.05,F2,{walk:w+2,smile:1,t});logo(540,700,140,pr(u,.2,.5));
  T('फिर से सुबह की सैर 😄',540,330,84,'#1d5a2e',pr(u,.2,.4));T('जोड़ों में भरे ज़िंग!',540,940,88,'#c8701a',pr(u,1.4,.4));pill('🔔 Follow करें',540,1060,56,'#1d5a2e','#fff',pr(u,2,.4))}
];
