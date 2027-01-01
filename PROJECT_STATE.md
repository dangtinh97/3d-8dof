# SpiderMech — trạng thái chuyển máy (2027-01-01)

Đọc `AGENTS.md` trước. Mục tiêu: nhện 4 chân/8 khớp RS306MD + ES3C28P ESP32-S3 + MPU6050, học trong MuJoCo/PPO trên máy tính, thử nghiệm sim-to-real an toàn. Không thay CAD trong đợt firmware này.

## Nguồn và môi trường

- Firmware: `es32c28p/`, ESP-IDF v5.5.1, target `esp32s3`. `README.md` có quy trình chi tiết, `main/robot_map.h` và `id servo.png` có map (7,6,5,2,4,1,8,3), hướng tiến là mặt màn hình.
- Python: `SpiderMech_RS306_8DOF_V8/training/`; có `README.md`, `requirements.txt`, `run_live.py`, `collect_robot.py`, `train.py`, `play.py`, `export_esp32.py`, `test_esp32_export.py`; checkpoint gốc `walk/policy.zip`. Python 3.12 + venv, PyTorch 2.15.0 (2.16.0 gây lỗi Xbyak trong môi trường Mac hiện tại), MuJoCo 3.17.0, SB3 2.9.2. Không copy `.venv` giữa máy.

```sh
cd SpiderMech_RS306_8DOF_V8/training
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run_live.py --view
```

Mac: `--view` dùng mjpython; nếu máy khác không có mjpython, chạy không có --view và mở viewer riêng bằng Python phù hợp OS. PPO tiếp tục từ checkpoint gốc, 65536 bước mặc định. Sau khi training hoàn tất, MQTT vẫn ghi realtime đến Ctrl+C. Mỗi lần chạy tạo `runs/live_*/robot.jsonl`, `simulation/policy.zip`, `simulation/evaluation.json`, `live.zip`. Các file run, logs và .venv bị gitignore; chuyển dữ liệu log/checkpoint cần thiết riêng sang máy kia. Chỉ thu dữ liệu thì chạy `.venv/bin/python collect_robot.py --mqtt --out logs/bench.jsonl`. MQTT URI `mqtt://myoupip.com:1883`, topic `robot8dof/spider/telemetry`. Không điều khiển servo từ xa.

## Build/nạp ES32C28P

Trên máy có ESP-IDF 5.5.1, kích hoạt môi trường ESP-IDF theo đường dẫn cài thực tế (`source .../export.sh`, Windows dùng export.bat/PowerShell tương ứng). Nếu mới clone, đặt target và cấu hình Wi-Fi ở `Robot telemetry` trong menuconfig:

```sh
cd es32c28p
idf.py set-target esp32s3 # chỉ lần đầu hoặc sai target
idf.py menuconfig
idf.py build
idf.py -p <PORT> flash
```

Mac chọn cổng bằng `ls /dev/cu.usbmodem*` (máy hiện tại từng dùng `/dev/cu.usbmodem21201`); Linux thường `/dev/ttyACM*`, Windows COMx. Không hardcode cổng của Mac sang máy khác. `sdkconfig` bị ignore, nhập lại Wi-Fi và MQTT nếu cần, tuyệt đối không đưa mật khẩu vào Git. Nếu môi trường Mac IDF tự chọn Python 3.9 nhưng CMake đã dùng 3.12, kích hoạt venv IDF Python 3.12 trước export. Trong workspace hạn chế quyền tiến trình, `IDF_COMPONENT_MANAGER=0` giúp build offline (dự án chỉ dùng component tích hợp). Không cần tắt component manager trên máy bình thường. Không dùng `fullclean` không cần thiết.

## Trạng thái firmware / kiểm thử

