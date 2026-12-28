# Python simulation / training — RS306MD V2

Mô hình cơ khí V2 được lấy trực tiếp từ FreeCAD (9 link, 8 khớp). Mô phỏng MuJoCo 500 Hz, lệnh policy 50 Hz. Học PPO trên CPU bằng Stable-Baselines3; không cần ROS/CROSS.

**Trạng thái:** mô phỏng MuJoCo và PPO đã chạy thực tế trong .venv Python 3.12. Vẫn là mô hình thử nghiệm, không coi việc có checkpoint là robot đã đi tốt.

## 1. Cài đặt (Linux)
Từ thư mục project:
```bash
cd Robot8DOF_RS306_V2/simulation
python3 run.py setup
```
Setup tìm Python 3.11/3.12; nếu không có, tạo bootstrap venv và cài uv từ PyPI, tải Python 3.12 độc lập trong thư mục này. Cài Torch 2.8.0 CPU từ index chính thức của PyTorch, MuJoCo 3.3.7, Gymnasium 1.2.1, SB3 2.7.0. Không cài vào Python hệ thống. Cần kết nối đến PyPI, GitHub (uv managed Python nếu cần), PyTorch index. Nếu môi trường agent chặn download, chạy lệnh trên terminal bình thường của máy; không đổi cấu hình bảo mật. Các thư mục .venv, .bootstrap, .python, .uv-cache, .pip-cache đã bỏ qua Git.

Nếu đã có Python 3.12:
```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pip install -r requirements.txt
```

## 2. Kiểm tra mô hình và xem mô phỏng
```bash
python3 run.py static
python3 run.py check --report
python3 run.py simulate --task stand
python3 run.py simulate --task walk --vx .06
```
static không cần dependency; 7 unit test và kiểm mesh/inertia/XML. check load MuJoCo, kiểm Gym API, chạy PD giữ home tối đa 3 s, thử action ngẫu nhiên, chạy PPO 32 bước thực và một update. Nếu home hold thất bại, báo đúng thời gian ngã và lý do; cần kiểm tra gains, torque hoặc cấu trúc.
Viewer mặc định hiển thị mesh CAD; bấm W/S tăng/giảm tốc tiến, A/D rẽ, X dừng, R reset, P pause, C ẩn/hiện collision proxies. Với --task stand, command bị giới hạn 0. Chuỗi gait heuristic khi action=0 là **gợi ý động tác**, không phải dáng đi đã học và có thể ngã.
Thiếu OpenGL/display thì dùng:
```bash
python3 run.py simulate --task walk --vx .06 --headless --seconds 5 --episodes 3 --csv runs/demo.csv
```
CSV lưu thời gian, góc thật, target, action, độ thẳng, tốc độ, giai đoạn bước và lý do kết thúc. Không ghi đè file CSV có sẵn.

## 3. Vừa huấn luyện vừa xem và thử lực đẩy

Nếu phiên train đang chạy, mở terminal khác (không dừng train):
```bash
python3 run.py watch runs/walk --vx 0.08
```
Viewer độc lập, tự tải checkpoint mới nhất. Với phiên cũ, checkpoint thường lưu mỗi 50.000 bước; best có thể cập nhật ở các lần đánh giá. Với phiên mới, thêm `--live`, viewer tự mở và snapshot cập nhật tại biên rollout (mặc định ít nhất 4096 bước):
```bash
python3 run.py train --task walk --steps 2000000 --envs 4 --name walk_live --resume runs/walk/final.zip --live
```
Dùng checkpoint thực sự tồn tại; không chạy phiên mới đồng thời với phiên cũ nếu CPU đang bận. Nếu không mở được GUI, xem `runs/walk_live/preview/viewer.log`; train độc lập vẫn chạy. Viewer không can thiệp dữ liệu rollout. Đóng viewer không dừng train.

| Thao tác | Điều khiển |
|---|---|
| Kéo/đẩy chuột | Double-click trái vào thân, giữ Ctrl kéo chuột; không áp dụng lên môi trường train |
| I/K | Đẩy trước/sau |
| J/L | Đẩy trái/phải |
| F | Lực ngang lớn 4 N trong 0,35 s, thử ngã |
| [ / ] | Giảm/tăng lực đẩy phím |
| H | Giữ robot ở trạng thái ngã, hoặc bật lại tự reset |
| R | Đặt lại tư thế home |
| W/S, A/D, X, P, C | Tốc độ, rẽ, dừng, pause, collision proxies |

Có thể thêm `--manual-reset` khi xem. Sau khi ngã robot tắt mô-men trong viewer và rơi theo vật lý. R là reset simulator, **không phải đứng dậy đã học**. Với train, `--pushes` thêm nhiễu lực tự động và `--randomize` thêm biến thiên vật lý; policy hiện tại chưa có bài tập tự đứng dậy. Test headless:
```bash
python3 run.py watch runs/walk --headless --seconds 1 --test-push-at .2 --test-push-force 3
```

