# Training SpiderMech 8 DOF

Mô hình MuJoCo lấy hình học từ bản nháp `Draft.FCStd`. Mỗi chân có một khớp hông yaw và một khớp gối pitch. PPO học phần hiệu chỉnh quanh tư thế đứng hoặc dáng đi cặp chéo. `model.json` ghi thứ tự 8 khớp và mã kiểm tra bản CAD.

## Xem lại policy

Mở Terminal trong thư mục `training`. Trên macOS, dùng `mjpython` để mở cửa sổ MuJoCo.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/mjpython play.py walk/policy.zip
.venv/bin/mjpython play.py walk/policy.zip --continuous --obstacles
.venv/bin/mjpython play.py stand/policy.zip --task stand
```

`--continuous` bỏ giới hạn 6 giây và giữ nguyên hình khi robot ngã. `--obstacles` thêm sổ cao 15 mm, gờ 7 mm và bệ lệch tâm 22 mm. Policy vẫn là bản học trên sàn phẳng.

## Chạy lại training

```sh
.venv/bin/python train.py --task stand --steps 16384 --out runs/stand
.venv/bin/python train.py --task walk --steps 196608 --resume runs/stand/policy.zip --out runs/walk
```

Mỗi lần chạy lưu `policy.zip` và `evaluation.json`. Kết quả so với cùng tư thế hoặc cùng dáng đi gốc dùng phần hiệu chỉnh bằng 0. Các lượt kiểm tra chạy 6 giây với 5 seed. Lượt đi dùng mục tiêu 0,055 m/s. Checkpoint được chọn dựa trên điểm đánh giá từ nhóm seed riêng.

Có thể dựng lại `scene.xml` và các mesh bằng cách chạy `export_cad.py` với Python của FreeCAD. Nếu đổi biên dạng robot hoặc trục khớp, cần xuất và chạy lại training cho mô hình mới.

Các số về khối lượng, lực servo và ma sát là ước tính. Mô phỏng dùng tiếp xúc sàn đơn giản ở bàn chân, cẳng và gầm. Chưa mô hình hóa va chạm giữa các bộ phận robot. Policy chạy trong mô phỏng, chưa hiệu chuẩn hay thử trên robot thật.

## Train và xem vượt quyển sổ 15 mm

Trong lúc train, cửa sổ xem có thể nạp các checkpoint được công bố tự động.

```sh
.venv/bin/python train_obstacle.py --out runs/notebook
.venv/bin/mjpython play.py walk/policy.zip --continuous --obstacles --watch-notebook runs/notebook/live.zip
```

Để xem checkpoint đã chọn mà không reset theo thời gian hoặc đổi checkpoint:

```sh
.venv/bin/mjpython play.py notebook/policy.zip --continuous --obstacles --notebook
```

Một lượt vượt sạch yêu cầu cả bốn bàn chân qua mép sau quyển sổ, chưa ngã và gầm chưa chạm quyển sổ. Kiểm tra mô phỏng không thay cho thử tải trên robot thật.


## ESP32-S3 / Sim-to-real (diagnostic and supervised motion)

The current hardware ID map uses `es32c28p/id servo.png` and the LCD-facing
direction as forward: FL 7/6, FR 5/2, RL 4/1, RR 8/3 (yaw/pitch).
The sign of each physical joint and the mounting transform of the real IMU
still need to be confirmed. The saved simulation CAD hash differs from the
latest Draft; only the bounded supervised walk test is enabled, not validated autonomous control.

Export the existing PPO actor and gait Jacobians:

```sh
.venv/bin/python export_esp32.py
.venv/bin/python test_esp32_export.py
```

The generated policy_weights.h and policy_weights.json live in
`es32c28p/main`. The test checks C inference against PyTorch and the full
gait target equations. The MCU runs only deterministic inference, not PPO
training. Its read-only diagnostic measures actual sample period; training
was at 50 Hz and the same real control period must be verified before motion.

After flashing, keep the robot in the calibrated standing pose, scan all
eight IDs, tap AI MODE, then CAL 8 ZERO (persisted in the ESP32 NVS).
TEST AI reads the sensors and calculates joint targets but never commands
movement or enables torque. AI WALK enables a bounded supervised motion test;
follow the hardware setup and safeguards in ../../es32c28p/README.md. Physical
axis confirmation and CAD match are recorded explicitly.

Collect via USB or MQTT (one at a time is sufficient):

```sh
python3.12 -m venv .venv  # if not already created
.venv/bin/python -m pip install pyserial paho-mqtt
.venv/bin/python collect_robot.py --serial /dev/cu.usbmodem21201 --out logs/bench.jsonl
.venv/bin/python collect_robot.py --mqtt mqtt://myoupip.com:1883 --out logs/bench.jsonl
```

MQTT subscribes to robot8dof/spider/telemetry and is for measurements only,
not robot control. The firmware uses local sdkconfig settings for Wi-Fi/
broker credentials. USB telemetry begins with AI_DATA. Log files record diagnostic or supervised-motion observations, verified
limited target commands and stop events; these are calibration data, not
validated PPO rollouts.

## Vừa train mô phỏng vừa nhận dữ liệu nhện thật

Dùng chung môi trường ảo Python 3.12:

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run_live.py --view
```

