#include <Arduino.h>
#include <SoftwareSerial.h>
#include <stdlib.h>
#include <string.h>
#include <util/atomic.h>

constexpr uint8_t kDataPin = 4;
constexpr uint8_t kMaxServoId = 127;
constexpr long kScanBauds[] = {115200, 76800, 57600, 38400, 28800, 19200, 14400, 9600};
uint8_t servoId = 1;
long servoBaud = kScanBauds[0];
SoftwareSerial servoBus(kDataPin, kDataPin);

void sendPacket(uint8_t flags, uint8_t address, const uint8_t* data, uint8_t size, uint8_t count = 1, bool listen = true) {
  const uint8_t header[] = {0xFA, 0xAF, servoId, flags, address, size, count};
  uint8_t checksum = 0;

  servoBus.stopListening();
  digitalWrite(kDataPin, HIGH);
  pinMode(kDataPin, OUTPUT);
  for (uint8_t index = 0; index < sizeof(header); ++index) {
    servoBus.write(header[index]);
    if (index >= 2) checksum ^= header[index];
  }
  for (uint8_t index = 0; count != 0 && index < size; ++index) {
    servoBus.write(data[index]);
    checksum ^= data[index];
  }
  servoBus.write(checksum);
  pinMode(kDataPin, INPUT_PULLUP);
  if (listen) servoBus.listen();
}

enum class Reply { valid, shortPacket, invalid };

Reply queryPosition(int16_t& position, uint8_t& received, bool direct = false) {
  // The status block starts at 0x2A, with a signed position in tenths of a degree.
  constexpr uint8_t kStatusSize = 18;
  const uint8_t payloadSize = direct ? 2 : kStatusSize;
  const uint8_t packetSize = 8 + payloadSize;
  uint8_t reply[8 + kStatusSize];
  received = 0;
  Serial.flush();
  if (direct) {
    sendPacket(0x0F, 0x2A, nullptr, payloadSize, 0);
  } else {
    sendPacket(0x09, 0, nullptr, 0);
  }
  const unsigned long started = millis();
  while (received < packetSize && millis() - started < 45) {
    const int value = servoBus.read();
    if (value >= 0) reply[received++] = static_cast<uint8_t>(value);
  }

  if (received < packetSize) return Reply::shortPacket;

  uint8_t checksum = 0;
  for (uint8_t index = 2; index < packetSize - 1; ++index) {
    checksum ^= reply[index];
  }
  if (reply[0] != 0xFD || reply[1] != 0xDF || reply[2] != servoId ||
      reply[3] != 0 || reply[4] != 0x2A || reply[5] != payloadSize ||
      reply[6] != 1 || reply[packetSize - 1] != checksum) {
    return Reply::invalid;
  }

  position = static_cast<int16_t>(reply[7] | (uint16_t(reply[8]) << 8));
  return Reply::valid;
}

void printPosition(int16_t position) {
  Serial.print(F("POS "));
  Serial.println(position / 10.0, 1);
}

void readPosition() {
  int16_t position;
  uint8_t received;
  Reply result = queryPosition(position, received, true);
  if (result != Reply::valid) result = queryPosition(position, received);
  switch (result) {
    case Reply::valid:
      printPosition(position);
      break;
    case Reply::shortPacket:
      Serial.print(F("ERR timeout/short reply, bytes="));
      Serial.println(received);
      break;
    case Reply::invalid:
      Serial.println(F("ERR invalid reply"));
      break;
  }
}

void scanServo() {
  const uint8_t previousId = servoId;
  const long previousBaud = servoBaud;
  for (const long baud : kScanBauds) {
    servoBaud = baud;
    servoBus.begin(servoBaud);
    Serial.print(F("SCAN "));
    Serial.println(servoBaud);
    uint16_t idsWithData = 0;
    for (uint8_t id = 1; id <= kMaxServoId; ++id) {
      servoId = id;
      int16_t position;
      uint8_t received;
      const Reply direct = queryPosition(position, received, true);
      const bool gotDirectBytes = received > 0;
      if (direct == Reply::valid || queryPosition(position, received) == Reply::valid) {
        Serial.print(F("FOUND id="));
        Serial.print(servoId);
        Serial.print(F(" baud="));
        Serial.println(servoBaud);
        printPosition(position);
        return;
      }
      if (gotDirectBytes || received > 0) ++idsWithData;
    }
    Serial.print(F("RX IDs with bytes: "));
    Serial.println(idsWithData);
  }

  servoId = previousId;
  servoBaud = previousBaud;
  servoBus.begin(servoBaud);
  Serial.println(F("NOT FOUND"));
}

