- source /Users/dangtinhvu/esp/v5.5.1/esp-idf/export.sh
- ls /dev/cu.*
- idf.py build
- ```idf.py -p /dev/cu.usbmodem21101 flash monitor```
- ```idf.py -p /dev/cu.usbmodem1101  flash monitor```
- ```idf.py -p /dev/cu.usbmodem21201 flash monitor```
## Note
- Octal Mode PSRAM

---



# Robot8DOF / es32c28p — RS306MD scanner, angle zero and IMU tilt, ESP-IDF

Standalone ESP-IDF 5.2+ project for ES3C28P (ESP32-S3). No Arduino, no
PlatformIO Arduino, no external managed components.

## Build

With an installed and exported ESP-IDF 5.2 or newer:

    cd robot8dof/es32c28p
    idf.py set-target esp32s3
    idf.py build
    idf.py -p /dev/cu.usbmodemXXXX flash monitor

Replace the port with the actual port shown by `ls /dev/cu.*` on macOS,
or `ls /dev/ttyACM* /dev/ttyUSB*` on Linux. If native USB console is
unavailable, adjust the console in menuconfig.

## Hardware

| Function | GPIO |
| --- | --- |
| 74HC126 DIR / active-high OE | 2 |
| UART1 TX | 3 |
| UART1 RX | 14 |
| LCD SPI MOSI/MISO/SCLK | 11/13/12 |
| LCD CS/DC/backlight | 10/46/45 |
| FT6336G SDA/SCL/reset/interrupt | 16/15/18/17 |
| MPU6050 SDA/SCL (shared I2C) | 16/15 |

LCD ILI9341V, landscape 320 x 240 (LVGL rotation 90 in the reference AIO display driver; MADCTL 0xE8). LCD hardware reset shares ESP32-S3 EN; software
reset is used instead. Touch address 0x38. GPIO17 is not required in the
polling implementation. LCD and touch pinout verified against LCDWIKI's
ES3C28P specification; orientation/inversion and touch mapping checked against the local
`esp-idf-code/play-youtube` project and its `esp-aio-2-8` display driver.
Touch uses native portrait coordinates, swaps X/Y and mirrors the new X for landscape rotation 90 (x = 319 - raw_y, y = raw_x). Touch transform, LCD MADCTL/inversion and baud are in main/board.h.

Servo serial 115200 8N1. DIR high only during transmission; release on
UART TX completion. 74HC126 should operate at 3.3 V, with common ground
between board and servo power. Verify RX never exceeds the ESP32
logic voltage. GPIO3 is a strapping pin; external circuitry must not
force an unintended boot configuration. A 10k pulldown on DIR is
recommended if it is connected directly to active-high OE and no
existing pulldown is present, so the bus stays released during reset.

## MPU6050 tilt
Connect SDA to GPIO16, SCL to GPIO15 and common ground. Use a suitable
3.3 V supply/logic module (do not pull I2C lines to 5 V). Both touch
(0x38) and IMU share one I2C bus at 100 kHz, so no additional GPIO or
I2C controller is needed. The IMU auto-probes 0x68 and 0x69 and accepts WHO_AM_I 0x68 (MPU6050),
0x70 (MPU6500) and 0x74 (MPU6515), matching the local play-youtube driver.
It wakes the device and configures +/-2g, +/-250 deg/s; on the latter two
chips, it also configures ACCEL_CONFIG2. Gyros remain enabled for sensor fusion.
The display updates ROLL and PITCH automatically about 5 Hz during
idle and servo operations. IMU samples opportunistically up to 50 Hz
using measured dt; Accelerometer and gyro measurements are fused to estimate
gravity direction (complementary filter). If the sensor is absent
or a read fails, the LCD indicates NO DATA with a diagnostic reason and retries automatically. At startup the USB serial log lists I2C addresses responding on GPIO16/15 (expected touch 0x38, audio codec 0x18, MPU6050 0x68 or 0x69). The IMU log separately reports ACK, WHO_AM_I and register/read errors. NO ACK 68/69 means neither sensor address responded; check power, common ground, SDA/SCL wiring and AD0. WHO AM I 0Xxx means a device responded but its identity was not recognized as one of the three supported IMUs. WAIT STABLE means the sensor initialized but the tilt filter needs a plausible gravity sample.

Roll and pitch refer to the sensor axes (assume +Z up when mounted flat).
If mounted at a different orientation, adjust the axis transform in
main/imu.c before using for robot control. Dynamic acceleration, gyro
bias, and vibration affect the estimate; there is no absolute yaw
heading without an external heading reference. This is an angle monitor,
not a robot balance controller. No automatic servo movement.

