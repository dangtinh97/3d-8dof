# Training SpiderMech 8 DOF

Mô hình MuJoCo lấy hình học từ bản nháp `Draft.FCStd`. Mỗi chân có một khớp hông yaw và một khớp gối pitch. PPO học phần hiệu chỉnh quanh tư thế đứng hoặc dáng đi cặp chéo. `model.json` ghi thứ tự 8 khớp và mã kiểm tra bản CAD.

## Xem lại policy

Mở Terminal trong thư mục `training`. Trên macOS, dùng `mjpython` để mở cửa sổ MuJoCo.

```sh
python3 -m venv .venv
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
