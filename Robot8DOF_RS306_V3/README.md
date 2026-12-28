# Robot8DOF_RS306_V3 — thử nghiệm gờ phục hồi tháo rời

V3 nghiên cứu bảo vệ màn hình và tạo điểm tì để xoay robot sau khi ngã. **Chưa chứng minh tự đứng dậy khi nằm hẳn trên sàn.** Giữ nguyên 8 Futaba RS306MD, horn/leg geometry, ES3C28P, IMU, pin 2S và giới hạn cơ khí mô phỏng V2. Không tăng mô-men hoặc biên độ trong hai model CAD. Lực, khối lượng và ma sát vẫn là ước tính; chưa có FEA, kiểm tra tải va đập hay đo lắp thực tế.

## Hai bản CAD

| | Compact | Mid |
|---|---:|---:|
| Kích thước tổng (rộng × sâu × cao) | 138 × 118 × 293 mm | 154 × 158 × 293 mm |
| Khối lượng guard (1.08 g/cm³ hiệu dụng) | 41.7 g | 51.7 g |
| Tổng mô phỏng | 512.1 g | 522.1 g |
| BRep / STL guard & pelvis | hợp lệ / kín | hợp lệ / kín |
| Giao thoa guard neutral | 0 | 0 |
| Quét guard vs chân | 0/92 tư thế | 0/92 tư thế |
| Stand nominal trong MuJoCo | 3/3 s | 3/3 s |
| Nằm hẳn, quỹ đạo tìm kiếm | 0/192 | 0/192 |
| Đứng từ khuỵu gối | 1/1 | 1/1 |

Compact là lựa chọn ưu tiên vì nhẹ và gọn. Mid có thêm không gian điểm tì để thí nghiệm nhưng chưa tăng tỷ lệ đứng dậy. Các mẫu isolated/combined không phải xác nhận tất cả tư thế liên tục hay lực cơ khí. Gờ mới chỉ là guard nguyên mẫu, không phải giải pháp self-righting đã xác nhận.

Mở FreeCAD:
- `compact/Robot8DOF_RS306_V3_compact.FCStd`
- `mid/Robot8DOF_RS306_V3_mid.FCStd`

File đã thêm metadata GUI/camera; kiểm hồ sơ ZIP, mở BRep bằng FreeCAD headless, preview render từ BRep. Nếu desktop không hiển thị, mở file rồi nhấn 0 và V → F, hoặc chạy macro `RestoreV3View.FCMacro`. Không xác nhận trực tiếp GUI desktop trong agent. Hai chi tiết thay đổi: Guard và Pelvis (4 lỗ gắn 2.8 mm, tâm CAD x=±52, y=±25; M2.5 dự kiến, cần xác nhận vít/đường dụng cụ). STL xuất chuẩn hóa riêng; STEP/FCStd giữ tọa độ lắp. Các chi tiết còn lại dùng bộ V2. Không in trước khi kiểm tra fit, tải, độ bền, đường dây.

## Sử dụng MuJoCo và training

Dùng lại môi trường Python 3.12 trong `Robot8DOF_RS306_V2/simulation/.venv` (không phải cài lại nếu đã setup). Chạy tại folder V3:

```bash
python3 run.py simulate --design compact --task stand
python3 run.py simulate --design mid --task walk --vx .06
python3 run.py check-recovery --design compact --replay crouch
python3 run.py check-recovery --design mid --replay supine
```

Model CAD dùng BRep-derived inertia của guard và phần pelvis bị khoét, mesh hình ảnh CAD và capsule/cylinder proxies để va chạm. Giới hạn servo V2 không đổi. Khối lượng chưa cân, các lỗ vít không phải mô phỏng tiếp xúc chi tiết. Viewer GUI chưa thử trực tiếp, headless stand và PPO smoke chạy thật.

Huấn luyện riêng, không ghi đè phiên V2:

```bash
python3 run.py train --design compact --task stand --steps 500000 --envs 4 --name v3_compact_stand --live
python3 run.py watch runs/v3_compact_stand
# Recovery là action schema khác, không dùng checkpoint stand/walk trực tiếp.
python3 run.py train-recovery --design compact --stage near --steps 300000 --envs 4 --name v3_recovery_near --live
python3 run.py play-recovery --design compact --watch-run runs/v3_recovery_near --pose near
```