## Screen

Four function buttons, three selected-servo motion buttons and SET ID:

- **SCAN ID** (or BOOT as fallback): scan ID 1–127. Each responding ID
  appears as soon as the response passes frame, checksum and payload-ID
  validation. FOUND counts distinct responding IDs, not physical servos.
- **DOC GOC**: read the current angle of every detected servo once.
  Position register 0x2A, length 2, signed little-endian (0.1 degree).
  A reading without a valid response shows --. READ OK reports success count.
- **SCAN GOC**: toggle continuous, read-only angle polling of all found IDs.
  **STOP GOC** pauses polling; SCAN ID also stops polling. IMU remains active,
  and polling pauses during motion or other servo actions.
- **SET 0**: tap an ID tile to select the servo, then press SET 0. The
  controller reads a fresh actual angle and uses it as that servo's
  relative zero (matching the ESP8266 /api/zero implementation).
  Only a single detected servo is automatically selected. If the zero read
  fails, its earlier offset is not changed.
  **It does not rotate the servo to zero or write its internal calibration.**
  Offsets are stored independently per ID in ESP32 NVS and restored on boot.
  If NVS is unavailable, the display reports RAM ONLY. Recalibrate if
  changing a servo, horn or neutral pose. The old firmware stored offsets
  only in RAM, so the first upgrade requires taking the eight zeros again.
- **0**, **+30**, **-30**: unloaded servo test moves relative to the selected
  servo's SET 0 reference (not a relative increment from the current angle).
  Select a scanned ID and SET 0 first. Only that ID receives commands. The
  controller reads the present angle, configured angle limits, and torque
  state before any write. It rejects faults, movement greater than 65 degrees,
  invalid limits and any servo whose initial torque is not confirmed OFF.
  A move enables torque, verifies goal/time (one second), then releases torque
  and reads back the actual angle. BOOT during motion requests early release.
  If torque OFF cannot be verified, other actions remain blocked while it retries;
  disconnect servo power if RELEASE FAILED is displayed. Keep the robot supported
  and use one unloaded servo with a clear movement path when testing.
- **SET ID**: after scanning one physically connected, unloaded servo, select
  it, open SET ID, adjust the new ID (1–127) and confirm LUU FLASH. BOOT
  can cancel editing or the read-only preflight scan, but not a Flash write.
  A fresh full-bus scan must find only the old ID; duplicate physical servos
  with the same ID cannot be detected reliably, so physically disconnect all
  other servos. The code verifies torque OFF, writes the ID register, checks
  the new and old addresses, sends the separate Flash-save and reboot packets
  with a wait between them, and performs a full scan again. Do not turn off
  servo power during the Flash write. A power-cycle and a fresh SCAN ID are
  recommended to confirm persistent storage on actual RS306MD hardware.
  The zero references for the old and new ID are cleared after the change
  attempt; recalibrate with SET 0 before motion.
- Each tile shows the responding ID and its angle in degrees. Z means
  relative zero is set; the displayed angle is measured angle minus offset.
  Without Z it displays the raw servo position in degrees.
- More than 8 IDs: tap the page indicator to see remaining IDs.
- A scan may take about 7–10 seconds with many absent IDs.
- SCAN ID, DOC GOC, SCAN GOC and SET 0 use read-only UART commands.
  Only an explicit motion-button press may enable torque or write goal/time RAM.
  Boot and emergency-stop paths may send torque OFF to the expected IDs.
  Only confirmed SET ID may write the ID register and trigger Flash-save/reboot.
  No ROM angle calibration or motion at boot. Duplicate IDs can
  interfere and cannot be identified individually; test one unloaded servo first.

Read request format (FA AF ID 0F ADDR LEN 00 XOR), position register,
Goal Position/Time (0x1E) and Torque Enable (0x24) match the existing
DuckMini_ESP8266.ino and Futaba RS303MR/RS304MD family manual.
Protocol is RS30x-compatible; actual RS306MD hardware has not been tested
in this environment.

## AI diagnostic and telemetry

After scanning IDs 1–8 the page line shows **AI MODE >**. The map follows
the physical photo `id servo.png`, LCD-facing direction as forward:
FL yaw/pitch 7/6, FR 5/2, RL 4/1, RR 8/3.

- **CAL 8 ZERO** captures all eight present angles when the robot is in its
  neutral standing pose; all eight reads must succeed before the local zero
  table is saved to ESP32 NVS. No servo writes.
