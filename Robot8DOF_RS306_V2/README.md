# RS306MD 8 DOF — V2 / Juan-inspired

**Bản cơ khí độc lập, dựng lại từ V1 để theo chuỗi khớp của Juan. Không sửa V1.**
Không phải bản sao CAD của Juan, không dùng STL hoặc policy huấn luyện sẵn từ Juan.
Tham khảo [README Juan](https://github.com/Iva5858/juan_learns_to_walk), [hướng dẫn hardware](https://github.com/Iva5858/juan_learns_to_walk/tree/main/hardware) và [mô hình V7](https://github.com/Iva5858/juan_learns_to_walk/tree/main/biped_v7_mujoco), tác giả Isaac Velez, commit c6e3a40 (đọc 28/12/2026). Dự án gốc phát hành mã bằng Apache-2.0, thiết kế và policy bằng CC BY-NC 4.0; nếu nhập/điều chỉnh STL hay policy của họ về sau phải giữ ghi công và điều kiện giấy phép. V2 ở đây là CAD tự dựng cho kích thước linh kiện mới.

## Cơ khí V2

| Hạng mục | Juan | V2 |
|---|---|---|
| Khớp mỗi chân | hip roll → hip pitch → knee pitch → ankle pitch | cùng chuỗi trục, 8 DOF |
| Servo | 8 Hiwonder HTD-35H | 8 Futaba RS306MD Rev B envelope, 16 horn H1 |
| Hộp thân | hai pack 3S, Pi 4, IMU và camera | đế hông mở, 1 pin 2S, ES3C28P, IMU cứng, hai vị trí nguồn/bus |
| Liên kết | vỏ hai phần, generative design | càng hai mặt 3 mm, hốc đuôi servo, lỗ khoét nhỏ bo tròn |
| Bàn chân | đế TPU rocker | tấm cứng 50 × 78 mm, TPU tháo rời 48 × 76 × 3 mm, mặt tiếp đất phẳng |
| Kích thước | 430 mm, 1694 g thực đo theo README | 280.9 × 138 × 81 mm (cao × rộng × sâu), khối lượng mô phỏng ~470 g **ước tính** |

Tâm trục theo hệ CAD (X ngang dương về trái, Y dương về sau, Z lên):
- Hip roll: (±37, 0, 190), trục -Y.
- Hip pitch: (±37, 0, 136), trục +X trái, -X phải.
- Knee pitch: (±37, 0, 82), trục +X trái, -X phải.
- Ankle pitch: (±37, 0, 28), trục +X trái, -X phải.
- Khoảng cách bậc trục dọc 54 mm, khoảng cách tâm chân ngang 74 mm.
- Hai đế lệch về ngoài 7 mm; mép trong giảm khả năng chạm khi chuyển tải.

Mô hình huấn luyện đổi tọa độ sang +X tiến, +Y trái, +Z lên; các trục pitch hai bên dùng cùng +Y để cùng dấu góc tạo cùng tư thế. Trục roll +X hai bên; roll đối xứng sẽ có dấu ngược nhau. Đây là **quy ước mô phỏng**, không phải hiệu chỉnh chiều RS306MD đã kiểm tra. ID gợi ý: trái 1–4 / phải 5–8, phải xác nhận thực tế từng servo.

## In 3D & lắp thử

- 15 STL khung cứng, 2 STL đế TPU, 3 mẫu thử giao diện servo. Thể tích nguyên khối CAD khung cứng 158.21 cm³ (V1: 173.73 cm³, giảm ~8.9%); TPU thêm 21.51 cm³. Không tính 16 horn, vít, vật tư support. Không phải khối lượng slicer. Nếu in đặc với PLA 1.24 g/cm³, khung cứng ~196 g; khối lượng thực tế phụ thuộc walls/infill. Khung chưa được FEA/thử lực, không tự giảm độ dày quanh chân vít.
- Bản mặc định vẫn dùng horn H1 reinforced 2.5 mm, cỡ driven +0.20 mm, bore free Ø6.00 tham chiếu. Đọc README trong components/RS306MD, dùng 00_PRINT_FIRST_FitPlate.stl và ba mẫu trong FitTests/ trước. Nếu chọn bề dày khác phải dựng lại cả kết cấu; không ép horn, đo thật trục/lỗ và chọn vít.
- Board ES3C28P 86 × 50 mm, 4 lỗ Ø3.2 tâm 78 × 42, theo bản vẽ LCDWIKI đã dùng ở V1. Vỏ có nắp tháo và khe USB; phải kiểm tra vị trí jack. Khay pin chỉ là envelope 70 × 37 × 21 mm, IMU 20 × 15 × 5 mm, hai vùng nguồn/bus 18 × 24 × 9 mm, chưa biết linh kiện cụ thể. Chưa mô hình toàn bộ dây và vít lắp.
- Đế TPU phẳng tự thiết kế, **không phải rocker của Juan**. Các lỗ bắt đế cần chọn vít phù hợp, đầu vít không nhô xuống nền. Cần cân lại và đo ma sát.
- Pin 2S đầy 8.4 V; **không đưa trực tiếp vào board ES3C28P** hoặc pin BAT tích hợp 1S. Xác nhận điện áp làm việc chính xác RS306MD và chọn nguồn servo phù hợp; nguồn 5 V riêng cho board. Chưa xác nhận bus level, sơ đồ chân hay dòng nguồn, chưa triển khai điều khiển cứng.

## Chọn tư thế & giới hạn

Quét CAD, từng trục riêng ở neutral mỗi 5°: hip roll trái −10…+35°, phải −35…+10° (khép vào bị chân đối bên cản); hip pitch ±45°, knee ±65°, ankle pitch ±45°. Trong mô phỏng đã lùi 3° cho hip roll, 5° cho pitch/knee/ankle so với biên mẫu. Biên lệnh thật cần thử lại trên robot ráp, gồm độ rơ và dây. Không coi các khoảng trên là an toàn ở mọi tư thế phối hợp.

Tư thế home: hip roll 0°, hip pitch −12°, knee +24°, ankle −12° ở mỗi bên theo quy ước simulation, kiểm tra BRep đồng thời không đụng ở tư thế này. Sole nằm ngang, root height ~189.14 mm tính cả 1.5 mm clearance ban đầu. Chưa xác nhận cân bằng vật lý hoặc servo giữ được tư thế. Giới hạn thực tế của RS306MD có thể nhỏ hơn khi lắp và tải.

## Tệp chính

- Robot8DOF_RS306_V2.FCStd: assembly cơ khí full; FCMacro là nguồn tham số.
- Robot8DOF_RS306_V2_Links.FCStd: chính các chi tiết V2, 9 App::Part cứng theo tâm khớp, trong hệ trục mô phỏng.
- Robot8DOF_RS306_V2.step, STL/, FitTests/, ảnh preview.
- validation.json, motion_check.json, home_pose.json: kiểm tra CAD.
- simulation/model_data.json: mesh, 9 link, CoM và tensor quán tính BRep đã gán khối lượng giả định.
- simulation/robot.urdf, scene.xml: 8 hinge, floating root trong MJCF, 8 motor, IMU và touch sensor.
- simulation/mass_parts.csv: cột measured_g để nhập cân thực. Toàn bộ 8 servo 21 g/servo là giá trị tham chiếu thứ cấp trước khi cân; pin 65 g, board/display 45 g, nguồn/bus 14 g là giả định. Mật độ hiệu dụng khung 0.82 g/cm³, TPU 1.10 g/cm³; có horn, screws/wire ước tính. Chưa đo chính xác vít lắp/harness.
- simulation/config.json: thứ tự 8 action, giới hạn, home, Kp/Kd, torque & delay. Offset/chiều servo thật để null. Mô phỏng 500 Hz, policy 50 Hz.
- simulation/biped_env.py, train.py, play.py, evaluate.py, check_model.py: Gymnasium/PPO/kiểm tra & đánh giá.

## Chạy huấn luyện trên máy tính

Bộ Python nâng cấp: xem [simulation/README.md](simulation/README.md). Dùng lệnh chung trong thư mục simulation, có setup Python 3.12 riêng (không đổi Python hệ thống), kiểm tra mô hình, xem mô phỏng, train, evaluate và export actor:

```bash
cd Robot8DOF_RS306_V2/simulation
python3 run.py setup
python3 run.py check --report
python3 run.py simulate --task stand
python3 run.py pipeline --name first --envs 4
```

Pipeline chỉ chuyển từ stand sang walk nếu bài đánh giá đứng bằng MuJoCo đạt tỷ lệ sống và độ thẳng yêu cầu. Stand và walk dùng cùng observation schema mới 34 chiều (thêm phase), 8 action residual, không tương thích policy 32 chiều cũ. Lệnh xem heuristic không đồng nghĩa đã train hoặc robot đi được.

Mô hình torque/servo và domain randomization vẫn là ước tính; phải cân, đo IMU, log từng servo và hiệu chỉnh trước khi chạy robot thật. Nếu thay đổi hình học dùng FCMacro, check_motion.py, check_home.py lại trước khi chạy export_training.py trong FreeCAD Python và python simulation/build_models.py. Mesh hiển thị BRep; collision là hộp xấp xỉ, không phải phân rã convex đầy đủ; chưa giả lập dây nhỏ. Không cần CROSS.

## Xác minh hiện tại
- 93 feature hình học hợp lệ, 17 STL in kín; khối lượng 470.45 g là giả định.
- Không phát hiện giao thoa dương >0.05 mm³ giữa các khung/thân servo/horn/envelope điện tử ở neutral hay giữa các link tư thế home.
- 9 App::Part độc lập, 9 inertia hợp lệ, 8 trục đơn vị và origin tái tạo đúng vị trí CAD. Kiểm tra STL visual, XML, thể tích proxy không giao nhau ở neutral đã qua. Python scripts đã compile cú pháp; 7 test điều khiển độc lập đã pass (5.000 mẫu action/phase/command).
- **CHƯA chạy MuJoCo/huấn luyện thực** trong phiên này, vì không có dependency và không tải được. test_report.json ghi rõ. Có công cụ export actor sau khi train, chưa có policy đã huấn luyện hoặc firmware ESP32, chưa kiểm tra lực, động lực học, nhiệt, timing hoặc chống ngã thật. Không dùng trên hardware cho đến khi xác nhận giới hạn, trọng lượng, đáp ứng servo và quy trình an toàn.


## Mở FreeCAD V2 / xem train trực tiếp

Mở `Robot8DOF_RS306_V2.FCStd` (assembly), chọn axonometric bằng phím 0 và Fit all bằng V rồi F. File đã được khôi phục metadata GUI vì bản xuất từ FreeCAD Python headless thiếu dữ liệu này. Hình học không thay đổi. Nếu vẫn trống, mở file rồi chạy macro `RestoreV2View.FCMacro` trong FreeCAD desktop để hiện tất cả chi tiết, khôi phục màu, căn camera và lưu.

Trong `simulation/`, mở terminal riêng và chạy `python3 run.py watch runs/walk --vx 0.08` để theo dõi checkpoint trong lúc train. Phiên mới hỗ trợ `train --live`. Xem README của simulation về cách đẩy robot, ngã và reset.

## Kết quả thăm dò tự đứng dậy

Đã thêm `simulation/recovery_check.py`, `recovery_env.py`, `train_recovery.py`, `play_recovery.py` với cơ chế episode không kết thúc khi ngã. Báo cáo 192 thử nghiệm nằm hẳn trên sàn cho V2 (0 lần đứng dậy), 640 thử nghiệm với giới hạn pitch giả định mở rộng (0 lần), và thử tư thế khuỵu gối phục hồi được. Kết luận giới hạn: tìm kiếm hữu hạn, chưa thể chứng minh không có quỹ đạo khả thi. Không đổi mô hình CAD, giới hạn an toàn hoặc mô-men V2 vì thử giả định rộng chưa cho thấy thành công. Xem `simulation/README.md` về lệnh replay, huấn luyện và các báo cáo JSON.
