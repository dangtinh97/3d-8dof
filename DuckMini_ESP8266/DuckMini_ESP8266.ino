/*
 * Duck Mini — ESP8266 + 74HC126 + Futaba RS306MD
 * Arduino ESP8266 core 3.1.2, UART0 swap: TX GPIO15 (D8), RX GPIO13 (D7).
 * GPIO4 (D2) -> 1OE. HIGH = transmit, LOW = listen. 74HC126 at 3.3V.
 * Two physical branches share one DATA bus; all connected servos need unique IDs.
 * Default: AP DuckMini / DuckMini8266, web http://192.168.4.1
 * RS30x protocol: Futaba RS303MR/RS304MD v1.12 (RS306MD compatibility assumed).
 * No motion or torque-on at boot. Test with a single unloaded servo first.
 */
#include <Arduino.h>
#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>

constexpr uint8_t DIR_PIN = 4;
constexpr uint8_t MAX_ID = 127;
constexpr uint32_t DEFAULT_BAUD = 115200;
constexpr uint16_t MOVE_DURATION_MS = 1000;
const char* AP_NAME = "DuckMini";
const char* AP_PASSWORD = "12345678";
constexpr uint8_t REG_ID = 0x04;
constexpr uint8_t REG_GOAL = 0x1E;
constexpr uint8_t REG_TORQUE = 0x24;
constexpr uint8_t REG_PRESENT = 0x2A;

ESP8266WebServer server(80);
uint32_t servoBaud = DEFAULT_BAUD;
bool stopped = false;
bool scanning = false;
uint8_t scanNext = 1, scanEnd = 10, scanLast = 0;
uint8_t pollID = 1;
uint32_t lastPoll = 0;
struct ServoState {
  bool known = false, online = false;
  int16_t position = 0, temperature = 0;
  uint16_t voltage = 0, current = 0;
  int8_t torque = -1;
  uint8_t flags = 0;
  uint32_t updated = 0, releaseAt = 0;
  bool releasePending = false;
};
ServoState servos[MAX_ID + 1];

uint8_t lastTX[20], lastRX[96];
size_t lastTXLen = 0, lastRXLen = 0;
uint32_t goodReplies = 0, badReplies = 0;

uint8_t xorBytes(const uint8_t* data, size_t n) {
  uint8_t sum = 0;
  for (size_t i = 0; i < n; ++i) sum ^= data[i];
  return sum;
}
uint16_t le16(const uint8_t* p) {
  return uint16_t(p[0]) | (uint16_t(p[1]) << 8);
}
size_t buildPacket(uint8_t* out, uint8_t id, uint8_t flag, uint8_t addr,
                   uint8_t len, uint8_t count, const uint8_t* data, size_t dataLen) {
  out[0] = 0xFA; out[1] = 0xAF; out[2] = id; out[3] = flag;
  out[4] = addr; out[5] = len; out[6] = count;
  for (size_t i = 0; i < dataLen; ++i) out[7+i] = data[i];
  out[7+dataLen] = xorBytes(out+2, 5+dataLen);
  return 8+dataLen;
}
// Scan for a complete, checksum-valid reply anywhere in received bytes.
// This discards the FA AF TX echo by framing, never by blindly deleting N bytes.
bool findReply(const uint8_t* buf, size_t n, uint8_t id, uint8_t addr,
               uint8_t len, uint8_t* output, uint8_t& flags) {
  for (size_t k = 0; k + 8 + len <= n; ++k) {
    const uint8_t* p = buf+k;
    if (p[0]!=0xFD || p[1]!=0xDF || p[2]!=id || p[4]!=addr ||
        p[5]!=len || p[6]!=1) continue;
    if (xorBytes(p+2, 5+len) != p[7+len]) continue;
    flags = p[3];
    for (uint8_t i=0; i<len; ++i) output[i]=p[7+i];
    return true;
  }
  return false;
}
void drainSerial() { while (Serial.available()) Serial.read(); }

