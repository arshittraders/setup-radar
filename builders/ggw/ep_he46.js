// Chhatrapati Shivaji Maharaj Terminus (formerly Victoria Terminus), Mumbai; designed by British architect Frederick William Stevens; built 1878–1888 (~10 years); Victorian Gothic Revival blended with traditional Indian architecture; central dome topped by a statue of a woman holding a torch, symbolising "Progress"; UNESCO World Heritage Site 2004; one of the busiest stations in India (lakhs of passengers daily)
const ST='#c9a77a',ST2='#a8845a',RF='#6a5a4a';
function csmt(cx,by,s,p=1,glow=0,t=0){x.save();x.translate(cx,by);x.scale(s,s);const show=cl(p);
 // wings
 [-1,1].forEach(sd=>{x.fillStyle=ST;x.fillRect(sd>0?140:-560,-320,420,320);x.fillStyle=ST2;for(let r=0;r<3;r++)for(let k=0;k<6;k++){const wx=(sd>0?170:-530)+k*65,wy=-290+r*95;x.beginPath();x.moveTo(wx,wy+70);x.lineTo(wx,wy+20);x.quadraticCurveTo(wx+20,wy-6,wx+40,wy+20);x.lineTo(wx+40,wy+70);x.fill()}
  x.fillStyle=RF;x.beginPath();x.moveTo(sd>0?130:-570,-320);x.lineTo(sd>0?350:-350,-400);x.lineTo(sd>0?570:-130,-320);x.fill();
  x.fillStyle=ST2;x.fillRect(sd>0?540:-580,-470,40,470);x.fillStyle=RF;x.beginPath();x.moveTo(sd>0?530:-590,-470);x.lineTo(sd>0?560:-560,-540);x.lineTo(sd>0?590:-530,-470);x.fill()});
 // centre block
 x.fillStyle='#d8b88a';x.fillRect(-150,-520,300,520);x.fillStyle='#5a4030';x.beginPath();x.moveTo(-70,0);x.lineTo(-70,-150);x.quadraticCurveTo(0,-220,70,-150);x.lineTo(70,0);x.fill();
 x.fillStyle='#e8d0a0';x.beginPath();x.arc(0,-330,70,0,7);x.fill();x.strokeStyle=ST2;x.lineWidth=8;for(let k=0;k<8;k++){x.beginPath();x.moveTo(0,-330);x.lineTo(Math.cos(k*.785)*70,-330+Math.sin(k*.785)*70);x.stroke()}
 // dome rises with p
 const dy=(1-show)*260;x.save();x.beginPath();x.rect(-400,-1400,800,880);x.clip();x.translate(0,dy);
 x.fillStyle=ST2;x.fillRect(-120,-600,240,80);x.fillStyle='#7a8a6a';x.beginPath();x.moveTo(-120,-600);x.quadraticCurveTo(-120,-800,0,-840);x.quadraticCurveTo(120,-800,120,-600);x.fill();
 x.strokeStyle='#5a6a4a';x.lineWidth=6;for(let k=-2;k<=2;k++){x.beginPath();x.moveTo(k*45,-600);x.quadraticCurveTo(k*30,-780,0,-840);x.stroke()}
 // statue of Progress
 x.fillStyle='#e8e0d0';x.fillRect(-14,-930,28,90);x.beginPath();x.arc(0,-945,16,0,7);x.fill();x.save();x.translate(10,-920);x.rotate(-1.2);x.fillRect(0,-5,60,10);x.restore();
 const tx=10+Math.cos(-1.2)*60,ty=-920+Math.sin(-1.2)*60;x.fillStyle='#8a6a3a';x.fillRect(tx-5,ty-30,10,34);
 if(glow>0){const g=x.createRadialGradient(tx,ty-40,0,tx,ty-40,160);g.addColorStop(0,`rgba(255,200,80,${glow})`);g.addColorStop(1,'rgba(255,160,40,0)');x.fillStyle=g;x.fillRect(tx-160,ty-200,320,320)}
 x.fillStyle='#ffb030';x.beginPath();x.ellipse(tx,ty-42,12,20+4*Math.sin(t*12),0,0,7);x.fill();x.restore();
 x.restore()}
