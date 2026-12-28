# Robot 8 DOF RS306MD — V1, nguyên mẫu cơ khí

Bản mới độc lập, giữ các file Robot8DOF gốc. Chuyển mô hình thân Futaba sang RS306MD Rev B và bánh lái tự thiết kế H1, theo thứ tự bốn bậc tự do từng chân trong thiết kế hiện có. Không phải bản sản xuất đã kiểm chứng vật lý, không phải firmware hoặc mô hình động lực học đã tối ưu.

## Cấu trúc

- 8 servo RS306MD, mỗi servo có một bánh chủ động H1 và một bánh tự do H1.
- Bánh lái mặc định: bích gia cường 2,5 mm, khoảng cách 2 mặt gá 31,3 mm theo họ RS30x. Cỡ then +0,20 mm theo đường kính; lỗ free horn Ø6,00 là **cỡ thử**, chưa chọn trên servo thật. Chỉ in đúng cỡ sau khi thử bộ H1.
- Gá càng hai mặt, tấm dày 3 mm, 4 lỗ thông Ø2,2 mm, bước 8,8 × 8,8, lỗ trung tâm tránh boss, bên free có rãnh dây ra trên.
- Gá đuôi servo dạng hốc 25,7 × 20,3 mm với vách 2,8 mm, có bốn lỗ dài 2,15 × 3,35 mm theo các vít thân phía đuôi. Khoảng trống bù dung sai 0,35 mm/mặt; có boss đỡ tới mặt thân 22 mm. Vít thân phải đo thật và chọn chiều dài tương ứng. Không dùng vít tùy ý dài hơn hoặc kéo ép thân nhựa.
- Bàn chân 50 × 78 mm, lệch ra ngoài 7 mm so với tâm trục cổ chân (18 mm phía trong, 32 mm phía ngoài) để tăng góc khép hông. Khoảng cách hai tâm chân 74 mm; khoảng trống giữa hai mép trong ở tư thế đứng 38 mm.
- 15 chi tiết khung STL, không kể 16 horn, đệm cao su, vít, dây và linh kiện điện tử. Hướng STL chuẩn hóa về gốc, chưa phải hướng in/slicing tối ưu.

## Kích thước/kết cấu trục

Hệ tọa độ mm: X ngang, Y dương về sau, Z lên trên. Trục giữa hai chân X = ±37. Tâm các trục:

| Khớp | Y | Z | Trục / chức năng |
|---|---:|---:|---|
| 1 | 0 | 190 | X, gập hông |
| 2 | -3 | 136 | -Y, nghiêng hông |
| 3 | -8 | 89 | X, gập gối |
| 4 | 0 | 26 | -Y, nghiêng cổ chân |

Hai trục pitch đối xứng về chiều dương servo (trái +X, phải -X); hai trục roll dùng -Y. Tất cả vị trí zero cơ khí phải hiệu chỉnh và đo lại sau khi có horn vừa.

## Điện tử và cơ khí thân

