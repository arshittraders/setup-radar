// Khajuraho temples (Chandela, ~950-1050 CE): nagara spires on high platforms, sandstone carvings
function spire(cx,by,w,h,col){x.fillStyle=col;x.beginPath();x.moveTo(cx-w/2,by);x.bezierCurveTo(cx-w/2,by-h*.55,cx-w*.22,by-h*.92,cx,by-h);x.bezierCurveTo(cx+w*.22,by-h*.92,cx+w/2,by-h*.55,cx+w/2,by);x.fill();x.strokeStyle='rgba(0,0,0,.16)';x.lineWidth=3;for(let k=1;k<7;k++){const yy=by-h*k/7.5;const ww=w/2*(1-Math.pow(k/7.5,1.6));x.beginPath();x.moveTo(cx-ww,yy);x.lineTo(cx+ww,yy);x.stroke()}x.fillStyle=col;x.beginPath();x.ellipse(cx,by-h-6,w*.13,w*.05,0,0,7);x.fill();x.fillRect(cx-3,by-h-40,6,32)}
function khaj(cx,by,s,p=1,lit=0){x.save();x.translate(cx,by);x.scale(s,s);const c1=lit?'#f0c68a':'#d9a66a',c2=lit?'#e4b475':'#c48f55',c3='#a8743f';const h=cl(p);
 x.save();x.beginPath();x.rect(-700,-1200*h,1400,1200*h+10);x.clip();
 x.fillStyle=c3;x.fillRect(-460,-90,920,90);x.fillStyle=c2;x.fillRect(-420,-120,840,34);
 x.fillStyle=c1;x.fillRect(-360,-300,720,180);x.fillStyle='rgba(0,0,0,.14)';for(let q=-330;q<340;q+=44)x.fillRect(q,-280,18,150);
 [[-300,140,260],[300,140,260],[-200,180,380],[200,180,380],[-100,220,520],[100,220,520]].forEach(([px,w,hh])=>spire(px,-300,w,hh,c2));spire(0,-300,300,720,c1);
 x.fillStyle='rgba(60,30,10,.35)';for(let k=0;k<9;k++){x.beginPath();x.arc(-320+k*80,-210,14,0,7);x.fill();x.fillRect(-328+k*80,-196,16,44)}x.restore();x.restore()}
