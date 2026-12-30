#include <Arduino.h>
#include <ESP8266WebServer.h>
#include <ESP8266WiFi.h>
#include <SoftwareSerial.h>
#include <stdlib.h>

namespace {
constexpr uint8_t kDataPin = 4;  // D2 on NodeMCU and D1 mini.
constexpr uint8_t kMaxId = 127;
constexpr uint32_t kBauds[] = {
  115200, 76800, 57600, 38400, 28800, 19200, 14400, 9600
};
constexpr size_t kBaudCount = sizeof(kBauds) / sizeof(kBauds[0]);
ESP8266WebServer server(80);
EspSoftwareSerial::UART servoBus;

enum class State { idle, scanning, found, missing };
State state = State::idle;
size_t baudIndex = 0;
uint8_t probeId = 1;
uint8_t servoId = 0;
uint32_t servoBaud = 0;
uint16_t checked = 0;
int16_t position = 0;
bool positionValid = false;

const char kPage[] PROGMEM = R"HTML(
<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RS306 · Kiểm tra servo</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101719;color:#edf4f3;font:16px system-ui,sans-serif}
main{max-width:620px;margin:8vh auto;padding:24px}h1{font-size:clamp(2rem,7vw,3rem);letter-spacing:-.05em;margin:0 0 24px}
section{background:#192325;border:1px solid #354548;border-radius:18px;padding:24px}
dl{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:0 0 24px}
dt,#status{color:#a9bfbd}dd{margin:8px 0 0;font:600 clamp(1rem,4vw,1.55rem) ui-monospace,monospace}
button{font:inherit;font-weight:650;border:1px solid #618684;border-radius:9px;padding:10px 14px;background:transparent;color:inherit}
#scan{background:#a7eac7;color:#15241f;border-color:#a7eac7}button:disabled{opacity:.45}
button:focus-visible{outline:2px solid white;outline-offset:3px}progress{width:100%;accent-color:#a7eac7}
.actions,.fields{display:flex;gap:10px;flex-wrap:wrap}
.fields{margin:22px 0 12px}.fields label{flex:1;min-width:110px;color:#a9bfbd}
input,select{width:100%;margin-top:5px;padding:9px;border:1px solid #618684;border-radius:8px;background:#101719;color:inherit;font:inherit}
#feedback:empty{display:none}
</style>
<main><h1>Kiểm tra servo RS306</h1><section>
<dl><div><dt>ID servo</dt><dd id="id">—</dd></div><div><dt>Baud</dt><dd id="baud">—</dd></div>
<div><dt>Góc hiện tại</dt><dd id="angle">—</dd></div></dl>
<progress id="progress" value="0" max="1" hidden></progress>
<p id="status" role="status">Đang kết nối…</p>
<div class="actions"><button id="scan" disabled>Quét baud và ID</button></div>
<form id="manual">
<div class="fields">
<label>ID<input id="manual-id" type="number" min="1" max="127" value="1" required></label>
<label>Baud<select id="manual-baud">
<option>115200</option><option>76800</option><option>57600</option><option>38400</option>
<option>28800</option><option>19200</option><option>14400</option><option>9600</option>

</select></label>
<label>Góc mục tiêu (°)<input id="target" type="number" min="-30" max="30" value="0" required></label>
</div>
<div class="actions"><button id="test" type="submit" disabled>Test chuyển động</button>
<button id="pos" type="button" disabled>Kiểm tra góc (Pos)</button></div>
<p id="feedback" role="status"></p>
</form>
</section></main>
<script>
const el = id => document.getElementById(id);
let busy = false, lastState;
async function refresh(path = '/api/status', method = 'GET') {
  if (busy) return;
  busy = true;
  try {
    const response = await fetch(path, {method, cache: 'no-store'});
    if (!response.ok) throw Error();
    const data = await response.json();
    if (path === '/api/scan') el('feedback').textContent = '';
    if (path.startsWith('/api/test?')) {
      el('feedback').textContent = 'Đã gửi lệnh. Quan sát servo để xác nhận chuyển động.';
    }
    if (path.startsWith('/api/pos?')) {
      el('feedback').textContent = data.angle === null ? 'Không nhận được góc từ ID và baud đã chọn.' :
        'Góc servo trả về: ' + data.angle.toFixed(1) + '°.';
    }
    if (data.state === 'found' && lastState?.startsWith('Đang quét')) {
      el('manual-id').value = data.id;
      el('manual-baud').value = data.baud;
    }
    const scanning = data.state === 'scanning';
    el('id').textContent = data.id ?? '—';
    el('baud').textContent = data.baud ?? '—';
    el('angle').textContent = data.angle === null ? '—' : data.angle.toFixed(1) + '°';
    el('progress').hidden = !scanning;
    el('progress').max = data.total;
    el('progress').value = data.checked;
    const status = scanning ? 'Đang quét ' + data.probeBaud + ' baud · ID ' + data.probeId :
      data.state === 'found' ? (data.angle === null ? 'Góc hiện tại chưa được xác nhận.' : 'Đã nhận góc từ servo.') :
      data.state === 'missing' ? 'Quét xong. Chưa có phản hồi hợp lệ.' : 'Sẵn sàng quét.';
    if (status !== lastState) el('status').textContent = lastState = status;
    el('scan').disabled = scanning;
    el('pos').disabled = el('test').disabled = scanning;
  } catch {
    lastState = undefined;
    el('status').textContent = 'Mất kết nối với ESP8266.';
    el('scan').disabled = el('pos').disabled = el('test').disabled = true;
  } finally { busy = false; }
}
el('scan').onclick = () => refresh('/api/scan', 'POST');
function manualPath(action) {
  const args = new URLSearchParams({id: el('manual-id').value, baud: el('manual-baud').value});
  if (action === 'test') args.set('angle', el('target').value);
  refresh('/api/' + action + '?' + args, 'POST');
}
el('pos').onclick = () => {
  if (el('manual-id').reportValidity()) manualPath('pos');
};
el('manual').onsubmit = event => {
  event.preventDefault();
  manualPath('test');
};
refresh();
setInterval(refresh, 700);
</script></html>
)HTML";

void setServoBaud(uint32_t baud) {
  servoBus.end();
  servoBus.begin(baud, EspSoftwareSerial::SWSERIAL_8N1, kDataPin, kDataPin, false, 64);
  servoBus.enableIntTx(false);
  servoBus.enableTx(false);
}

void transmit(uint8_t* packet, size_t size) {
  packet[size - 1] = 0;
  for (size_t index = 2; index < size - 1; ++index) packet[size - 1] ^= packet[index];
  while (servoBus.available()) servoBus.read();
  servoBus.enableTx(true);
  servoBus.write(packet, size);
  servoBus.enableTx(false);
}

bool query(uint8_t id, bool direct, int16_t& angle) {
  constexpr uint8_t kPositionAddress = 0x2A;
  const uint8_t payloadSize = direct ? 2 : 18;
  const uint8_t replySize = payloadSize + 8;
  uint8_t request[] = {
    0xFA, 0xAF, id, uint8_t(direct ? 0x0F : 0x09),
    uint8_t(direct ? kPositionAddress : 0), uint8_t(direct ? payloadSize : 0),
    uint8_t(direct ? 0 : 1), 0
  };
  transmit(request, sizeof(request));

  uint8_t reply[26];
  uint8_t length = 0;
  const uint32_t started = millis();
  while (millis() - started < 45) {
    if (!servoBus.available()) {
      yield();
      continue;
    }
    const uint8_t byte = servoBus.read();
    if (length == 0 && byte != 0xFD) continue;
    if (length == 1 && byte != 0xDF) {
      length = byte == 0xFD ? 1 : 0;
      continue;
    }
    reply[length++] = byte;
    if (length != replySize) continue;

    uint8_t checksum = 0;
    for (uint8_t index = 2; index < replySize - 1; ++index) checksum ^= reply[index];
    if (reply[2] == id && reply[3] == 0 && reply[4] == kPositionAddress &&
        reply[5] == payloadSize && reply[6] == 1 && reply[replySize - 1] == checksum) {
      angle = static_cast<int16_t>(reply[7] | (uint16_t(reply[8]) << 8));
      return true;
    }
    length = 0;
  }
  return false;
}

bool readPosition(uint8_t id, int16_t& angle) {
  return query(id, true, angle) || query(id, false, angle);
}

void sendStatus() {
  const char* label = "idle";
  switch (state) {
    case State::scanning: label = "scanning"; break;
    case State::found: label = "found"; break;
    case State::missing: label = "missing"; break;
    case State::idle: break;
  }
  String json;
  json.reserve(160);
  json = F("{\"state\":\"");
  json += label;
  json += F("\",\"id\":");
  json += servoId ? String(servoId) : String(F("null"));
  json += F(",\"baud\":");
  json += servoId ? String(servoBaud) : String(F("null"));
  json += F(",\"angle\":");
  json += positionValid ? String(position / 10.0, 1) : String(F("null"));
  json += F(",\"checked\":");
  json += checked;
  json += F(",\"total\":");
  json += kBaudCount * kMaxId;
  json += F(",\"probeBaud\":");
  json += kBauds[baudIndex];
  json += F(",\"probeId\":");
  json += probeId;
  json += '}';
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", json);
}

void startScan() {
  if (state == State::scanning) return;
  servoId = 0;
  servoBaud = 0;
  positionValid = false;
  baudIndex = 0;
  probeId = 1;
  checked = 0;
  setServoBaud(kBauds[baudIndex]);
  state = State::scanning;
}

void scanNextId() {
  ++checked;
  if (readPosition(probeId, position)) {
    servoId = probeId;
    servoBaud = kBauds[baudIndex];
    positionValid = true;
    state = State::found;
    return;
  }
  if (probeId < kMaxId) {
    ++probeId;
  } else if (baudIndex + 1 < kBaudCount) {
    ++baudIndex;
    probeId = 1;
    setServoBaud(kBauds[baudIndex]);
  } else {
    state = State::missing;
  }
}
bool readNumber(const char* key, long low, long high, long& result) {
  const String value = server.arg(key);
  const char* start = value.c_str();
  char* end;
  result = strtol(start, &end, 10);
  return end != start && *end == '\0' && low <= result && result <= high;
}

void handleManual(bool move) {
  if (state == State::scanning) {
    server.send(409, "text/plain", "Scan in progress");
    return;
  }
  long id, baud, degrees = 0;
  if (!readNumber("id", 1, kMaxId, id) ||
      !readNumber("baud", kBauds[kBaudCount - 1], kBauds[0], baud) ||
      (move && !readNumber("angle", -30, 30, degrees))) {
    server.send(400, "text/plain", "Invalid ID, baud or angle");
    return;
  }
  bool supportedBaud = false;
  for (const uint32_t rate : kBauds) {
    if (rate == static_cast<uint32_t>(baud)) supportedBaud = true;
  }
  if (!supportedBaud) {
    server.send(400, "text/plain", "Unsupported baud");
    return;
  }

  setServoBaud(baud);
  positionValid = false;
  servoId = 0;
  servoBaud = 0;
  state = State::idle;
  if (move) {
    uint8_t torque[] = {0xFA, 0xAF, uint8_t(id), 0, 0x24, 1, 1, 1, 0};
    transmit(torque, sizeof(torque));
    delay(25);
    const uint16_t target = static_cast<uint16_t>(degrees * 10);
    uint8_t goal[] = {0xFA, 0xAF, uint8_t(id), 0, 0x1E, 4, 1,
                      uint8_t(target), uint8_t(target >> 8), 100, 0, 0};
    transmit(goal, sizeof(goal));
  } else if (readPosition(id, position)) {
    servoId = id;
    servoBaud = baud;
    positionValid = true;
    state = State::found;
  }
  sendStatus();
}
}  // namespace

void setup() {
  setServoBaud(kBauds[0]);

  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  WiFi.softAP("RS306-Test", "12345678");
  server.on("/", HTTP_GET, [] { server.send_P(200, "text/html; charset=utf-8", kPage); });
  server.on("/api/status", HTTP_GET, sendStatus);
  server.on("/api/scan", HTTP_POST, [] { startScan(); sendStatus(); });
  server.on("/api/pos", HTTP_POST, [] { handleManual(false); });
  server.on("/api/test", HTTP_POST, [] { handleManual(true); });
  server.begin();
}

void loop() {
  server.handleClient();
  if (state == State::scanning) scanNextId();
}