- SCAN ID, DOC GOC, SCAN GOC, SET 0 (NVS), 0/+30/-30 kiểm tra servo riêng, SET ID một servo, IMU và MQTT. Khi quét đúng ID 1..8 hiện AI MODE. CAL 8 ZERO là lấy mốc thực, không quay motor. TEST AI chỉ đọc và tính policy, NO MOVE đúng thiết kế.
- AI WALK: JOG +5 từng khớp có trả về zero, xác nhận SIGN +/- và hiệu chuẩn IMU LEVEL/IMU FRONT, LIFT TEST dưới giá đỡ, FLOOR TEST chỉ mở khi xác nhận đủ. Dấu servo mặc định theo profile JOG thực tế, chỉnh sửa lưu NVS; CAL và reboot không xóa dấu. IMU LEVEL/FRONT lưu NVS nếu hiệu chuẩn thành công và giữ qua CAL/reboot. Thử tối đa 12s, giới hạn mục tiêu +/-8°, 2° mỗi update, tracking error/stall, lỗi UART/servo flags, mất IMU/nghiêng khoảng 20°, timeout, STOP hoặc BOOT. Tắt torque toàn bộ khớp đã arm và xác minh, retry nếu lỗi; boot gửi torque OFF. Kê thân trước flash/test; có ngắt nguồn servo vật lý. Chưa có bảo vệ dòng/nhiệt đã xác minh, không cố ý chặn servo.
- `walk_guard` host test thành công (bao gồm IMU nằm ngang úp ngược và xoay 90°, mất ổn định, ngắt khi nghiêng), collector test đọc frame diagnostic + lift/floor + stop event thành công, lượt PPO 1024 bước trên Mac hoàn thành (0/5 ngã trong mô phỏng). Firmware build target ESP32-S3 thành công, bản gần nhất còn khoảng 4% app partition. Đã xuất và so sánh C actor với PyTorch trước đó.
- **CHƯA xác minh robot thật**: chiều servo, IMU body frame (+X tiến, +Y trái, +Z lên; bo MPU lắp nằm ngang dưới thân), kết nối MQTT broker, thời gian control thực/độ bền/lực tải. Model CAD hash đang khác Draft hiện tại, mô phỏng không mô hình hóa tự va chạm; không coi FLOOR TEST là tự đi hoàn chỉnh. Bản build web `es32c28p/build/es32c28p.bin` được tạo thành công với app partition 1500K (NVS/PHY và offset app giữ nguyên, còn khoảng 31% free). Đã thử `idf.py -p /dev/cu.usbmodem21201 flash` nhưng không mở được serial: `Operation not permitted`. **Chưa xác nhận flash bản web LAN** trong phiên này; cần nạp trực tiếp ở Terminal được cấp quyền USB.
- Khi môi trường chat bị chặn DNS/broker hoặc serial, báo rõ; chạy lệnh trực tiếp terminal nếu cần. Không tự bypass hạn chế quyền thiết bị. `idf.py flash` không cần chạy lại training. Policy mới chỉ được export/nạp sau đánh giá, xác minh đúng CAD/axis/timing.

## Bước tiếp theo trên thiết bị thật

1. Flash firmware mới, scan đủ tám ID. Kê thân chắc trước nạp (khởi động tắt torque). Chạy Mac thu MQTT liên tục trong venv. Kiểm tra màn hình MQTT ON và frame count.
2. CAL 8 ZERO ở tư thế đứng chuẩn. Kê thân nằm ngang để chân lơ lửng, AI WALK -> IMU LEVEL (giữ yên). Không cần xoay MPU đang lắp dưới thân. Để xác minh hướng tiến, nâng đầu màn hình 12–35° không nghiêng sang bên, giữ yên -> IMU FRONT -> đưa về ngang. Chọn từng ID, JOG +5, đối chiếu hướng hiển thị rồi SIGN +/-. Thử LIFT TEST, quan sát dừng an toàn và dữ liệu; không xác nhận dấu khi chưa biết.
3. Sau khi kiểm tra giới hạn cơ khí và nguồn, thử FLOOR TEST có đỡ thân, vùng trống, sẵn công tắc ngắt. Kiểm tra lỗi kẹt/period/target vs measured; hiệu chỉnh mô hình/timing dựa trên log, không trộn telemetry chưa đạt vào PPO rollout.
4. Đưa toàn bộ source mới (kể cả file hiện untracked) vào cơ chế đồng bộ Git của người dùng hoặc copy thư mục; không tự commit/push. Dữ liệu chạy, sdkconfig và khóa riêng không tự đồng bộ. Cập nhật trạng thái này sau mỗi thử thật.