## 4. Huấn luyện
```bash
# Smoke train (4096 bước, một rollout x 4 env).
python3 run.py train --task stand --steps 4096 --envs 4 --name smoke
# Pipeline: stand -> gate đứng -> walk
python3 run.py pipeline --name first --envs 4 --stand-steps 500000 --walk-steps 2000000
```
Pipeline tạo runs/first/stand và runs/first/walk. Nếu best Model chưa có, dùng final. Gate kiểm tra 10 episode 10 s bằng lệnh đứng nominal với nhiễu vận tốc lúc reset, ngưỡng mặc định survival>=0.8 và độ thẳng trung bình>=0.90. Không tự chạy walk nếu không đạt. Đây là ngưỡng debug, không phải chứng nhận vật lý. PPO làm tròn số bước lên kích thước rollout; số thực tế ghi ở run.json. Tên run không được ghi đè. Dừng Ctrl+C có thể giữ interrupted.zip.

Hoặc train riêng:
```bash
python3 run.py train --task stand --steps 500000 --envs 4 --name stand
python3 run.py evaluate --task stand --policy runs/stand/final.zip
python3 run.py train --task walk --steps 2000000 --envs 4 --name walk --resume runs/stand/final.zip
python3 run.py simulate --task walk --policy runs/walk/final.zip --vx .08
python3 run.py evaluate --task walk --policy runs/walk/final.zip --vx .08 --randomize --output runs/walk/robust_eval.json
# Robustness từ checkpoint đã đi ổn
python3 run.py train --task walk --steps 2000000 --envs 4 --name robust --randomize --pushes --resume runs/walk/final.zip
python3 run.py tensorboard
```
Số bước trên là khởi đầu, không bảo đảm hội tụ. --envs 1 hoặc 2 trên máy yếu. --rollout và --batch-size phải chia hết, ví dụ --envs 2 --rollout 256 --batch-size 128. --randomize thay khối lượng, ma sát, torque, speed, PD gain, delay theo episode. --pushes thêm nhiễu vật lý trong mô phỏng. --gait-strength 0 tắt gait reference. Quần thể mô phỏng được reset khi thân chạm đất, mất thăng bằng, quá thấp hoặc không hữu hạn.

## 4. Điều khiển và bài học RL
- Tọa độ +X trước, +Y trái, +Z lên. Servo order: trái hip roll, hip pitch, knee, ankle rồi phải tương tự.
- Home: [0,-12,24,-12] độ mỗi chân. Pitch có cùng quy ước dấu ở cả hai chân. Góc giới hạn lấy từ CAD, chừa margin; giới hạn phối hợp/servo thật chưa xác nhận.
- Quan sát 34 float: projected gravity (3); gyro rad/s / 5 (3); (q-home) * 2 (8); qd / 6 (8); action trước (8); [vx/.15, yaw/.5] (2); sin/cos phase (2). Clip [-10,10].
- Action 8 float [-1,1]: residual góc mục tiêu trong biên độ 10°/22°/28°/22° từng chân. Đứng dùng home, đi dùng gait seed nhẹ từ control.py. Clamp vào joint limit, trễ 0–3 control tick khi randomize, giới hạn tốc độ, PD và mô-men phụ thuộc tốc độ.
- Reward: độ thẳng, tốc độ/yaw đúng lệnh, tiếp đất hai chân khi đứng, pha hỗ trợ luân phiên khi đi, phạt trượt chân, năng lượng, biến động lệnh và ngã. Không sử dụng dữ liệu bộ nhớ hoặc tốc độ gốc của Juan; reward/seed là tự thiết kế. Cảm biến touch, root velocity và contact chỉ dùng trong mô phỏng cho reward/đánh giá, **không** đưa vào actor.
- Gait và reward cần tune từ log thực tế: mô hình chưa được chạy trong phiên này. Không coi motion preset là kết quả RL.
- Policy network MLP 64–64, hai lớp tanh. Lưu best/best_model.zip, final.zip, periodic checkpoints, TensorBoard, run.json có hash model/schema; đánh giá thêm trên seed/vận tốc độc lập.
- Policy 34 chiều này không load được policy 32 chiều của bản code trước, cũng không load policy của Juan. Cần train mới stand.

## 5. Xuất actor sau khi có checkpoint
```bash
python3 run.py export runs/walk/final.zip --out runs/walk/actor.npz
```
Xuất tensor float32 của actor, JSON mô tả và kiểm parity với SB3 trên 128 observation thử. Đây chỉ là mô hình inference: chưa phải firmware, chưa có kết nối servo thật. Để deploy ESP32-S3 cần hiệu chỉnh góc zero/chiều servo, IMU, timing bus, giới hạn dòng/torque, thiết kế watchdog và ngắt khi ngã. Chưa thực hiện bước đó.

