'use strict';
const http=require('node:http'), fs=require('node:fs'), WebSocket=require('ws');
const {measure,decode}=require('./signal');
const clients=new Set(), source=new URL(process.env.OWRX_URL||'http://127.0.0.1:8073').origin;
const profile=process.env.OWRX_PROFILE||'SAT QO-100';
const addresses=process.argv.length>2?process.argv.slice(2):['127.0.0.1'];
let ws, config, selected, status, lastIQ, started, sampled, afc, lastAfc=0, closing;
function broadcast(message){
  const line='data: '+JSON.stringify(message)+'\n\n';
  for(const client of clients){
    if(client.writableLength>32768)client.destroy();
    else client.write(line);
  }
}
function connect(){
  if(!clients.size||ws)return;
  config={};selected=null;started=Date.now();lastIQ=0;sampled=0;status='Connexion';
  const socket=ws=new WebSocket(source.replace(/^http/,'ws')+'/ws/',{origin:source,handshakeTimeout:5000});
  socket.on('open',()=>socket.send('SERVER DE CLIENT client=openwebrx.js type=receiver'));
  socket.on('message',(data,binary)=>{
    if(socket!==ws)return;
    if(!binary){
      if(data[0]!==123)return;
      let message;try{message=JSON.parse(data)}catch{return}
      const {type,value}=message;
      if(type==='config')Object.assign(config,value);
      if(type==='profiles'&&!selected){
        const sat=value.find(v=>v.name===profile);
        if(!sat){status='Profil SAT indisponible';return}
        selected=sat.id.split('|');
        socket.send(JSON.stringify({type:'setsdr',params:{sdr:selected[0]}}));
      }
      if(type.endsWith('error'))status='Récepteur indisponible';
      return;
    }
    if(!selected||data[0]!==1||config.sdr_id!==selected[0]||config.profile_id!==selected[1])return;
    if(config.center_freq!==10489700000||config.samp_rate!==1024000||config.fft_size!==8192){
      status='Profil incompatible';return;
    }
    const bytes=data.subarray(1);
    let fft;
    if(config.fft_compression==='adpcm'&&bytes.length===4101)fft=decode(bytes);
    else if(config.fft_compression==='none'&&bytes.length===32768)fft=new Float32Array(Uint8Array.from(bytes).buffer);
    else {status='Spectre incompatible';return}
    lastIQ=Date.now();
    // Discard any queued frames when switching the receiver for this client.
    if(++sampled<5)return;
    const values=measure(fft);
    if(values.every(x=>Number.isFinite(x)&&x>0)) broadcast({values,afc:Date.now()-lastAfc<4500?afc:null});
  });
  socket.on('error',()=>{status='Reconnexion'});
  socket.on('close',()=>{if(ws===socket)ws=null});
}
setInterval(async()=>{
  if(!clients.size)return;
  if(!ws)connect();
  if(Date.now()-(lastIQ||started)>3500)broadcast({status:status==='Connexion'?'Attente du spectre':status});
  if(Date.now()-(lastIQ||started)>12000)ws?.terminate();
  try{
    const r=await fetch(source+'/static/plugins/receiver/qo100/state.json',{signal:AbortSignal.timeout(900)});
    const state=await r.json();
    if(Math.abs(Date.now()-1000*state.time)<4000){afc=state.mode;lastAfc=Date.now()}
  }catch{}
},1200);
const page=fs.readFileSync(__dirname+'/index.html');
function handle(req,res){
  res.setHeader('Cache-Control','no-store');
  res.setHeader('X-Frame-Options','DENY');
  res.setHeader('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'");
  if(req.method!=='GET'||(req.headers['sec-fetch-site']==='cross-site'&&req.url==='/flux'))return res.writeHead(403).end();
  if(req.url==='/')return res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'}).end(page);
  if(req.url==='/icone.png')return res.writeHead(200,{'Content-Type':'image/png'}).end(fs.readFileSync(__dirname+'/icone.png'));
  if(req.url!=='/flux'||clients.size>=12)return res.writeHead(404).end();
  res.writeHead(200,{'Content-Type':'text/event-stream','Connection':'keep-alive'});
  res.write(': pointage\n\n');
  clearTimeout(closing);clients.add(res);connect();
  res.on('close',()=>{
    clients.delete(res);
    if(!clients.size)closing=setTimeout(()=>{if(!clients.size){ws?.terminate();ws=null}},3000);
  });
}
for(const address of addresses){
  const server=http.createServer(handle);
  server.on('error',err=>{
    if(err.code==='EADDRNOTAVAIL')setTimeout(()=>server.listen(8765,address),10000);
    else throw err;
  });
  server.listen(8765,address);
}