- **TEST AI** reads the eight measured angles and IMU, calculates the
  deterministic PPO actor and original simulation gait residual, and
  displays measured > proposed angles. It does not move a servo, turn on
  torque, or change an ID. STOP AI or BOOT exits diagnostics.
- The saved walk model uses a previous Draft CAD hash. The physical motor
  signs and IMU mounting transform are not confirmed. The AI screen shows
  CAD OLD. Signs and IMU orientation require explicit physical confirmation;
  the bounded supervised test below is not a validated hardware policy.
- Local USB emits AI_DATA JSON. Wi-Fi/MQTT telemetry is publish-only, via
  `Robot telemetry` in menuconfig: default broker
  `mqtt://myoupip.com:1883`, topic `robot8dof/spider/telemetry`.
  No MQTT subscriptions or remote motor commands. The broker is plaintext
  MQTT, so use only a trusted network or configure secure transport later.
- Python collector: `SpiderMech_RS306_8DOF_V8/training/collect_robot.py`.
  Logs can be used to check sampling period, calibration and model mismatch,
  not as verified real-world PPO rollouts. MQTT accepts no control commands.

## Host tests

    cc -std=c11 -Wall -Wextra -Werror -I main main/protocol.c main/angle.c tests/test_protocol.c -o /tmp/rs_protocol_test
    /tmp/rs_protocol_test
    cc -std=c11 -Wall -Wextra -Werror -I main main/tilt.c tests/test_tilt.c -lm -o /tmp/tilt_test
    /tmp/tilt_test

Covers IDs 1–127, expected outgoing bytes, reply framing, TX echo, noise,
truncated response, wrong payload and checksum; signed angle decoding, independent RAM zero offsets, motion packet bytes,
ID-change/Flash-save/reboot packet bytes, fault flags and relative target checks. Tilt tests cover level, signed roll/pitch, gyro prediction, free-fall and stale sample handling. Does not test actual UART, I2C,
LCD, touch or hardware. Hardware behavior must be verified on the actual board after flashing.

References:
- https://www.lcdwiki.com/res/ES3C28P/ES3C28P_ES2N28P_Specification_V1.0.pdf
- https://github.com/BruceDevices/firmware/tree/main/boards/ES3C28P

MPU6050 register map: https://invensense.tdk.com/wp-content/uploads/2015/02/MPU-6000-Register-Map.pdf

## Guarded experimental AI WALK

- After all eight IDs respond, use AI MODE > CAL 8 ZERO in the neutral stance,
  then AI WALK. Support the body with a stable stand, keeping feet and fingers
  clear. Boot sends torque OFF to the eight expected IDs. Always have an
  independent servo power cutoff; software cannot stop a servo if communication
  or power electronics fail.
- On the setup page, select a joint and tap JOG +5 to pulse raw positive by
  five degrees and return to zero before torque OFF. Compare the displayed
  positive simulation motion: all yaw CCW from above; pitch FL/RR foot DOWN,
  FR/RL foot UP. Tap SIGN + if the observed direction matches, SIGN - if opposite.
  Tap the selected sign again to clear it. Calibrate the IMU in two poses as
  described below. Confirmed servo signs default to the user profile and edits
  are stored in NVS; CAL 8 ZERO does not reset signs. IMU frame calibration is also stored in NVS after each successful pose;
  CAL 8 ZERO and reboot retain it. Only recalibrate if the sensor mounting
  changes or the stored rotation fails validation. Changing a servo ID invalidates the
  signs for affected IDs; reconfirm after mechanical changes.
- The IMU may be mounted flat underneath the body, including inverted Z. Place
  the upright body level on a stable support, hold still for at least a second,
  then tap IMU LEVEL in the AI WALK screen. This captures a level reference and
  transforms sensor gravity/gyro into a provisional body frame; BODY IMU now
  reports tilt relative to that reference. LIFT TEST and JOG +5 require it.
  For FLOOR TEST, gently raise only the LCD-facing end 12–35 degrees (no roll),
  hold still for a second, tap IMU FRONT, then return the body level. The two
  poses establish body +X forward, +Y left, +Z up, even with upside-down sensor.
  Both completed poses are persisted to NVS; no repeated calibration on reboot.
  IMU RECAL repeats the first pose, requiring FRONT again. Never calibrate while tilted, moving, or upside
  down as a robot. The existing ~20° tilt cutoff remains relative to calibrated
  upright level; front-axis assignment assumes the user raises the correct end.
- LIFT TEST is allowed with provisional signs, only with the body supported and
  all feet clear. FLOOR TEST requires all eight explicit sign confirmations and
  both IMU calibration poses. It remains a supervised small-amplitude test, not autonomous
  locomotion. Support the body so torque release cannot drop it abruptly.
