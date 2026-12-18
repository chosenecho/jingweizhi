(function(root){
 "use strict";
 // Horizontal coverage integrated over 8 subrows, keeping the original center
 // and compositing overlapping dots in draw order (source-over).
 function paint(ctx,points,radius,red,green,blue){
  const {width:w,height:h}=ctx.canvas;
  const frame=ctx.createImageData(w,h),a=frame.data;
  const lefts=new Float64Array(8),rights=new Float64Array(8);
  for(let i=0;i<points.length;i++){
   const x=points[i][0],y=points[i][1];
   if(x< -radius||y< -radius||x>w+radius||y>h+radius)continue;
   const x0=Math.max(0,Math.floor(x-radius)),x1=Math.min(w,Math.ceil(x+radius));
   for(let j=Math.max(0,Math.floor(y-radius));j<Math.min(h,y+radius);j++){
    for(let k=0;k<8;k++){
     const dy=j+(k+.5)/8-y;
     const dx=Math.sqrt(Math.max(0,radius*radius-dy*dy));
     lefts[k]=x-dx;rights[k]=x+dx;
    }
    for(let u=x0;u<x1;u++){
     const offset=(j*w+u)*4;
     if(a[offset+3]===255)continue;
     let coverage=0;
     for(let k=0;k<8;k++)coverage+=Math.max(0,Math.min(u+1,rights[k])-Math.max(u,lefts[k]));
     if(!coverage)continue;
     a[offset]=red;a[offset+1]=green;a[offset+2]=blue;
     a[offset+3]+=(255-a[offset+3])*coverage/8*(points[i][2]??1);
    }
   }
  }
  ctx.putImageData(frame,0,0);
 }
 function context(canvas){return canvas.getContext("2d",{willReadFrequently:true})}
 function makeLayer(){
  const canvas=document.createElement("canvas"),ctx=context(canvas);
  return (width,height,points,radius)=>{
   if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height}
   paint(ctx,points,radius,35,137,218);
   return canvas;
  };
 }
 root.MapSymbols={paint,context,makeLayer};
})(globalThis);