## Web LAN (mốc sau khi người dùng test nhện)

- MQTT ON trên nhện theo người dùng, nhưng log Mac tại thời điểm kiểm tra còn 0 frame. Đã thêm telemetry idle và web server trực tiếp trên ESP32 để không lệ thuộc broker.
- Flash đầy đủ (có bảng phân vùng 1500K), mở IP được in ở góc phải LCD trên máy tính cùng Wi-Fi. Trên web nhấn Yêu cầu điều khiển; chạm IP trên robot để cấp quyền trình duyệt 15 phút, không PIN. Các bước hướng dẫn trực tiếp: scan/zero/IMU/JOG dấu/test/stop. STOP vật lý và heartbeat 2,2s, chống kẹt và giới hạn giữ nguyên. Không tự động điều khiển từ MQTT.
- Mac chạy `.venv/bin/python run_live.py --http <IP> --view` để train song song với LAN. Hoặc `.venv/bin/python collect_robot.py --http <IP> --out logs/bench-lan.jsonl` chỉ ghi dữ liệu. Đã test giả lập LAN collector bỏ trùng, reboot và syntax JS, firmware build đầy đủ. Chưa kiểm chứng server HTTP hay remote motion trên bo thật; không cấp quyền hay chuyển động không có người gần thiết bị giám sát.

## Dấu servo người dùng đã JOG +5 (2027-01-01, ảnh web 12:47)

User đã quan sát và chọn dấu đủ 8 ID trên web. Ghi lại profile `es32c28p/servo_axis_profile.json` để không mất khi chuyển máy/đổi phiên: FL 7−/6+, FR 5−/2−, RL 4−/1+, RR 8−/3−. Tất cả yaw −, pitch trái +, pitch phải −. Đây là lựa chọn do người dùng quan sát; chưa tự xác minh chuyển động vật lý độc lập. Firmware mới dùng profile đó mặc định và lưu chỉnh sửa SIGN +/- vào NVS, CAL/reboot không reset dấu; IMU hiệu chuẩn lưu NVS sau mỗi pose. Không tự bật torque hoặc FLOOR TEST. IMU nằm ngang dưới thân, mặt chip xuống đất. Kiểm tra lại dấu nếu tháo/lắp lại cơ khí.

**Đã xác nhận nhận dữ liệu LAN thật:** kiểm tra log `SpiderMech_RS306_8DOF_V8/training/runs/live_20270101_123554_073574/robot.jsonl` lúc 12:47–12:48 có 1245 records (1083 idle, 101 walk_lift, 33 test, 28 stop events); tất cả nguồn LAN, 26 JOG DONE và 2 WALK TEST DONE, không có lý do fault trong mẫu đó. Dấu trong telemetry trùng profile trên. Chu kỳ lift median 222,59 ms (189,33–244,35 ms), khác đáng kể model 20 ms; chỉ là slow test, cần hiệu chỉnh sim-to-real. Tại thời điểm đọc các frame còn axes_confirmed=false, cần xác nhận IMU FRONT trước FLOOR TEST. Log vẫn đang tăng, số trên là snapshot.

**Mốc lưu dấu tự động:** `robot_default_signs` trùng profile người dùng. `calibration_load_signs` / `calibration_save_signs` lưu NVS key `sign_v1` độc lập mốc zero; đổi ID xóa dấu ID liên quan. UI bấm cùng dấu không xóa lựa chọn. IMU LEVEL/FRONT hiệu chuẩn một lần rồi lưu NVS; RECAL khi đổi gá/cảm biến. Chưa nghiệm thu lưu NVS trên bo thật.

