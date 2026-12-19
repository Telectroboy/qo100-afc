"use strict";
const steps=[7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767];
const clamp=(v,l,h)=>Math.max(l,Math.min(h,v));
function decode(bytes){
  const out=new Float32Array(bytes.length*2-10);
  let sample=0,index=0,step=0,i=-10;
  for(const byte of bytes){
    for(let shift=0;shift<=4;shift+=4){
      const code=byte>>shift&15, mag=code&7;
      const delta=(step>>3)+(mag&1?step>>2:0)+(mag&2?step>>1:0)+(mag&4?step:0);
      sample=clamp(sample+(code&8?-delta:delta),-32768,32767);
      index=clamp(index+(mag<4?-1:2*(mag-3)),0,88);
      step=steps[index];
      if(i>=0) out[i]=sample/100;
      i++;
    }
  }
  return out;
}
function measure(fft){
  // FFT de 8192 points à 125 Hz par point. La zone de bruit reste
  // à moins de 4 kHz de la balise pour éviter la balise multimédia.
  const power=i=>10**(fft[i]/10);
  return [2496,4496,6496].map((c,j)=>{
    let offsets=j===0?[0,1,3,4]:j===2?[-4,-3,-1,0]:[-4,-3,-2,2,3,4];
    let signal=offsets.reduce((sum,k)=>sum+power(c+k),0)/offsets.length;
    let noise=[];
    for(let k=10;k<=31;k++) noise.push(power(c-k),power(c+k));
    noise.sort((a,b)=>a-b);
    const floor=noise.slice(4,-4).reduce((a,b)=>a+b)/36;
    return signal/floor;
  });
}
module.exports={decode,measure};