- At startup every expected servo must respond, report torque OFF, accept both
  edges of the +/-8 degree envelope, and be within +/-3 degrees of the saved zero.
  Preload present positions before enabling torque. During motion: at most 2 deg
  per control update, slow ~180ms target interval, 400ms timing cutoff, 12s max
  duration, +/-12 deg measured-motion cutoff, tracking error >5 deg or nearly
  stationary with >=3 deg error for three successive samples, severe error >10
  deg, valid reply/fault flags, verified goal writes and IMU tilt ~20 deg cutoff.
  STOP AI or BOOT stops. Release all armed joints, verify OFF, retry and warn to
  cut servo power if unverifiable. Thresholds are conservative initial values,
  only host-tested; they are NOT current/temperature protection or a certified
  hardware emergency stop. Do not intentionally jam a powered servo for testing.
- Active samples include mode walk_lift or walk_floor, read_only=false,
  action_applied=true, actual q before the newly verified goal, limited target,
  signs, IMU and period. A walk_stop event records stop reason. The collector
  accepts both diagnostics and motion; no automatic PPO training on physical
  trajectories or automatic ESP32 policy deployment.

Host guard test:

    cc -std=c11 -Wall -Wextra -Werror -I main main/walk_guard.c tests/test_walk_guard.c -lm -o /tmp/walk_guard_test
    /tmp/walk_guard_test

## LAN web dashboard (máy tính cùng Wi-Fi)

ESP32 phục vụ `http://<IP-trên-màn-hình>` khi có IP Wi-Fi. Không cần MQTT để
mở web hoặc thu dữ liệu LAN. Web có hướng dẫn thực tế từng bước và điều khiển
1. Quét ID, đọc góc, CAL 8 ZERO ở tư thế neutral. 2. Mở AI WALK, IMU LEVEL trên
thân ngang giữ yên, IMU FRONT khi đầu LCD nâng 12–35°, đưa về ngang. 3. JOG +5
và chọn dấu từng ID khi thân kê cao; 4. TEST AI, LIFT TEST, FLOOR TEST, STOP.
Các điều kiện an toàn, thời gian và giới hạn servo không thay đổi.

- Mở web ở máy cùng Wi-Fi, nhấn **Yêu cầu điều khiển**, sau đó chạm địa chỉ IP
  góc trên phải màn hình ES32C28P khi nhện không chạy. Không nhập PIN. Một phiên
  trình duyệt được cấp quyền 15 phút, chạm IP lần nữa để thu hồi; yêu cầu pending
  hết hạn sau 45 giây. Không chuyển tiếp port 80 ra Internet. Chỉ dùng mạng tin
  cậy: HTTP nội bộ không mã hoá, người dùng phải xác nhận đúng phiên yêu cầu.
- Khi chạy qua web, heartbeat quá 2,2 giây hoặc hết quyền sẽ chặn / dừng motion;
  STOP, BOOT và công tắc nguồn servo vật lý vẫn cần thiết. Phiên web không cho
  ghi ID/Flash servo hoặc gửi góc tùy ý. Mọi command chỉ vào queue rồi xử lý
  trên main task, không ghi UART từ HTTP task. `dashboard.html` chứa UI và hướng
  dẫn; `lan_web.c` quản lý HTTP, cấp quyền, ring buffer 20 bản ghi. Đọc dữ liệu
  thụ động mỗi ~500ms khi đủ 8 ID, 8 mốc 0, không bận thao tác (scan góc riêng
  dùng trạng thái góc trực tiếp); trong TEST/WALK dùng tốc độ telemetry hiện có.
- HTTP `GET /api/telemetry?boot=<boot>&after=<seq>` trả về boot, seq, trạng thái,
  frames. Python đọc bằng `--http <IP>`, không tham gia phiên điều khiển. MQTT
  vẫn publish-only. Không chạy nhiều collector vào cùng một file.
- Firmware web cần app partition `SINGLE_APP_LARGE` (1500K); vẫn giữ NVS 0x9000
  / 0x6000, PHY 0xf000, app factory 0x10000. Phải flash đầy đủ bootloader +
  partition table + app bằng `idf.py flash`, không chỉ `app-flash` lần nâng cấp này.
  Không erase flash/NVS. Kiểm tra boot, địa chỉ IP, web và thử ngắt heartbeat
  *trên giá đỡ* trước khi dùng FLOOR TEST. Chưa nghiệm thu phần cứng.