void transmit(uint8_t id, uint8_t flag, uint8_t addr, uint8_t len,
              uint8_t count, const uint8_t* data, size_t dataLen) {
  lastTXLen = buildPacket(lastTX,id,flag,addr,len,count,data,dataLen);
  drainSerial();
  lastRXLen = 0;
  digitalWrite(DIR_PIN,HIGH);
  delayMicroseconds(2);
  Serial.write(lastTX,lastTXLen);
  // ESP8266 Arduino core 3.1.2 flush waits for the final UART character.
  Serial.flush();
  digitalWrite(DIR_PIN,LOW);
}
bool readRegisters(uint8_t id, uint8_t addr, uint8_t len, uint8_t* out, uint8_t& flags) {
  transmit(id,0x0F,addr,len,0,nullptr,0);
  const uint32_t started = millis();
  while (millis()-started < 45) {
    while (Serial.available()) {
      int b = Serial.read();
      if (b<0) break;
      if (lastRXLen == sizeof(lastRX)) {
        memmove(lastRX,lastRX+1,sizeof(lastRX)-1);
        --lastRXLen;
      }
      lastRX[lastRXLen++] = uint8_t(b);
      if (findReply(lastRX,lastRXLen,id,addr,len,out,flags)) {
        ++goodReplies;
        return true;
      }
    }
    delay(0);
  }
  ++badReplies;
  return false;
}
void writeRegisters(uint8_t id,uint8_t addr,const uint8_t* data,uint8_t len) {
  transmit(id,0,addr,len,1,data,len);
  delay(3);
}
bool probeID(uint8_t id) {
  uint8_t data[1], flags;
  return readRegisters(id,REG_ID,1,data,flags) && data[0]==id;
}
bool refreshServo(uint8_t id) {
  ServoState& s=servos[id];
  uint8_t data[12], flags;
  if (!readRegisters(id,REG_PRESENT,12,data,flags)) {
    s.online=false; s.torque=-1;
    return false;
  }
  s.known=true; s.online=true; s.flags=flags;
  s.position=int16_t(le16(data));
  s.current=le16(data+6); s.temperature=int16_t(le16(data+8)); s.voltage=le16(data+10);
  uint8_t t[1];
  if (readRegisters(id,REG_TORQUE,1,t,flags) && t[0]<=2) {
    s.torque=t[0]; s.flags |= flags;
  } else s.torque=-1;
  s.updated=millis();
  return true;
}
bool setTorque(uint8_t id,bool enable) {
  const uint8_t val=enable?1:0;
  writeRegisters(id,REG_TORQUE,&val,1);
  uint8_t actual[1],flags;
  if (!readRegisters(id,REG_TORQUE,1,actual,flags)) {
    servos[id].torque=-1;
    return false;
  }
  servos[id].torque=actual[0]<=2?actual[0]:-1;
  servos[id].flags=flags;
  return actual[0]==val && (!enable || !(flags&0xA0));
}
bool moveServo(uint8_t id,int16_t angle,uint16_t durationMs) {
  uint16_t a=uint16_t(angle), t=durationMs/10;
  const uint8_t data[4]={uint8_t(a),uint8_t(a>>8),uint8_t(t),uint8_t(t>>8)};
  writeRegisters(id,REG_GOAL,data,4);
  uint8_t actual[4], flags;
  if (!readRegisters(id,REG_GOAL,4,actual,flags)) return false;
  servos[id].flags=flags;
  return le16(actual)==a && le16(actual+2)==t && !(flags&0xA0);
}
// Broadcast has no reply; read individual states afterward to verify.
void stopAll() {
  stopped=true;
  scanning=false;
  const uint8_t zero=0;
  writeRegisters(0xFF,REG_TORQUE,&zero,1);
  writeRegisters(0xFF,REG_TORQUE,&zero,1);
  for (int i=1;i<=MAX_ID;++i) {
    if (servos[i].known) servos[i].torque=-1;
    if (servos[i].releasePending) servos[i].releaseAt=millis();
  }
}
bool releasePending() {
  for(uint8_t id=1;id<=MAX_ID;++id) {
    if(servos[id].releasePending) return true;
  }
  return false;
}
bool serviceRelease() {
  const uint32_t now=millis();
  for(uint8_t id=1;id<=MAX_ID;++id) {
    ServoState& servo=servos[id];
    if(!servo.releasePending || int32_t(now-servo.releaseAt)<0) continue;
    servo.releasePending=!setTorque(id,false);
    if(servo.releasePending) servo.releaseAt=millis()+250;
    return true;
  }
  return false;
}
String hexDump(const uint8_t* data,size_t n) {
  const char hex[]="0123456789ABCDEF";
  String s; s.reserve(n*3);
  for(size_t i=0;i<n;++i){
    if(i) s+=' ';
    s+=hex[data[i]>>4]; s+=hex[data[i]&15];
  }
  return s;
}
bool validControlRequest() {
  if (server.header("X-DuckMini")=="1") return true;
  server.send(403,"application/json; charset=utf-8","{\"ok\":false,\"message\":\"Thiếu header X-DuckMini.\"}");
  return false;
}
void json(int code,const String& data) {
  server.sendHeader("Cache-Control","no-store");
  server.send(code,"application/json; charset=utf-8",data);
}
void ok(const char* message) { json(200,String("{\"ok\":true,\"message\":\"")+message+"\"}"); }
void err(int code,const char* message) { json(code,String("{\"ok\":false,\"message\":\"")+message+"\"}"); }
bool integerArg(const char* key,long low,long high,long& result) {
  if(!server.hasArg(key)) return false;
  String v=server.arg(key);
  if(!v.length() || v.length()>10) return false;
  char* end;
  long n=strtol(v.c_str(),&end,10);
  if(*end || n<low || n>high) return false;
  result=n; return true;
}
bool idArg(const char* key,uint8_t& id) {
  long value;
  if(!integerArg(key,1,MAX_ID,value)) { err(400,"ID phải từ 1 đến 127."); return false; }
  id=uint8_t(value); return true;
}
bool confirmed() { return server.arg("confirm")=="yes"; }
bool motionAllowed() {
  if (stopped) { err(409,"Đang khóa dừng. Hãy mở khóa trước."); return false; }
  if (scanning) { err(409,"Đang quét. Hãy chờ."); return false; }
  return true;
}
bool anyTorque() {
  for(int i=1;i<=MAX_ID;++i) if(servos[i].known && servos[i].torque!=0) return true;
  return false;
}
void sendState() {
  String s; s.reserve(1500);
  s="{\"baud\":"+String(servoBaud)+",\"ap\":\""+WiFi.softAPIP().toString()+"\",\"stopped\":";
  s+=stopped?"true":"false";
  s+=",\"scanning\":"; s+=scanning?"true":"false";
  s+=",\"scanLast\":"+String(scanLast)+",\"scanEnd\":"+String(scanEnd);
  s+=",\"good\":"+String(goodReplies)+",\"bad\":"+String(badReplies)+",\"servos\":[";
  bool comma=false;
  for(int id=1;id<=MAX_ID;++id) {
    const ServoState& v=servos[id];
    if(!v.known) continue;
    if(comma) s+=',';
    comma=true;
    s+="{\"id\":"+String(id)+",\"online\":";
    s+=v.online?"true":"false";
    s+=",\"position\":"+String(v.position);
    s+=",\"releasing\":"; s+=v.releasePending?"true":"false";
    s+=",\"temperature\":"+String(v.temperature)+",\"voltage\":"+String(v.voltage);
    s+=",\"current\":"+String(v.current)+",\"torque\":"+String(v.torque);
    s+=",\"flags\":"+String(v.flags)+",\"age\":"+String(millis()-v.updated)+"}";
  }
  s+="]}";
  json(200,s);
}