function palm(px,by,s,t){x.save();x.translate(px,by);x.scale(s,s);x.strokeStyle='#6a4a2a';x.lineWidth=18;x.beginPath();x.moveTo(0,0);x.quadraticCurveTo(20,-160,-10,-320);x.stroke();x.fillStyle='#2f6a2a';for(let k=0;k<7;k++){const a=-Math.PI/2+(k-3)*.42+Math.sin(t+k)*.04;x.save();x.translate(-10,-320);x.rotate(a);x.beginPath();x.ellipse(70,0,80,16,0,0,7);x.fill();x.restore()}x.restore()}
function ground(y,col='#6a8a3a'){x.fillStyle=col;x.fillRect(-W,y,W*3,H)}
window.EP={title:'खजुराहो के<br>मंदिर! 🛕',badges:['85 मंदिर थे 🛕','आज ~25 बचे ✅'],badgeScene:3,em:'नक़्क़ाशी|हज़ार|मूर्ति|खजुराहो|छतरपुर|खजूर|चंदेल|नौ|पचास|पचासी|पच्चीस|कंदारिया|महादेव|इकतीस|बलुआ|हिंदू|जैन|छियासी|यूनेस्को|फ़रवरी|नृत्य',capTop:{},SC:[
 (u,d,t)=>{cam(1.14-.1*eo(cl(u/d)));sky(t,'#0a0c24','#3a1a40','#c46b2c');ground(1650,'#2a2a1a');khaj(540,1650,1.05,1,1);rays(t,540,900,'255,210,150',.1);dust(t)},
 (u,d,t)=>{cam(1.04);sky(t,'#3a7ac0','#b0d0f0','#f0e0c0');ground(1600);khaj(560,1600,.8,1);palm(130,1640,1.1,t);palm(960,1650,1.2,t+1);x.setTransform(1,0,0,1,0,0);txt('मध्य प्रदेश 📍',540,360,110,'#ffd23f',pr(u,.3,.4));txt('खजूर 🌴 → खजुराहो',540,500,80,'#fff',pr(u,1,.4))},
 (u,d,t)=>{cam(1.03);sky(t,'#f0a060','#f8c890','#f0e8d8');ground(1600,'#a08a5a');emo('👑',540,1000,200,pr(u,.4,.4));paper(540,1200,.85,[['चंदेल राजवंश',70],['≈ 950 – 1050 ई.',80]],pr(u,.8,.5));
   x.setTransform(1,0,0,1,0,0);txt('चंदेल राजा 👑',540,360,100,'#ffd23f',pr(u,.3,.4));txt('क़रीब 1000 साल पहले',540,500,76,'#fff',pr(u,1,.4))},
 (u,d,t)=>{cam(1.02);sky(t,'#1a2a50','#5a4a70','#c08a60');const p=pr(u,.6,d*.6),left=Math.round(85-60*eo(p));x.setTransform(1,0,0,1,0,0);
   for(let k=0;k<85;k++){const c=k%17,r=Math.floor(k/17),px=95+c*55,py=1000+r*62;const keep=k%17<5;const a=keep?1:1-eo(p);x.globalAlpha=a;x.fillStyle=keep&&p>.95?'#ffd23f':'#e8b878';x.beginPath();x.moveTo(px-20,py+22);x.quadraticCurveTo(px-18,py-14,px,py-26);x.quadraticCurveTo(px+18,py-14,px+20,py+22);x.fill()}x.globalAlpha=1;
   txt(left+' 🛕',540,860,120,'#fff',pr(u,.2,.4))},
 (u,d,t)=>{cam(1.02+.04*eo(cl(u/d)));sky(t,'#3a7ac0','#b0d0f0','#f0e0c0');ground(1750);khaj(470,1750,1.05,1);man(930,1750,3.6);const p=pr(u,.6,1),top=1750-(1750-960)*p;x.strokeStyle='#ffd23f';x.lineWidth=8;x.beginPath();x.moveTo(1010,1750);x.lineTo(1010,top);x.stroke();x.beginPath();x.moveTo(980,top);x.lineTo(1040,top);x.stroke();
   x.setTransform(1,0,0,1,0,0);txt('कंदारिया महादेव 🛕',540,360,90,'#ffd23f',pr(u,.3,.4));txt('≈ 31 मीटर ऊँचा',540,500,80,'#fff',pr(u,1,.4));txt('31 मी',900,top-30,60,'#ffd23f',p>.98?1:0)},
 (u,d,t)=>{cam(1.03);sky(t,'#3a7ac0','#b0d0f0','#f0e0c0');ground(1650);khaj(290,1650,.5,pr(u,.2,.8));khaj(790,1650,.5,pr(u,.9,.8),1);x.setTransform(1,0,0,1,0,0);
   txt('हिंदू 🕉️',290,1760,70,'#fff',pr(u,.8,.4));txt('जैन 🙏',790,1760,70,'#fff',pr(u,1.5,.4));txt('एक ही जगह 🤝',540,360,100,'#ffd23f',pr(u,.3,.4));txt('दोनों तरह के मंदिर',540,500,76,'#fff',pr(u,1,.4))},
 (u,d,t)=>{cam(1.04);sky(t,'#120a30','#4a1a50','#c46b2c');ground(1650,'#2a1a10');khaj(540,1650,.75,1,1);for(let k=0;k<3;k++){const bx=300+k*240;emo('💃',bx,1600+Math.sin(t*4+k)*14,130,pr(u,1.6+k*.2,.4))}
   x.setTransform(1,0,0,1,0,0);txt('1986 🏆',540,360,120,'#ffd23f',pr(u,.3,.4));txt('यूनेस्को विश्व धरोहर 🌍',540,500,76,'#fff',pr(u,1,.4));txt('हर फ़रवरी: नृत्य महोत्सव',540,620,62,'#7CFF6B',pr(u,1.8,.4))},
 (u,d,t)=>{cam(1.04);sky(t,'#0a0c24','#3a1a40','#c46b2c');ground(1650,'#2a2a1a');khaj(540,1650,.95,1,1);x.setTransform(1,0,0,1,0,0);
   txt('पता था? 👇',540,330,110,'#ffd23f',pr(u,.3,.4));const p=pr(u,1.2,.4);x.globalAlpha=p;x.fillStyle='#fff';x.beginPath();x.roundRect(240,430,600,120,60);x.fill();x.font='800 60px BD';x.textAlign='center';x.fillStyle='#b5341a';x.fillText('🔔 Follow करो',540,510);x.globalAlpha=1}
]};