## 6. Nguồn kỹ thuật tham chiếu
- [MuJoCo 3.3.7 Python API](https://mujoco.readthedocs.io/en/3.3.7/python.html)
- [SB3 PPO 2.7.0](https://stable-baselines3.readthedocs.io/en/v2.7.0/modules/ppo.html)
- [uv managed Python](https://docs.astral.sh/uv/guides/install-python/)

## Recovery: kiểm tra và huấn luyện tự đứng dậy

**Quan trọng:** recovery sử dụng action tuyệt đối toàn biên độ, khác policy gait residual của stand/walk. Không resume recovery từ checkpoint walk, không xuất actor recovery bằng lệnh export dành cho walk. Chưa có policy tự đứng dậy đáng tin cậy.

### Kiểm tra quỹ đạo độc lập

```bash
python3 run.py recovery-check --trials 48
python3 run.py recovery-check --replay prone
python3 run.py recovery-check --replay crouch
```

Đặt robot ở tư thế xác định không xuyên sàn, thả động lực học tự do cho tư thế ngã, rồi thử chuỗi target có giới hạn góc và cùng model torque/speed/PID. Không dùng lực ngoài hay đặt lại robot giữa thử nghiệm. Pass khi 1 giây cuối có cos độ thẳng >0.94, hông cao >158 mm, hai sole tiếp xúc, không có phần khác chạm sàn và vận tốc nền thấp. Đây là tìm kiếm hữu hạn, không phải chứng minh bất khả thi.

`recovery_report.json`: V2 ngã sấp/ngửa/trái/phải 0/48 mỗi hướng, khuỵu gối thành công 1/1 quỹ đạo điều khiển home. `recovery_wide_report.json`: thử riêng biên hip pitch ±85°, knee ±110°, ankle ±65° trong bộ nhớ, giữ nguyên khối lượng/mô-men/mô hình va chạm; 0/160 mỗi hướng nằm. Không phải bản CAD đã xác nhận, không thay config.json hay scene.xml. Khi nằm nghiêng phải, quỹ đạo tốt nhất có peak cos thẳng 0.97 nhưng hông chỉ lên 125 mm và không giữ được tư thế đứng.

### Chế độ recovery riêng

```bash
# Xem policy thử nghiệm 32.768 bước (nếu có run ở máy hiện tại).
python3 run.py play-recovery --policy runs/recovery_near_curriculum/final.zip --pose near
# Huấn luyện từ nghiêng nhỏ đến nghiêng lớn, tự mở viewer theo checkpoint.
python3 run.py train-recovery --stage near --steps 300000 --envs 4 --name recovery_near_next --live
# Xem độc lập một run recovery đang chạy.
python3 run.py play-recovery --watch-run runs/recovery_near_next --pose near
# Thử riêng tư thế nằm: chưa có cơ sở để kỳ vọng thành công với cơ khí V2.
python3 run.py train-recovery --stage fallen --steps 500000 --envs 4 --name recovery_fallen_test --live
```

`--stage mixed` trộn nghiêng, khuỵu, nằm. Stage near có curriculum và thử cả nghiêng ngẫu nhiên. Khi ngã, không tự reset; episode kết thúc khi đứng ổn định 1 giây, hết thời gian, hoặc lỗi số. Observation dùng trọng lực chiếu trong IMU, gyro, góc/tốc độ servo, action trước; độ cao và tiếp xúc sàn chỉ dùng cho reward/kiểm tra. Policy pilot 16.384 bước đạt 2/10; curriculum 32.768 bước đạt 5/10 (cùng 10 seed kiểm tra), home baseline 5/10. Không tuyên bố policy mới đã vượt baseline. File `recovery_near_eval.json` và `recovery_baseline_eval.json` chứa kết quả.

**Hướng cơ khí:** không tăng giới hạn phần cứng tùy tiện. Thử bản khung có gờ bảo vệ/điểm tì mặt trước và sau hoặc càng đỡ chống đất; đồng thời thiết kế lại biên độ hip/knee và kiểm va chạm CAD. Mục tiêu có điểm tì tạo mô-men để nâng hông khỏi sàn và kéo tâm khối lượng về phía đế. Chỉ thay hình học khi chính thiết kế mới vượt được các bài thử và kiểm giao thoa; mô hình V2 hiện chưa chứng minh tự đứng dậy hoàn toàn.

Đánh giá mở rộng checkpoint curriculum: 2/3 tư thế khuỵu, 0/3 cho mỗi hướng ngã sấp, ngửa, trái, phải. Lưu ở `recovery_all_eval.json`. Kết quả này không phải tỷ lệ thành công tổng quát; chỉ là bộ kiểm tra nhỏ. Viewer GUI chưa được chạy kiểm chứng trực tiếp trong phiên agent; các mô phỏng headless và PPO đã chạy.

### Viewer ổn định và chống đẩy

Stand watcher mặc định dùng `--checkpoint best` (checkpoint có eval tốt nhất nếu đã có), walk mặc định latest. Chỉ định `--checkpoint latest` để xem quá trình học mới nhất. Có thể bật `--recover` để thử phục hồi powered thực tế sau khi ngã thay vì reset; G thử lại, R reset thủ công. Chưa xác nhận tự đứng dậy từ tư thế nằm. `--recovery-policy PATH` chỉ nhận policy recovery có cùng hash model và schema. V3 wrapper tự bật recovery cho simulate/watch. Training stand có tùy chọn `--balance` tăng nhiễu lực đẩy và phạt rung, thích hợp fine-tune từ stand actor tốt nhất. Không thay đổi giới hạn servo. Khuyến nghị đặt tên run riêng và dùng best model khi xem đứng.
