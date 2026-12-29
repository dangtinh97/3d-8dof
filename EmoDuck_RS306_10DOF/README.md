# EmoDuck 10 DOF — RS306MD-DF / horn nhôm 25T / ESP32-S3

Bản nguyên mẫu cơ khí mới, độc lập các bản Robot8DOF V1–V4. Toàn bộ 10 servo được phân bổ cho hai chân (5 servo/chân); đầu vịt và vỏ thân nhẹ, không có servo cổ. Ưu tiên thử giữ thăng bằng/RL từ phần chân trước khi lắp vỏ. Chưa chạy RL trên cấu hình này, chưa lắp thử phần cứng và chưa gửi lệnh đến máy in.

## 1. Kích thước và căn cứ

Đã xem 13 ảnh gốc trong `../fylink-files/`, bao gồm nhãn **Futaba RS306MD-DF** và ảnh horn nhôm lắp trên trục. Số đọc ảnh thước cơ là ước lượng, không phải phép đo chuẩn bằng CMM. Đặc biệt ảnh đặt hàm thước trong lỗ không xác định được chính xác tâm lỗ, chiều dày bích hoặc mặt chuẩn.

| Hạng mục | Kích thước CAD (mm) | Căn cứ |
|---|---:|---|
| Vỏ servo | 35,8 × 19,6 × 25 | IMG_3306, IMG_3307 phù hợp bao Rev B; dày tối đa lấy từ họ RS30x |
| Tâm trục cách đầu gần | 8,8 | Rev B / tài liệu họ servo, cần thử cradle |
| Then hoa chủ động | 25T, danh nghĩa Ø6 | Người dùng báo horn nhôm 25T; IMG_9593 cho thấy horn đã lắp; hình học then là proxy, không chế tạo spline |
| Đĩa nhôm chủ động | Ø18,6 | IMG_3296 xấp xỉ 18–19 |
| 4 lỗ horn nhôm | PCD Ø13,4, lỗ Ø2,7 đại diện | IMG_3297, IMG_3298 + tỷ lệ ảnh; PCD là ước lượng |
| Gá nhựa chủ động | 4 lỗ dạng radial slot Ø2,9, tâm ±0,5 theo bán kính; lỗ tâm Ø6 | Cho phép bù PCD nhỏ; cần kiểm tra đúng vít |
| Free horn nguyên bản | Ø17, 7 lỗ, lỗ tâm Ø5,8, rãnh dây 2,5 | IMG_3299–3305, hình dáng phù hợp BS0168; kích thước danh nghĩa họ RS30x |
| Gá nhựa free horn | 4 lỗ Ø2,2 có bù bán kính ±0,35; lỗ tâm Ø7, rãnh dây 3,4 | Lắp 4 lỗ chéo, chừa cáp |
| Mặt ghép nhôm so với tâm | +16,0 | IMG_9593 đọc khoảng 27 mm từ mặt horn đến mặt kia của case; giả định nên thử gauge |
| Mặt ghép free horn so với tâm | −14,5 | Tham chiếu BS0168; chưa đo tổ hợp thật |
| Khoảng cách 2 mặt ghép | 30,5 | **Giả thiết CAD; in gauge 04 để kiểm chứng** |
| Càng in | dày 3,2 | Thiết kế riêng, chưa test tải |
| Tâm 2 chân | 88 | Bản tối ưu cửa sổ nghiêng hông |
| Tâm các khớp cách nhau | 46 | Giảm chiều cao so với bản thử đầu 50 mm |
| Bao toàn robot W × D × H | 152 × 112 × 331,3 | CAD |
| Bàn chân cứng | 50 × 78 | Đế TPU rời 48 × 76 × 3 |

Đối chiếu hãng:
- Futaba chuẩn S6: trục danh nghĩa 6 mm, 25 răng: https://www.futaba.co.jp/en/product/industrial_servo/lineup/parts_accessories/servo_horn
- RS304MD cùng họ: https://www.futaba.co.jp/product/industrial_servo/command_type_servos/rs304md
- Hình dạng horn RS30x: Futaba RS303MR/RS304MD manual Fig. 5.2–5.3: https://d21xsz2za2b5mz.cloudfront.net/6716/1916/2540/RS303MR_RS304MD_118.pdf

Hãng không xác nhận trực tiếp RS306MD-DF theo đúng mã S6 trên trang này. Việc horn có 25 răng **không xác nhận tất cả horn 25T đều cùng kích thước lỗ/mặt bích**. Chỉ dùng đúng mẫu horn nhôm đã thử vừa trên servo của bạn. Không in then hoa nhựa cho mục đích truyền lực.