**Mốc giữ IMU:** `calibration_load_imu` / `calibration_save_imu` lưu ma trận chuyển trục có kiểm tra hữu hạn, chuẩn trực giao và tay phải (`imu_v1`) sau mỗi pose LEVEL/FRONT thành công. Không reset khi CAL 8 ZERO/reboot. Lần đầu nâng firmware cần lấy hai pose để lưu; về sau chỉ RECAL nếu đổi gá IMU hoặc dữ liệu lỗi. Tilt guard so với mốc đã lưu và freshness/gyro vẫn hoạt động; chưa kiểm thử lưu NVS vật lý.

## Sim-to-real đã bắt đầu học (12:55–13:00)

- Đã có 51 frame FLOOR TEST đủ axes_confirmed=true, 47 cặp liền kề hợp lệ, không có stop fault trong snapshot. Chu kỳ giữa cặp median 227.881 ms; profile ước lượng đáp ứng góc per-ID từ dữ liệu, không có đo torque/current, vận tốc/dịch chuyển thân hay reward ngoài đời.
- FreeCAD xuất sang `training/runs/sim2real_current/cad/` từ `Draft.FCStd` hiện tại, hash khớp, mass ước tính 0.458kg; mô hình va chạm/điểm tiếp xúc/joint anchor vẫn đơn giản và gần đúng. `SPIDER_SIM_OUT` cho phép xuất riêng không đè scene cũ.
- `train_sim2real.py` học bằng MuJoCo chu kỳ thực và target/phase/slew theo firmware (+/-8°, 2° mỗi update, 12s), domain randomize đáp ứng góc/ma sát, không điều khiển vật thật. Candidate `learn_01/candidate.zip` sau 8192 bước, chọn checkpoint 6144: 0/5 ngã, tiến trung bình 16.18mm/12s (trước 15.65mm), lệch ngang 0.203mm (trước 1.541mm). Đây chỉ là mô phỏng; đã export candidate riêng `learn_01/candidate_export/`, test C 200 actor / 300 bước / 300 bounded command vector thành công. Chưa copy vào firmware active hoặc flash. Xem bằng `.venv/bin/mjpython play_sim2real.py runs/sim2real_current/learn_01`.
- Lượt `learn_02` chạy 32768 bước từ checkpoint gốc, không phải tiếp nối `learn_01`; báo cáo cùng seed cho candidate 0/5 ngã, 15.68mm tiến và 6.00mm lệch ngang/12s, kém hơn baseline về tiến và lệch ngang dù reward cao hơn. Không dùng làm candidate triển khai.
- Tiếp tục đúng chuỗi từ `learn_01/candidate.zip`: `learn_03` chạy 16384 bước với cùng log FLOOR TEST (47 cặp, median 227.881ms; CAD hash khớp Draft). Checkpoint được chọn ở bước 6144. So sánh seed 301–305: candidate 0/5 ngã, tiến 17.08mm/12s, lệch ngang 1.55mm; baseline 0/5, tiến 16.18mm, lệch ngang 0.20mm. Kết quả tiến tăng khoảng 0.90mm nhưng lệch ngang tăng; đây là cải thiện mô phỏng nhỏ, chưa đủ căn cứ xem là policy tốt hơn toàn diện. Run ở `training/runs/sim2real_current/learn_03/`; chưa export sang firmware hay flash. Muốn tiếp tục học nên tăng trọng số phạt lệch ngang/đánh giá đa seed trước khi chọn candidate mới. Mọi kết quả vẫn mô phỏng, chưa xác minh hardware.
- Đã thử tiếp hai mức phạt lệch ngang trong run tách biệt: `learn_04` (4.0, 16384 bước) và `learn_05` (2.5, 16384 bước), đều resume từ `learn_03/candidate.zip`. So seed 301–305, lần lượt đạt tiến 6.77/14.03mm, lệch ngang 1.60/2.54mm, 0/5 ngã; cả hai kém `learn_03` về tiến và không cải thiện lệch ngang một cách đáng tin. Đã trả hệ số reward về 1.5 trong `train_sim2real.py`.
- `learn_06` (16384 bước, hệ số 1.5, resume từ `learn_03`) đạt 16.81mm tiến, 3.22mm lệch ngang, 0/5 ngã trên seed 301–305. Đánh giá held-out thêm trên seed 401–420: `learn_03` 17.32mm tiến / 1.62mm lệch ngang / 0/20 ngã; `learn_04` 6.64 / 1.50 / 0; `learn_05` 14.32 / 2.66 / 0; `learn_06` 17.19 / 3.40 / 0. Giữ `learn_03` làm candidate mô phỏng tốt nhất hiện tại vì tiến gần `learn_06` nhưng lệch ngang thấp hơn. Chưa export policy sang firmware hoặc flash; các lượt train/eval không chứng minh khả năng đi ngoài đời.