- ES3C28P: dựng tư thế màn hình ngang, theo [bản vẽ LCDWIKI Fig. 5.1](https://www.lcdwiki.com/res/ES3C28P/ES3C28P_ES2N28P_Specification_V1.0.pdf#page=13). PCB 86 × 50 mm, 4 lỗ Ø3,2 mm, tâm 78 × 42 mm, tổng dày 10,6 mm theo hình kỹ thuật. Vỏ có cửa sổ 58,8 × 44,4 mm, lỗ tiếp cận USB và nắp sau tháo được; chưa đo vị trí giắc/công tắc thực. Đồ họa mắt chỉ là hiển thị CAD, không phải chi tiết in.
- Pin 2S: hộp bao tham chiếu 70 × 37 × 21 mm, khay và lỗ đai, nằm thấp hơn màn hình. Chưa biết pin thực tế của bạn; kiểm tra cả kích thước, tải dòng, trọng lượng và dây.
- IMU: khay cứng ở giữa thân phía sau pin, 28 × 20 mm, chừa envelope 20 × 15 × 5 mm, hướng trục IMU phải xác nhận theo module thực tế. Không dùng IMU gắn trên chân.
- Hai vị trí dây đai cho module nguồn/TTL, khay 22 × 32 mm mỗi bên, envelope 20 × 23 × 9 mm. Chưa chọn module nguồn/bus cụ thể nên không coi đây là kích thước linh kiện chính xác. Có lỗ dây qua deck; chỉ mô hình đoạn dây thoát tại free horn, chưa thiết kế tuyến dây hoàn chỉnh.
- Lưu ý điện: board ES3C28P dùng 5 V và mạch sạc tích hợp cho pin một cell 3,7 V, không đưa pin 2S vào cổng BAT/5 V. Pin Li-ion/LiPo 2S có thể đạt 8,4 V khi đầy; họ RS304MD công bố tối đa 7,4 V. Cần nguồn servo phù hợp sau khi xác nhận RS306MD, bộ hạ áp 5 V riêng cho board, GND chung, cầu chì/ngắt nguồn, dòng đáp ứng 8 servo và giám sát pin. Chưa có sơ đồ nối chân hoặc công suất bộ nguồn đã xác nhận. Nguồn: [LCDWIKI specification](https://www.lcdwiki.com/res/ES3C28P/ES3C28P_ES2N28P_Specification_V1.0.pdf#page=7), [Futaba RS304MD](https://www.futaba.co.jp/product/industrial_servo/command_type_servos/rs304md).

## Kiểm tra trước khi in

1. In bộ `components/RS306MD/horn_print/STL/00_PRINT_FIRST_FitPlate.stl`, chọn răng và lỗ free horn phù hợp với servo thật, ngắt nguồn khi thử. Không dùng vít tâm để kéo ép horn lên trục.
2. In `FitTests/CaseTailSocket.stl` thử gai/lỗ gá đuôi servo và đo vị trí vít, bước lỗ.
3. In `FitTests/DrivenCheek.stl` và `FitTests/FreeCheek.stl`, ráp với horn đã chọn, kiểm tra đường dây không kẹt và 4 vít lắp horn. Kiểm tra khoảng cách hai mặt ghép thực 31,3 mm trước khi in link.
4. In một chân và thử từ tải thấp, đo độ rơ/mòn spline, quan sát dây, nhiệt và mô-men. Không thử cả 8 servo dưới tải cao khi chưa kiểm nghiệm.
5. Sau khi khớp và thực nghiệm tải đạt, mới in toàn bộ. Có thể tối ưu khối lượng sau khi cân pin, màn hình, dây và cấu trúc. Khối lượng từ thể tích CAD không phải khối lượng slicer.

## Tệp

- `Robot8DOF_RS306_V1.FCStd`: mô hình đầy đủ, các nhóm thân/đầu/hai chân, thuộc tính MotionLink cho mô phỏng.
- `Robot8DOF_RS306_V1.step`: bản trao đổi CAD, không chứa hình biểu cảm màn hình và đoạn dây hiển thị.
- `STL/`: 15 part in riêng, 8 bộ horn cần lấy từ bộ H1 và in đúng kích thước đã thử.
- `FitTests/`: ba mẫu test gá.
- `Robot8DOF_RS306_V1_Preview.png`: hình render trực tiếp từ mesh CAD.
- `validation.json`: bao hình, thể tích, số khối/part, kiểm tra giao nhau tư thế đứng.
- `motion_check.json`: quét góc rời rạc từng trục quanh tư thế đứng, bước 5°. Không kiểm tra liên tục giữa mẫu, không xét tải/độ nghiêng sàn, chưa mô phỏng động lực học, hành vi dây hoặc bước đi phối hợp.
- `Robot8DOF_RS306_V1.FCMacro`: nguồn tạo hình, dùng Servo RevB và H1 FCMacro ở cây thư mục components. Dùng biến môi trường `RS306_HORN_DRIVE_EXTRA`, `RS306_HORN_FREE_BORE`, `RS306_ROBOT_FLANGE` để đổi cỡ horn; khi đổi mặt gá phải dựng lại toàn bộ, không chỉ thay STL horn.
- `check_motion.py`: chạy trong môi trường Python FreeCAD sau khi dựng lại để quét góc. `render_preview.py`: dựng ảnh kiểm tra từ mesh JSON được xuất nếu có biến môi trường `RS306_ROBOT_MESH_JSON`.

Mọi kích thước chưa được xác nhận vật thật là tham chiếu, không phải dung sai chế tạo đã chốt. Không dùng kết quả kiểm tra CAD để kết luận robot đã giữ thăng bằng/đi được.

## Kết quả kiểm tra V1

- Hộp bao tư thế đứng (không tính dây minh họa): **138 × 84 × 287 mm**.
- 95 feature FreeCAD hợp lệ; STEP đọc lại chứa 172 solid hợp lệ. 15 STL khung và 3 STL mẫu gá đều kín. 173,73 cm³ là thể tích CAD khung nguyên khối (không gồm horn, linh kiện và phần phụ), chưa tính slicer/infill.
- Tư thế đứng: không có giao nhau dương >0,05 mm³ giữa các khung, thân servo, bánh lái và envelope điện tử được kiểm tra.
- Kết quả quét từng trục (trái/phải khác chiều dương do đối xứng). Các khoảng sau là các mẫu rời rạc không có giao nhau, **không phải giới hạn an toàn để điều khiển thực**.

| Trục | Trái | Phải |
|---|---|---|
| Gập hông | -45° … +30° | -30° … +45° |
| Nghiêng hông | -20° … +30° | -30° … +20° |
| Gập gối | -60° … +60° | -60° … +60° |
| Nghiêng cổ chân | -30° … +30° | -30° … +30° |

Đã chỉnh mép trong bàn chân và khoảng cách trục gập/nghiêng hông để bỏ các va chạm xảy ra sớm ở phiên bản dựng ban đầu. Vẫn cần hạn chế góc theo lắp thực và kiểm tra tư thế phối hợp nhiều trục, giới hạn dây, lực và mặt đất.