const char PAGE[] PROGMEM=R"DUCKHTML(
<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Duck Mini · Servo Controller</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef2f5;color:#192936;font:15px system-ui,sans-serif}
main{max-width:1100px;margin:auto;padding:24px 16px 80px}h1{font-size:28px;margin:0}h2{font-size:17px;margin:0 0 14px}
header{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:18px}
.muted,small{color:#627481}small{display:block;margin-top:6px}.pill{background:#dce8ef;border-radius:99px;padding:7px 12px;font-size:12px;font-weight:700}
.panel,.servo{background:#fff;border:1px solid #d9e2e8;border-radius:14px;padding:16px;margin-bottom:14px}
.controls,.actions{display:flex;flex-wrap:wrap;gap:10px;align-items:end}.field{display:grid;gap:6px;flex:1;min-width:95px}
input,select,button{font:inherit;border-radius:8px;border:1px solid #bccbd2;min-height:42px;padding:8px 10px;color:inherit;background:#fff}
button{cursor:pointer;font-weight:650;white-space:nowrap}button:disabled{opacity:.45;cursor:not-allowed}
.primary{background:#116b65;color:#fff;border-color:#116b65}.danger{background:#b52636;color:white;border-color:#b52636}.dark{background:#233847;color:white;border-color:#233847}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}.servo{margin:0}
.between{display:flex;justify-content:space-between;align-items:center;gap:8px}.status{font-size:12px;font-weight:700;color:#116b65}.offline{color:#a33}
.telemetry{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:13px 0}.metric{background:#f1f5f7;padding:9px;border-radius:8px}.metric b{display:block;font-size:17px}.metric small{margin:0}
.message{padding:12px 14px;border-radius:8px;background:#e2eceb;margin:10px 0;color:#164c45}.error{background:#ffe7e8;color:#9e2530}
details{margin:14px 0}summary{cursor:pointer;font-weight:700}.sticky{position:sticky;top:0;z-index:2;background:#eef2f5;padding:8px 0}
pre{white-space:pre-wrap;word-break:break-word;font-size:12px}.wide{flex:2;min-width:150px}
@media(max-width:500px){main{padding:15px 12px 60px}header{flex-wrap:wrap}h1{font-size:24px}}
</style></head><body><main>
<header><div><h1>Duck Mini</h1><div class="muted">Futaba RS306MD · ESP8266</div></div><div id="connection" class="pill">Đang kết nối...</div></header>
<div class="sticky"><div class="controls">
<button id="stop" class="danger" onclick="stopNow()">DỪNG / TORQUE OFF TẤT CẢ</button>
<button id="unlock" onclick="unlock()" disabled>Mở khóa</button>
</div><div id="message" class="message" role="status">Quét servo trước khi điều khiển.</div></div>
<section class="panel"><h2>Bus servo</h2><div class="controls">
<label class="field">Baud UART<select id="baud"><option>115200</option><option>57600</option><option>38400</option><option>19200</option><option>9600</option><option>230400</option></select></label>
<label class="field">ID từ<input id="first" type="number" min="1" max="127" value="1"></label>
<label class="field">Đến ID<input id="last" type="number" min="1" max="127" value="10"></label>
<button id="scan" class="primary" onclick="scan()">Quét servo</button><button onclick="fullScan()">Quét 1–127</button>
</div><small id="busInfo">Nhánh 1: ID 1–5 · Nhánh 2: ID 6–10 · cùng DATA.</small></section>
<div id="servos" class="grid"></div><div id="empty" class="panel muted">Chưa phát hiện servo. Cắm thử một servo không tải rồi quét.</div>
<details class="panel"><summary>Đổi ID servo (chỉ cắm 1 servo)</summary><div class="controls" style="margin-top:14px">
<label class="field">ID cũ<input id="oldID" type="number" min="1" max="127" value="1"></label>
<label class="field">ID mới<input id="newID" type="number" min="1" max="127" value="2"></label>
</div><p><label><input id="single" type="checkbox" style="min-height:auto"> Tôi đã rút tất cả servo khác, chỉ còn một servo.</label></p>
<button onclick="changeID()">Đổi ID và lưu Flash</button><small>Không ngắt nguồn trong lúc ghi. Sau khi đổi, quét lại.</small></details>
<details class="panel"><summary>Chẩn đoán UART</summary><p class="muted">TX/RX packet gần nhất, bao gồm echo nếu có. TX D8 · RX D7 · DIR D2.</p><button onclick="diagnostic()">Đọc log gần nhất</button><pre id="diag"></pre></details>
<small>Dừng bằng lệnh UART không thay thế công tắc nguồn servo. Torque OFF có thể làm robot đổ.</small>
</main><script>
const $=id=>document.getElementById(id), cards=new Map();
let locked=false, busy=false, scanning=false, pollBusy=false, activeCount=0;
function msg(text,bad=false){$('message').textContent=text;$('message').classList.toggle('error',bad)}
async function api(path,data){
 const opt=data===undefined?{}:{method:'POST',headers:{'X-DuckMini':'1'},body:new URLSearchParams(data)};
 const response=await fetch('/api/'+path,{...opt,cache:'no-store'});
 const result=await response.json(); if(!response.ok)throw Error(result.message||'HTTP '+response.status);return result;
}
async function action(path,data={}){
 if(busy)return;busy=true;buttons();
 try{const r=await api(path,data);msg(r.message);await refresh();return true}catch(e){msg(e.message,true);return false}finally{busy=false;buttons()}
}
function buttons(){
 $('scan').disabled=busy||scanning;
 $('unlock').disabled=!locked||busy;
 for(const c of cards.values()){
   for(const button of c.querySelectorAll('.move')){
     button.disabled=busy||scanning||locked||c.dataset.releasing==='true'||c.dataset.online!=='true';
   }
 }
}
function scan(){if(activeCount && !confirm('Quét lại có thể cập nhật danh sách servo. Tiếp tục?'))return;action('scan',{first:$('first').value,last:$('last').value,baud:$('baud').value})}
function fullScan(){$('first').value=1;$('last').value=127;scan()}
async function stopNow(){try{const r=await api('stop',{});locked=true;msg(r.message);await refresh()}catch(e){msg('Không gửi được lệnh dừng. Ngắt nguồn servo nếu an toàn. '+e.message,true)}buttons()}
function unlock(){action('unlock')}
function changeID(){if(!$('single').checked){msg('Chỉ được cắm một servo để đổi ID.',true);return}if(confirm('Ghi ID mới vào Flash servo?'))action('id',{old:$('oldID').value,new:$('newID').value,confirm:'yes'})}
async function diagnostic(){try{const d=await api('diagnostic');$('diag').textContent='TX: '+d.tx+'\nRX: '+d.rx+'\nHợp lệ: '+d.good+' | Timeout/lỗi: '+d.bad}catch(e){msg(e.message,true)}}
function createCard(id){
 const c=document.createElement('section');c.className='servo';c.innerHTML=
 '<div class="between"><h2>Servo '+id+'</h2><span class="status">—</span></div>'+
 '<div class="telemetry"><div class="metric"><small>Góc thực</small><b class="actual">—</b></div><div class="metric"><small>Điện áp</small><b class="voltage">—</b></div><div class="metric"><small>Nhiệt độ</small><b class="temp">—</b></div></div>'+
 '<small class="info"></small>'+
 '<div class="actions"><button class="move primary" data-angle="-300">−30°</button><button class="move primary" data-angle="0">0°</button><button class="move primary" data-angle="300">+30°</button></div>';
 for(const button of c.querySelectorAll('.move')){
   button.onclick=()=>action('move',{id,angle:button.dataset.angle});
 }
 $('servos').append(c);cards.set(id,c);return c;
}
function render(s){
 locked=s.stopped;scanning=s.scanning;
 activeCount=s.servos.filter(x=>x.online).length;
 $('connection').textContent=locked?'ĐANG KHÓA':'AP '+s.ap;
 $('busInfo').textContent='UART '+s.baud+' bps · '+activeCount+' servo online'+(s.scanning?' · Đang quét '+s.scanLast+'/'+s.scanEnd:'')+' · RX hợp lệ '+s.good+' / lỗi '+s.bad;
 const ids=new Set(s.servos.map(x=>x.id));for(const [id,c] of cards)if(!ids.has(id)){c.remove();cards.delete(id)}
 for(const x of s.servos){const c=cards.get(x.id)||createCard(x.id),q=k=>c.querySelector(k);
 c.dataset.online=String(x.online);c.dataset.releasing=String(x.releasing);
 q('.status').classList.toggle('offline',!x.online);q('.status').textContent=x.online?(x.releasing?'ĐANG CHẠY / CHỜ NHẢ':x.torque===0?'ĐÃ NHẢ LỰC':'CHƯA XÁC NHẬN NHẢ'):'MẤT KẾT NỐI';
 q('.actual').textContent=x.online?(x.position/10).toFixed(1)+'°':'—';
 q('.voltage').textContent=x.online?(x.voltage/100).toFixed(2)+' V':'—';
 q('.temp').textContent=x.online?x.temperature+'°C':'—';
 q('.info').textContent=x.online?x.current+' mA · Cờ 0x'+x.flags.toString(16).toUpperCase():'Không có phản hồi UART';
 }
 $('empty').hidden=cards.size>0;buttons();
}
async function refresh(){if(pollBusy)return;pollBusy=true;try{render(await api('state'))}catch(e){$('connection').textContent='Mất kết nối';activeCount=0;for(const c of cards.values())c.dataset.online='false';buttons()}finally{pollBusy=false}}
refresh();setInterval(refresh,1000);
</script></body></html>
)DUCKHTML";

void setupRoutes() {
  server.collectHeaders("X-DuckMini");
  server.on("/",HTTP_GET,[]{server.send_P(200,"text/html; charset=utf-8",PAGE);});
  server.on("/api/state",HTTP_GET,[]{sendState();});
  server.on("/api/diagnostic",HTTP_GET,[]{
    json(200,String("{\"tx\":\"")+hexDump(lastTX,lastTXLen)+"\",\"rx\":\""+hexDump(lastRX,lastRXLen)+"\",\"good\":"+String(goodReplies)+",\"bad\":"+String(badReplies)+"}");
  });
  server.on("/api/scan",HTTP_POST,[]{
    if(!validControlRequest())return;
    long first,last,baud;
    if(scanning||releasePending()){err(409,"Đang quét hoặc chờ servo nhả lực.");return;}
    if(!integerArg("first",1,MAX_ID,first)||!integerArg("last",first,MAX_ID,last)||
       !integerArg("baud",9600,230400,baud)||
       !(baud==9600||baud==19200||baud==38400||baud==57600||baud==115200||baud==230400)){
      err(400,"Khoảng ID hoặc baud không hợp lệ.");return;
    }
    if(uint32_t(baud)!=servoBaud){
      if(anyTorque()){err(409,"Tắt torque và xác nhận trạng thái OFF trước khi đổi baud; nếu mất kết nối, ngắt nguồn servo rồi khởi động lại.");return;}
      servoBaud=baud;Serial.updateBaudRate(servoBaud);drainSerial();
      for(int i=1;i<=MAX_ID;++i)servos[i]=ServoState();
    }
    scanNext=first;scanEnd=last;scanLast=first-1;scanning=true;
    ok("Bắt đầu quét ID. Không phát lệnh di chuyển.");
  });
  server.on("/api/move",HTTP_POST,[]{
    if(!validControlRequest()||!motionAllowed())return;
    uint8_t id;long angle;
    if(!idArg("id",id))return;
    if(!integerArg("angle",-300,300,angle)||(angle!=-300 && angle!=0 && angle!=300)){
      err(400,"Chỉ nhận góc −30°, 0° hoặc +30°.");return;
    }
    ServoState& servo=servos[id];
    if(servo.releasePending){err(409,"Đang chờ servo nhả lực.");return;}
    if(!refreshServo(id)||(servo.flags&0xA0)){err(409,"Servo mất phản hồi hoặc có cảnh báo.");return;}
    servo.releasePending=true;
    servo.releaseAt=millis();
    if(!setTorque(id,true)){
      err(502,"Không xác nhận được bật lực. Đang gửi lệnh nhả.");return;
    }
    servo.releaseAt=millis()+MOVE_DURATION_MS+20;
    if(!moveServo(id,int16_t(angle),MOVE_DURATION_MS)){
      servo.releaseAt=millis();
      err(502,"Không xác nhận được góc đích. Đang gửi lệnh nhả.");return;
    }
    ok("Đã gửi góc. Servo chạy 1 giây rồi tự nhả lực.");
  });
  server.on("/api/stop",HTTP_POST,[]{
    if(!validControlRequest())return;
    stopAll();
    ok("Đã gửi torque OFF broadcast và khóa lệnh. Phải kiểm tra trạng thái từng servo.");
  });
  server.on("/api/unlock",HTTP_POST,[]{
    if(!validControlRequest())return;
    stopped=false;ok("Đã mở khóa. Torque không tự bật lại.");
  });
  server.on("/api/id",HTTP_POST,[]{
    if(!validControlRequest())return;
    uint8_t oldID,newID;
    if(!idArg("old",oldID)||!idArg("new",newID))return;
    if(!confirmed()||oldID==newID||scanning||releasePending()){err(400,"Cần xác nhận chỉ cắm một servo, ID mới khác ID cũ, không đang quét.");return;}
    if(!probeID(oldID)){err(502,"Không đọc được ID cũ.");return;}
    if(probeID(newID)){err(409,"ID mới đã tồn tại.");return;}
    if(!setTorque(oldID,false)){err(502,"Không xác nhận được torque OFF; hủy đổi ID.");return;}
    writeRegisters(oldID,REG_ID,&newID,1);delay(20);
    if(!probeID(newID)){err(502,"ID mới chưa phản hồi. Không ghi Flash; thử khởi động lại và quét.");return;}
    transmit(newID,0x40,0xFF,0,0,nullptr,0);delay(1600);
    transmit(newID,0x20,0xFF,0,0,nullptr,0);delay(600);
    if(!probeID(newID)){err(502,"Không xác nhận được ID sau khởi động lại. Quét lại toàn bộ bus.");return;}
    servos[oldID]=ServoState();refreshServo(newID);
    ok("Đã xác nhận ID mới sau khi ghi Flash và khởi động lại servo.");
  });
  server.onNotFound([]{err(404,"Không tìm thấy đường dẫn.");});
}

void setup() {
  digitalWrite(DIR_PIN,LOW);
  pinMode(DIR_PIN,OUTPUT);
  digitalWrite(DIR_PIN,LOW);
  Serial.begin(115200,SERIAL_8N1);
  Serial.setDebugOutput(false);
  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  bool configured = WiFi.softAPConfig(IPAddress(192,168,4,1), IPAddress(192,168,4,1),
                                     IPAddress(255,255,255,0));
  bool started = WiFi.softAP(AP_NAME, AP_PASSWORD, 6, false, 4);
  delay(100);
  if (!configured || !started) {
    WiFi.mode(WIFI_OFF);
    delay(100);
    WiFi.mode(WIFI_AP);
    configured = WiFi.softAPConfig(IPAddress(192,168,4,1), IPAddress(192,168,4,1),
                                   IPAddress(255,255,255,0));
    started = WiFi.softAP(AP_NAME, AP_PASSWORD, 6, false, 4);
  }
  Serial.println();
  Serial.printf("Duck Mini: AP %s config=%d started=%d IP=%s channel=%d\n",
                AP_NAME, configured, started, WiFi.softAPIP().toString().c_str(), WiFi.channel());
  Serial.println("Web login disabled. UART0 will swap to D8/D7.");
  Serial.flush();
  Serial.swap();
  Serial.updateBaudRate(servoBaud);
  drainSerial();
  setupRoutes();server.begin();
}

void loop() {
  server.handleClient();
  if(serviceRelease()) { delay(0); return; }
  if(scanning) {
    uint8_t id=scanNext;
    refreshServo(id);
    scanLast=id;
    if(id==scanEnd)scanning=false;else ++scanNext;
  } else if (millis()-lastPoll>=250) {
    lastPoll=millis();
    for(int i=0;i<MAX_ID;++i){
      uint8_t id=pollID;
      pollID=(id==MAX_ID)?1:id+1;
      if(servos[id].known){refreshServo(id);break;}
    }
  }
  delay(0);
}
