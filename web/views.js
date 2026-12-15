'use strict';
(()=>{
const db=window.Real2simPlots=Object.create(null);
const lang=document.documentElement.lang.startsWith('zh')?'zh':'en';
const tr=(zh,en)=>lang==='zh'?zh:en;
function init(box){

 const data=db[box.dataset.key], $=sel=>box.querySelector(sel), canvas=$('canvas');
 const sc=$('input'), choose=$('select'), ctx=canvas.getContext('2d'), rod=['C03','C04','C05'].includes(box.dataset.key);
 let r,p,imax;
 data.forEach((d,i)=>choose.append(new Option(d.label[lang],String(i))));
 function draw(){
   const j=+sc.value,[frame,pts,t,u,err,mm]=r.clock[j],w=r.w,h=r.h;
   $('.trtime').innerHTML=[
     tr('成片帧号','Video frame')+'　'+frame,
     tr('播放时间','Playback')+'　'+pts.toFixed(3)+' s',
     tr('原仿真','Reference')+'　'+t.toFixed(3)+' s',
     tr('试算','Trial')+'　'+u.toFixed(3)+' s'
   ].join('<br>');
   $('.trerror').innerHTML=tr('当帧均方根误差','Frame RMSE')+'<br><strong>'+err.toFixed(2)+' px</strong><br>'+mm.toFixed(3)+' mm<br>'+tr('绘制点数','Points')+'　'+r.shown+' / '+r.total;
   $('.back').disabled=!j;$('.next').disabled=j===r.clock.length-1;
   sc.setAttribute('aria-valuetext',tr('原仿真 ','Reference ')+t.toFixed(3)+' s');
   const unit=w/610;
   ctx.clearRect(0,0,w,h);
   ctx.lineWidth=unit;ctx.strokeStyle='#edf2f3';
   for(let i=0;i<=w;i+=w/10){ctx.beginPath();ctx.moveTo(i,0);ctx.lineTo(i,h);ctx.stroke()}
   for(let i=0;i<=h;i+=w/10){ctx.beginPath();ctx.moveTo(0,i);ctx.lineTo(w,i);ctx.stroke()}
   const start=j*r.shown*4,end=start+r.shown*4;
   ctx.lineWidth=.8*unit;ctx.strokeStyle='#879ba6a6';ctx.beginPath();
   for(let k=start;k<end;k+=4){
    if(p[k]<0||p[k]>=w||p[k+1]<0||p[k+1]>=h)continue;
    ctx.moveTo(p[k],p[k+1]);ctx.lineTo(p[k+2],p[k+3]);
   }ctx.stroke();
   for(let offset of [0,2]){
    let col=offset?'#006f79':'#b95317';
    ctx.lineWidth=(offset?1.5:2)*unit;
    ctx.strokeStyle=col;ctx.fillStyle=col;ctx.globalAlpha=offset?.92:.79;
    if(rod){
     ctx.beginPath();
     for(let k=start+offset;k<end;k+=4)ctx.lineTo(p[k],p[k+1]);
     ctx.stroke();
    }
    for(let k=start+offset;k<end;k+=4){
     if(p[k-offset]<0||p[k-offset]>=w||p[k+1-offset]<0||p[k+1-offset]>=h)continue;
     ctx.beginPath();ctx.arc(p[k],p[k+1],(offset?3.5:2.3)*unit,0,2*Math.PI);
     offset?ctx.stroke():ctx.fill();
    }
   }
   ctx.globalAlpha=1;
   const size=[1,2,5,10,20,50,100,200].filter(n=>n<=w/6).at(-1);
   ctx.fillStyle='#385565';ctx.fillRect(w-size-13*unit,h-16*unit,size,2*unit);ctx.font=(14*unit)+'px sans-serif';ctx.textAlign='right';
   ctx.fillText(size+' px',w-13*unit,h-22*unit);
 }
 function load(first){
   r=data[+choose.value];let bytes=Uint8Array.from(atob(r.xy),c=>c.charCodeAt(0));
   let v=new DataView(bytes.buffer);p=new Float32Array(bytes.length/2);
   for(let i=0;i<p.length;i++)p[i]=v.getInt16(i*2,true)/8;
   canvas.width=r.w*2;canvas.height=r.h*2;ctx.setTransform(2,0,0,2,0,0);
   sc.max=r.clock.length-1;imax=r.clock.reduce((ix,c,i)=>c[4]>r.clock[ix][4]?i:ix,0);
   sc.value=first?imax:Math.min(+sc.value,+sc.max);
   $('.trcsv').href=r.csv;
   draw();
 }
 choose.onchange=()=>load(false);sc.oninput=draw;
 $('.first').onclick=()=>{sc.value=0;draw()};
 $('.last').onclick=()=>{sc.value=sc.max;draw()};
 $('.peak').onclick=()=>{sc.value=imax;draw()};
 $('.back').onclick=()=>{sc.stepDown();draw()};
 $('.next').onclick=()=>{sc.stepUp();draw()};
 load(true);
}
for(const el of document.querySelectorAll('.trajectory')){
 el.addEventListener('toggle',()=>{
   if(!el.open || el.dataset.active)return;
   const key=el.dataset.key;
   const status=el.querySelector('.plot-status');
   el.dataset.active='loading';
   status.textContent=tr('正在读取本案的投影…','Loading projection data…');
   const script=document.createElement('script');
   script.src='web/data/'+key+'.js';
   function error(){
     status.textContent=tr('数据加载失败，请收起再重试。','Could not load data. Close and reopen to retry.');
     delete el.dataset.active;
   }
   script.onerror=error;
   script.onload=()=>{
     try {init(el);el.dataset.active='yes';status.textContent=''}
     catch (problem){error();throw problem}
   };
   document.head.append(script);
 });
}
})();