Chạy tiếp PPO từ `walk/policy.zip`, mặc định 65536 bước. Mac đồng thời nhận
MQTT, lưu `robot.jsonl`, và mở MuJoCo với checkpoint mới mỗi 8192 bước
(nếu có `--view`). Nhấn TEST AI trên nhện để bắt đầu gửi dữ liệu. Mỗi lần
chạy tạo thư mục riêng `runs/live_*`. Sau khi PPO hoàn thành, MQTT vẫn tiếp tục
nhận dữ liệu cho tới khi nhấn Ctrl+C. Ctrl+C dừng tất cả tiến trình; dữ liệu
và checkpoint đã lưu vẫn còn. Bỏ `--view` nếu chỉ cần chạy nền.

Dữ liệu robot gồm TEST AI chỉ đọc và AI WALK thử chuyển động giới hạn,
chưa được dùng trực tiếp làm rollout PPO. Nếu mất MQTT, mô phỏng tiếp tục và
collector tự thử kết nối lại. Không tự động nạp model hay điều khiển servo.

## Thu dữ liệu LAN không cần broker

Sau khi flash bản web, ESP32 hiện IP ở dòng trên màn hình. Mở `http://<IP>` trên
trình duyệt cùng Wi-Fi để xem/điều khiển theo hướng dẫn tại web. Python chạy
train và thu dữ liệu trực tiếp (không cần paho cho chế độ LAN):

```sh
.venv/bin/python run_live.py --http <IP> --view
# hoặc chỉ thu liên tục
.venv/bin/python collect_robot.py --http <IP> --out logs/bench-lan.jsonl
```

Collector đọc ring buffer 20 frame, dùng boot ID và số seq để bỏ trùng, tự
phát hiện reboot và ghi cảnh báo nếu mất frame; không tham gia quyền điều khiển
web và không phát lệnh servo. Telemetry idle có `target_valid=false`, không
phải action thực. Web vẫn yêu cầu cấp quyền bằng một chạm IP trên thiết bị.

## Sim-to-real theo số đo FLOOR TEST

Sau khi LAN có các frame `walk_floor` với `axes_confirmed=true`, có thể học
trên mô hình đã hiệu chỉnh chu kỳ và đáp ứng góc. Không dùng log làm rollout
PPO trực tiếp vì không có vận tốc/vị trí thân thật hoặc reward. Firmware hiện
có điều khiển chậm hơn policy gốc: chu kỳ đo ~228ms, phase step .031, target
+/-8°, slew 2°/update. `train_sim2real.py` fit xu hướng đáp ứng góc từng servo từ
cặp frame liền kề xác nhận, đưa vào MuJoCo và học tiếp PPO dưới guard tương tự.
Mô hình vẫn là gần đúng (lực/ma sát/collision/servo load chưa đo đủ).

Trên Mac, xuất mesh từ Draft hiện tại sang thư mục run riêng, không ghi đè scene gốc:

```sh
SPIDER_SIM_OUT="$PWD/runs/sim2real_current/cad" \
PYTHONPATH=/Applications/FreeCAD.app/Contents/Resources/lib \
/Applications/FreeCAD.app/Contents/Resources/bin/python export_cad.py
.venv/bin/python train_sim2real.py --log runs/live_20270101_123554_073574/robot.jsonl \
 --scene runs/sim2real_current/cad/scene.xml --out runs/sim2real_current/learn_new --steps 32768
.venv/bin/mjpython play_sim2real.py runs/sim2real_current/learn_new --watch
```

Khi chuyển máy, thay đường dẫn FreeCAD/log và sao chép thư mục run cần thiết
(runs gitignored). Candidate được lưu riêng; không tự export đè firmware/flash.
Đánh giá qua nhiều seed và C actor/guard parity, đo quãng đường thực trên sàn
có giám sát trước khi đánh giá cải thiện trên vật thật. `dt_seconds` của export
cũ là cơ sở phase, không phải chu kỳ thực đo. Không tăng giới hạn chuyển động
chỉ dựa trên reward mô phỏng.