Runs vẫn lưu ở `Robot8DOF_RS306_V2/simulation/runs/`, manifest chỉ rõ scene V3. Không dùng model V2 làm proxy cho CAD V3. Các lần smoke ban đầu đã được bổ sung bằng run stand Compact và pilot balance ở phần dưới. Chưa có policy V3 tự đứng dậy từ tư thế nằm được xác nhận.

## Nghiên cứu concept

`study_report.json` so sánh 4 kiểu rail 48 quỹ đạo mỗi hướng tại biên độ V2. Không có lần tự đứng dậy đầy đủ từ nằm. `study_deep_wide.json` thử gờ sâu (~208 mm chiều sâu, 61.6 g ước tính) với biên độ giả định hip ±85°, knee ±110°, ankle ±65°; 192 quỹ đạo mỗi hướng, 0/768. Khi ngã ngửa có lúc thân cos độ thẳng 0.996 và hông cao 193 mm (không nhất thiết cùng thời điểm, không giữ đứng 1 giây). Đã thử tinh chỉnh 220 quỹ đạo có/không dùng stand actor: chưa thành công. `refined_supine.json` lưu kết quả. Deep chỉ là model thí nghiệm; hợp nhất FreeCAD BRep không thành công, **không có STL deep hợp lệ**. Không đưa biên độ wide vào CAD Compact/Mid. Bước kế tiếp nếu muốn full recovery là cơ cấu điểm tựa và thiết kế lại khớp/tâm khối lượng, sau đó kiểm chứng trước khi sản xuất.

## Cập nhật: đứng ổn định, chống đẩy và thử đứng dậy

Viewer stand mặc định theo checkpoint được đánh giá tốt nhất (best), thay vì latest. Chọn bản đã huấn luyện bổ sung từ best stand:

```bash
cd /home/dang-tinh-dev/BackupWin/3d-8dof/Robot8DOF_RS306_V3
python3 run.py watch runs/v3_compact_balance_pilot --checkpoint best --force 1.2
```

Đóng cửa sổ MuJoCo cũ rồi mở lệnh mới; không cần dừng training đang chạy. I/J/K/L đẩy theo bốn hướng, K đẩy ra sau; [ và ] đổi lực; F đẩy mạnh 4 N trong 0.35 s. G thử phục hồi lại sau khi thất bại, R reset thủ công. V3 tự bật `--recover`: khi ngã thật, robot thả ổn định rồi thử mục tiêu góc phục hồi có giới hạn, không dịch chuyển/đặt lại root. Sau 7 s nếu chưa đứng vững 1 s trên hai chân thì báo thất bại và nằm lại. Có thể truyền `--recovery-policy PATH` nếu có actor recovery cùng schema và cùng scene. Chưa có actor recovery từ nằm đã xác nhận cho V3.

Pilot huấn luyện thêm 32.768 bước bằng `--balance` (tăng đa dạng đẩy trước/sau, phạt rung, action biến động); best ở 16.384 bước thêm. Giữ nguyên mô hình cơ khí và giới hạn servo. So sánh headless có trong `stability_report.json` và `stability_multiseed.json`: 5 seed, 4 hướng, đẩy 0.15 s. Best stand cũ và pilot đều qua 20/20 ở 0.8 N; tại 1.2 N cũ 10/20, pilot 20/20; 1.6 N cả hai 10/20. Không coi các số liệu mô phỏng là khả năng phần cứng thực. Đẩy ngã mạnh đã kích hoạt recovery nhưng không thành công. Chưa xác nhận thao tác phím ở GUI trực tiếp.

Để tiếp tục training chống đẩy, dùng tên run mới; không ghi đè stand hoặc pilot:
```bash
python3 run.py train --design compact --task stand --balance --resume runs/v3_compact_balance_pilot/best/best_model.zip --steps 300000 --envs 4 --name v3_compact_balance_next --live
```

Các checkpoint lưu trong thư mục runs của V2 tại máy huấn luyện, không nằm trong bộ CAD ZIP.