## 2. Phân bổ servo & ID dự kiến

Trước = −Y, lên = +Z, chân trái = +X. Mỗi chân có 5 khớp:

| Khớp | Trái / phải | Z tâm (mm) | Chức năng |
|---|---|---:|---|
| 1 | ID 1 / 6 | 212 | Hip roll – nghiêng hông |
| 2 | ID 2 / 7 | 166 | Hip pitch – đưa chân trước/sau |
| 3 | ID 3 / 8 | 120 | Knee pitch – gập gối |
| 4 | ID 4 / 9 | 74 | Ankle pitch – gập cổ chân |
| 5 | ID 5 / 10 | 28 | Ankle roll – nghiêng bàn chân |

ID là quy ước đề xuất, chưa ghi vào servo. Tất cả 10 servo nằm dưới thân để giảm khối lượng cao. Không dùng lại checkpoint 8 DOF. Cần xác định hướng góc, zero, ID, giới hạn vật lý, nguồn và feedback từng servo trước khi tích hợp RL.

## 3. In từ dưới lên — ĐỪNG in cả bộ ngay

### Giai đoạn 0 – chỉ in 4 mẫu thử

1. `FitTests/01_25T_AluminumFace.stl`: bắt 4 vít mặt horn nhôm, thử tâm và PCD. Xác nhận mặt gá áp phẳng; không dùng vít để ép horn vào trục.
2. `FitTests/02_FreeHornFace.stl`: thử horn tự do, 4 lỗ bắt, rãnh cáp và độ rơ.
3. `FitTests/03_CaseTailSocket.stl`: đưa đuôi servo vào, xác nhận lỗ vít vỏ, boss và vỏ không bị bó.
4. `FitTests/04_ForkSpan_Gauge.stl`: lắp một servo với hai horn thật; kiểm tra khoảng cách mặt ghép 30,5 mm, đủ chỗ cáp và vít, quay bằng tay nhẹ khi mất nguồn. Nếu không khớp, **dừng**. Đo chính xác khoảng mặt ghép + PCD và chỉnh `DUCK_DRIVE_FACE`, `DUCK_FREE_FACE`, `DUCK_DRIVE_PCD` trong macro rồi làm lại.

### Giai đoạn 1 – phần dưới

Trong `STL/01_Lower/` (13 tệp, mỗi tệp 1 chiếc):
- In `LFoot.stl`, `LSole.stl` trước. Test 1 servo ankle roll, horn trái/phải, độ phẳng khi đặt sàn. Đế cứng + TPU rời có lỗ bắt; nếu bắt vít, bảo đảm đầu vít không chạm sàn (dùng lỗ lõm phù hợp hoặc dán TPU).
- In `LLink4.stl` rồi `LLink3.stl`, `LLink2.stl`, `LLink1.stl`: lần lượt lắp cổ chân pitch, cẳng chân, đùi và hông.
- Sau khi một chân quay thử không tải đạt, in bộ R tương ứng. Mỗi servo cần horn nhôm chủ động và free horn.
- In `Pelvis.stl` để ghép hai chân. Mở `EmoDuck_RS306_10DOF_Lower.FCStd` để xem đúng cụm không vỏ, không pin/mạch tham chiếu.
- Thử với giá đỡ/dây giữ, giới hạn góc thấp, cấp nguồn điều khiển có giới hạn dòng. Chưa thử rơi, va đập hoặc đi tự động.

### Giai đoạn 2 – phần trên

`STL/02_Upper/`: carrier ESP32, IMU, hai mạch nguồn/bus, BodyShell, HeadShell, Bill và 2 mắt. Vỏ thân bắt 4 vít qua pelvis; đầu bắt 2 vít từ bên trong vỏ tháo rời; mỏ có 2 lỗ mồi, mắt dùng keo/dán. Phía sau đầu mở để thao tác. Vỏ tháo được để bảo trì. Không in mạch/pin/servo/horn kim loại.

In PETG hoặc PA phù hợp cho khớp sau kiểm tra; TPU cho đế. Gợi ý thử FDM nozzle 0,4 mm, layer 0,2 mm, 4–5 perimeter, 30–40% infill cho gá chịu lực, không coi là kiểm chứng độ bền. Bàn chân đế phẳng đặt xuống bàn in; chọn gá càng nằm trên một mặt lớn và support nếu cần, tránh support kẹt trong lỗ/rãnh. Vỏ thân/đầu có hướng base-down, thành ước chừng 1,6–2 mm nhưng độ dày thay đổi theo loft; xem trước đường chạy slicer ở chóp. Chi tiết nằm riêng đã dịch về mặt bàn z=0; file không phải G-code.