void tracePositionRequest(bool direct) {
  // Nano D4 is PD4. Timer1 at 16 MHz / 8 gives 0.5 us per tick.
  constexpr uint8_t kMaxEdges = 96;
  constexpr uint16_t kWindowTicks = 40000;
  uint16_t edges[kMaxEdges];
  uint8_t count = 0;
  bool initialHigh;
  Serial.flush();

  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    if (direct) {
      sendPacket(0x0F, 0x2A, nullptr, 2, 0, false);
    } else {
      sendPacket(0x09, 0, nullptr, 0, 1, false);
    }
    TCNT1 = 0;
    uint8_t previous = PIND & _BV(PD4);
    initialHigh = previous != 0;
    uint16_t ticks;
    do {
      const uint8_t level = PIND & _BV(PD4);
      ticks = TCNT1;
      if (level != previous) {
        edges[count++] = ticks;
        previous = level;
      }
    } while (ticks < kWindowTicks && count < kMaxEdges);
  }
  servoBus.listen();

  Serial.print(direct ? F("TRACE 0F") : F("TRACE 09"));
  Serial.print(F(" initial="));
  Serial.print(initialHigh ? F("HIGH") : F("LOW"));
  Serial.print(F(" edges="));
  Serial.println(count);
  if (count > 0) {
    Serial.print(F("EDGE ticks (0.5 us):"));
    for (uint8_t index = 0; index < count; ++index) {
      Serial.print(' ');
      Serial.print(edges[index]);
    }
    Serial.println();
  }
}

void runCommand(const char* command) {
  if (strcmp(command, "trace") == 0) {
    tracePositionRequest(true);
    tracePositionRequest(false);
    return;
  }
  if (strcmp(command, "scan") == 0) {
    scanServo();
    return;
  }
  if (strcmp(command, "pos") == 0) {
    readPosition();
    return;
  }
  if (strcmp(command, "on") == 0 || strcmp(command, "off") == 0) {
    const uint8_t torque = strcmp(command, "on") == 0;
    sendPacket(0, 0x24, &torque, 1);
    Serial.println(F("SENT"));
    return;
  }

  char* end;
  const long degrees = strtol(command, &end, 10);
  if (end == command || *end != '\0' || degrees < -30 || degrees > 30) {
    Serial.println(F("Use: scan, pos, trace, on, off, or -30..30"));
    return;
  }

  const uint16_t position = static_cast<uint16_t>(degrees * 10);
  const uint8_t target[] = {
    static_cast<uint8_t>(position), static_cast<uint8_t>(position >> 8), 100, 0
  };  // Move in 100 steps of 10 ms.
  sendPacket(0, 0x1E, target, sizeof(target));
  Serial.println(F("SENT"));
}

void setup() {
  pinMode(kDataPin, INPUT_PULLUP);
  TCCR1A = 0;
  TCCR1B = _BV(CS11);
  servoBus.begin(servoBaud);
  Serial.begin(115200);
  Serial.println(F("RS306 ready: scan, pos, trace, on, off, or -30..30"));
}

void loop() {
  static char command[16];
  static uint8_t length = 0;
  static bool overflow = false;
  while (Serial.available()) {
    const char input = Serial.read();
    if (input == '\n' || input == '\r') {
      if (overflow) {
        Serial.println(F("ERR command too long"));
      } else if (length > 0) {
        command[length] = '\0';
        runCommand(command);
      }
      length = 0;
      overflow = false;
    } else if (length < sizeof(command) - 1) {
      command[length++] = input;
    } else {
      overflow = true;
    }
  }
}