function train(px,py,s,col='#c0403a'){x.save();x.translate(px,py);x.scale(s,s);for(let k=0;k<4;k++){x.fillStyle=k?'#d8d0c0':col;x.fillRect(k*230,-120,220,120);x.fillStyle=col;x.fillRect(k*230,-40,220,14);x.fillStyle='#3a4a5a';for(let w=0;w<4;w++)x.fillRect(k*230+20+w*50,-100,36,40);x.fillStyle='#222';x.beginPath();x.arc(k*230+40,4,18,0,7);x.arc(k*230+180,4,18,0,7);x.fill()}x.restore()}
function platform(t){x.fillStyle='#8a8070';x.fillRect(-W,1650,W*3,H);x.fillStyle='#5a5048';x.fillRect(-W,1640,W*3,14);x.strokeStyle='#444';x.lineWidth=6;x.beginPath();x.moveTo(-W,1700);x.lineTo(W*2,1700);x.moveTo(-W,1760);x.lineTo(W*2,1760);x.stroke()}
function crowd(t,n=40,y=1820){for(let k=0;k<n;k++){const xx=((k*97+t*(k%2?90:-70))%1300+1300)%1300-110,yy=y+(k%4)*30;man(xx,yy,1.3+(k%3)*.2)}}
function cal(n,px,py){x.save();x.translate(px,py);x.fillStyle='#fff';x.fillRect(-170,-150,340,300);x.fillStyle='#c0403a';x.fillRect(-170,-150,340,80);x.font='800 50px BD';x.textAlign='center';x.fillStyle='#fff';x.fillText('YEAR',0,-92);x.fillStyle='#222';x.font='800 130px BD';x.fillText(String(n),0,90);x.restore()}
window.EP={title:'महल जैसा<br>रेलवे स्टेशन! 🚉',badges:['1878-1888 🏗️','~10 साल ⏳'],badgeScene:3,em:'रेलवे|स्टेशन|महल|छत्रपति|शिवाजी|महाराज|टर्मिनस,?|मुंबई|विक्टोरिया|ब्रिटिश|फ़्रेडरिक|विलियम|स्टीवंस|दस|साल|अठारह|अट्ठासी|विक्टोरियन|गॉथिक|भारतीय|गुंबद|मूर्ति|मशाल|प्रगति|यूनेस्को|धरोहर|लाखों|यात्री',capTop:{},SC:[
 (u,d,t)=>{const z=eo(cl(u/d));cam(1.6-.55*z,0,40);sky(t,'#1a2a5a','#d07a4a','#f0b070');sun(860,620,60);x.fillStyle='#7a6a58';x.fillRect(-W,1640,W*3,H);csmt(540,1650,.92,1,.6,t);x.setTransform(1,0,0,1,0,0);emo('🚉',540,1850,90,pr(u,1.4,.4))},
 (u,d,t)=>{cam(1.03);sky(t,'#3a7ac0','#a0c8e8','#f0e0c0');sun(880,560,55);x.fillStyle='#7a6a58';x.fillRect(-W,1640,W*3,H);csmt(540,1650,.88,1,0,t);x.setTransform(1,0,0,1,0,0);txt('CSMT, मुंबई 📍',540,360,100,'#ffd23f',pr(u,.3,.4));txt('पहले: विक्टोरिया टर्मिनस',540,500,62,'#fff',pr(u,1.6,.4))},
 (u,d,t)=>{const p=eo(pr(u,.2,d*.7));cam(1.02);x.fillStyle='#1a3a6a';x.fillRect(-W,-H,W*3,H*3);x.strokeStyle='rgba(255,255,255,.12)';x.lineWidth=2;for(let k=0;k<30;k++){x.beginPath();x.moveTo(k*40,0);x.lineTo(k*40,H);x.stroke();x.beginPath();x.moveTo(0,k*70);x.lineTo(W,k*70);x.stroke()}
   x.save();x.beginPath();x.rect(0,0,W,700+1000*p);x.clip();x.globalAlpha=.9;x.strokeStyle='#fff';x.lineWidth=3;csmt(540,1600,.82,1,0,t);x.restore();man(900,1780,2.4);emo('✏️',860,1600,90,pr(u,.6,.3));x.setTransform(1,0,0,1,0,0);txt('वास्तुकार 📐',540,360,100,'#ffd23f',pr(u,.3,.4));txt('फ़्रेडरिक विलियम स्टीवंस',540,500,66,'#fff',pr(u,1,.4))},
 (u,d,t)=>{const p=eo(pr(u,.2,d*.75));cam(1.02);sky(t,'#4a8ad0','#b0d8f0','#f0e8d0');x.fillStyle='#7a6a58';x.fillRect(-W,1640,W*3,H);x.save();x.beginPath();x.rect(-W,1650-1500*p,W*3,1500*p+20);x.clip();csmt(540,1650,.85,p,0,t);x.restore();
   x.strokeStyle='#8a6a3a';x.lineWidth=6;for(let k=-4;k<=4;k++){x.globalAlpha=1-p;x.beginPath();x.moveTo(540+k*110,1650);x.lineTo(540+k*110,850);x.stroke()}x.globalAlpha=1;x.setTransform(1,0,0,1,0,0);cal(Math.round(1878+10*p),540,1060)},
 (u,d,t)=>{const p=eo(pr(u,.2,d*.5));cam(1.02);sky(t,'#3a7ac0','#a0c8e8','#f0e0c0');x.fillStyle='#7a6a58';x.fillRect(-W,1640,W*3,H);csmt(540,1650,.88,1,0,t);x.setTransform(1,0,0,1,0,0);txt('विक्टोरियन गॉथिक 🏰',540,360,90,'#ffd23f',pr(u,.3,.4));txt('+ भारतीय वास्तुकला 🇮🇳',540,500,70,'#fff',pr(u,1.4,.4))},
 (u,d,t)=>{const z=eo(pr(u,.1,d*.6));cam(1+1.4*z,0,150*z);sky(t,'#1a2050','#c0704a','#f0b070');x.fillStyle='#7a6a58';x.fillRect(-W,1640,W*3,H);csmt(540,1650,.88,1,cl(z*1.2),t);x.setTransform(1,0,0,1,0,0);txt('हाथ में मशाल 🔥',540,360,96,'#ffd23f',pr(u,.3,.4));txt('प्रगति का प्रतीक',540,500,76,'#fff',pr(u,1.6,.4))},
 (u,d,t)=>{const p=eo(pr(u,.2,d*.5));cam(1.02);sky(t,'#3a7ac0','#a0c8e8','#f0e0c0');x.fillStyle='#7a6a58';x.fillRect(-W,1640,W*3,H);csmt(540,1500,.6,1,0,t);platform(t);train(-900+1500*p,1640,.9);crowd(t,30);x.setTransform(1,0,0,1,0,0);txt('UNESCO 2004 🏆',540,360,100,'#ffd23f',pr(u,.3,.4));txt('रोज़ लाखों यात्री 🚶',540,500,74,'#fff',pr(u,1.8,.4))},
 (u,d,t)=>{cam(1.04);sky(t,'#1a2050','#c0704a','#f0b070');x.fillStyle='#6a5a48';x.fillRect(-W,1640,W*3,H);csmt(540,1650,.82,1,.7,t);x.setTransform(1,0,0,1,0,0);
   txt('पता था? 👇',540,330,110,'#ffd23f',pr(u,.3,.4));const p=pr(u,1.2,.4);x.globalAlpha=p;x.fillStyle='#fff';x.beginPath();x.roundRect(240,430,600,120,60);x.fill();x.font='800 60px BD';x.textAlign='center';x.fillStyle='#b5341a';x.fillText('🔔 Follow करो',540,510);x.globalAlpha=1}
]};