## 4. Linh kiện

| Linh kiện | SL |
|---|---:|
| RS306MD-DF | 10 |
| Horn nhôm 25T đúng mẫu (Ø~18,6, 4 lỗ) | 10 |
| Free horn loại 7 lỗ có rãnh cáp | 10 |
| ESP32-S3 | 1 |
| IMU (gắn cứng với pelvis) | 1 |
| Bus servo half-duplex / board chuyển mức phù hợp | 1 |
| Bộ nguồn servo dòng đủ cho 10 servo + nguồn logic riêng | 1 bộ |
| Pack 2S | 1 |
| Vít lõi servo đúng loại, vít horn và free horn | theo 10 khớp |
| Vít/đai ốc cho vỏ, dây rút, strain relief | theo lắp thử |

Bố trí mô hình: pin envelope 70 × 37 × 21 mm, ESP32-S3 51 × 23 × 8 mm, IMU 18 × 12 × 5 mm, 2 mạch 18 × 20 × 9 mm. Đây là bao hình dự phòng, chưa xác nhận phiên bản board, đầu USB, jack và cáp. Board trên carrier tháo rời có khe dây rút. Không cấp nguồn 10 servo từ ESP32. LiPo 2S khi đầy có thể 8,4 V, cao hơn 7,4 V danh nghĩa; phải đối chiếu điện áp thực cho phép và dùng nguồn servo ổn áp thích hợp, chung GND và buffer tương thích mức điện áp. Chưa xác nhận sơ đồ 74HC126, pinout hay dòng đỉnh thực tế; không có firmware điều khiển phần cứng ở bản này.

## 5. Kết quả kiểm tra

- 10 servo, 22 chi tiết in, 4 mẫu fit, toàn bộ mesh xuất từ BRep kín.
- Không có giao thoa thể tích >0,08 mm³ ở tư thế CAD trung tính giữa các khối thân servo, horn, kết cấu, đế và linh kiện.
- Các góc được thử theo từng khớp riêng, bước 5°, các khớp còn lại ở zero và không tính dây/ground/tải. Xem `motion_check.json`.
  - Hip roll: L −15° đến +30°, R −30° đến +15°; giới hạn vào trong do hai chân/đế chạm nhau.
  - Hip pitch: ±50° cả hai chân.
  - Knee pitch: ±65°.
  - Ankle pitch: ±50°.
  - Ankle roll: ±25°.
  - **Đây không phải giới hạn vận hành phần cứng hay chứng minh robot giữ thăng bằng**. Không bật tất cả các góc này đồng thời; cần kiểm tra quỹ đạo kết hợp, dây cáp, tải và điều khiển.
- Thể tích nhựa CAD toàn bộ khoảng 242,65 cm³: phần dưới 174,28 cm³; phần trên 68,37 cm³. Nếu toàn bộ đặc và quy đổi PETG ~1,27 g/cm³, tương đương ~308 g (phần dưới ~221 g); TPU, mật độ thực, thành, infill và support làm lượng filament thực khác. Lấy con số từ slicer trước khi in.
- Servo và horn nhôm không tính trong thể tích nhựa; khối lượng tổng cần cân sau lắp.

## 6. Tệp và tái tạo

- `EmoDuck_RS306_10DOF.FCStd` – toàn bộ CAD, nhóm servo trái, servo phải, torso, cover.
- `EmoDuck_RS306_10DOF_Lower.FCStd` – chỉ hai chân và pelvis, để lắp theo thứ tự.
- `EmoDuck_RS306_10DOF.step` – định dạng CAD trao đổi.
- `EmoDuck_RS306_10DOF_Preview.png` – kết xuất từ tessellation CAD thực.
- `BuildDuck.FCMacro` – nguồn tạo lại; dựa vào Rev B và HornFit macro trong `../components/RS306MD/`; không ghi đè V1–V4.
- `check_motion.py`, `validation.json`, `motion_check.json` – kiểm tra hình học.
- `RestoreDuckView.FCMacro` – dự phòng nếu FreeCAD mở file mà không thấy robot: mở file, chạy macro hoặc bấm 0 rồi V,F. Hai FCStd có metadata view; chưa thao tác trên desktop GUI.