## Firmware settings / boot behavior (2027-01-01)

- Quy ước người dùng: servo zero, servo signs và IMU frame là cài đặt lưu NVS; chỉ thay đổi khi người dùng chủ động CAL/SET/RECAL. Boot phải dùng lại cài đặt đã lưu, quét bus và đọc góc thật trước khi cho thao tác; không tự recalibrate hoặc bật torque.
- Đã sửa `main.c`: boot tự quét ID 1–127, nếu đúng đủ ID servo 1–8 thì tự đọc góc 8 servo sau scan. Zero offset vẫn nạp từ NVS trước; boot scan/read không ghi zero hay torque. Nếu thiếu/sai ID, giữ trạng thái chặn vận hành và ghi log.
- Đã sửa `calibration.c`: sau lưu IMU, đọc lại và xác minh blob NVS; log rõ khi key IMU chưa có hoặc frame đã ghi/xác minh. NVS servo zeros/signs và IMU không bị xóa bởi boot logic.
- ESP-IDF 5.5.1 build thành công với Python 3.12; app `es32c28p.bin` 0x104380 bytes, còn 31% app partition. **Chưa flash lên thiết bị**, nên firmware đang chạy chưa có auto-scan/read lúc boot hay log xác minh NVS mới. Sau flash thường không erase NVS; cần xác nhận boot có `Restored saved IMU frame (front=1)`, `Scan complete: 8 unique responding IDs`, và `READ OK: 8/8`. Không cần CAL 8 ZERO lại nếu mốc 0 đã lưu và không đổi cơ khí/servo.
- Prepared `learn_03/candidate_export/policy_weights.h` and JSON separately from active firmware. Draft hash matches. `test_esp32_export.py` passed 200 C/PyTorch actor inputs (max error 3.58e-7), 300 gait steps (max target error 4.46e-6), and 300 bounded 8-joint command vectors. Still candidate-only; not copied to active `es32c28p/main/policy_weights.h` and not flashed. Next safe progression is flash the boot/NVS fix without erasing NVS, confirm the saved config and auto angle read, then perform a nearby supervised supported-body test and collect fresh FLOOR TEST telemetry before considering candidate activation.
- User clarified servo zero is a persistent setup, recalculated only on explicit SET/CAL. WALK now reads all live angles and validates saved zero against servo hardware limits with torque off, then stages each servo toward its saved zero in ≤60° goals with one-second goal time, monitored feedback, IMU/STOP/heartbeat checks, stall detection and 30-second timeout. It starts policy only after all eight are verified within 2° of saved zero; zero is never rewritten. JOG retains its ≤3° precondition for direction confirmation. Together with boot auto-scan/read and verified IMU NVS writes, build succeeds on ESP-IDF 5.5.1 / Python 3.12; app binary `build/es32c28p.bin` 0x104790 bytes, 31% partition free. Flash attempt on `/dev/cu.usbmodem21201` failed because a Python process already holds the serial port; process was left running. Firmware is not flashed or hardware-tested. Real homing motion needs supported-body supervision and physical servo power cutoff.
