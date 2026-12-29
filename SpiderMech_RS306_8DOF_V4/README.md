# SpiderMech RS306MD-DF V4 — cẳng đơn một bên

V4 theo hai phản hồi người dùng: hốc lắp âm horn chính sâu 1,5 mm và **cẳng chân chỉ có một má cong, bắt trực tiếp vào horn nhôm 25T**, giống `nhen1.webp`. Không có má bên trục phụ, không có cầu ngang đầu chân. Giữ đế và gá màn hình V3, giữ 4 coxa chữ U vì mẫu tham chiếu có coxa chữ U. Không ghi đè V3.

## Kích thước và phần cứng

- 8 servo RS306MD-DF, 4 yaw + 4 pitch; 8 horn nhôm 25T, 2 dự phòng.
- 4 coxa: mỗi càng U có 4 lỗ xuyên M3 Ø3,3 mm phía horn chủ động và 4 lỗ xuyên M2 Ø2,2 mm phía free horn. Má chính dày 5,1 mm, khoét âm 1,5 mm còn 3,6 mm; má phụ dày 3,6 mm.
- 4 tibia: mỗi chân chỉ **một tấm phẳng 6,5 mm**, dọc theo mặt horn chủ động, 4 lỗ M3 Ø3,3 mm, có khe bù bán kính ±0,35 mm. Tâm đầu tròn cách tâm gối 70 mm trong mặt phẳng tấm. Hốc mặt trong Ø19,1 mm, sâu 1,5 mm, giữ đáy dày 5 mm; vành gá Ø26 mm. Đầu chân Ø12 mm có lỗ Ø5,2 mm để bố trí chống trượt.
- Hông dùng 1 free horn gốc + 3 free horn in thử. Không có free horn ở các gối; giữ trục sau/đường dây của servo nguyên vẹn. 32 vít M3 cho các horn chính và 16 vít M2 cho các horn hông, vít tâm giữ horn riêng. Kiểm tra chiều dài ren thật; không để vít chạm vỏ.
- Hướng lắp trục gối đối xứng qua thân, cả hai bên đều có tấm cẳng ở phía ngoài.
- Giữ mặt lắp horn theo V3: Ø18,6 mm, PCD Ø13,4 mm, khoảng 30,5 mm giữa mặt ghép hông. Các giá trị là xấp xỉ từ ảnh đo/đời servo tham chiếu, chưa có đo kiểm lắp thực.
- Đế 115,04 × 93,04 mm, tâm gối cao 60 mm, đùi 51 mm; kích thước cụm đứng mẫu 203,10 × 231,30 × 126,33 mm.
- ES3C28P (màn hình trần), loa và pin nhỏ 3,7 V đã có: giữ bao hình giả định V3, không bổ sung hộp. Gá 25° so với phương đứng. MPU6050 dưới giữa thân. Nguồn riêng cho servo và bus chưa được chọn, không cấp từ pin nhỏ 3,7 V của màn.

## Vật liệu và lắp thử

| | V3 hai má | V4 một má |
|---|---:|---:|
| Một tibia | 9,498 cm³ | 7,730 cm³ |
| Tổng thể tích đặc (kể cả horn in) | 123,95 cm³ | 119,34 cm³ |
| PETG đặc, ước tính 1,27 g/cm³ | 157,4 g | 151,6 g |
| Số free horn in thêm | 7 | 3 |

Phần cẳng giảm 18,6% thể tích; tổng nhựa giảm 3,7%. Filament thực tế phụ thuộc slicer. Cẳng STL đã xoay mặt hốc lên, mặt ngoài phẳng đặt bàn in, giảm support so với V3. Hốc âm là mặt tiếp xúc servo, không phải mặt ngoài. Không lấy PETG 6,5 mm làm kết luận về độ bền. Một má tạo tải uốn lệch lên trục chính và ổ đỡ servo; ưu tiên kiểm tra khớp thật dưới tải thấp, hạn chế va đập, không ép chân khi kẹt.

1. In `FitTests/DriveHorn_Face.stl`, kiểm tra đúng 4 lỗ M3 thật. Mẫu có hốc Ø19,1 mm sâu 1,5 mm, dày 6,5 mm như cẳng thật; lật hốc hướng lên khi in. Kiểm tra chiều dài vít cho coxa riêng (đáy còn 3,6 mm).
2. In `FitTests/FreeHorn_B58.stl` … `FreeHorn_B62.stl`, chọn lỗ trục có độ rơ nhỏ và quay nhẹ, bắt vít M2 lỗ mồi Ø1,7 mm. In đủ 3 nếu mẫu đạt; `STL/FreeHorn_Print3.stl` chỉ là 1 chi tiết Ø6,0 mm mặc định. Kiểm tra khe hông bằng `ForkSpan_30p5.stl`, gá case bằng `CaseTailSocket.stl`.
3. In một `FLCoxa.stl` + `FLTibia.stl`, lắp đúng horn kim loại, lỗ trục tâm tiếp cận được, dây gối đi từ phía trục phụ không bị tấm chân che. Đo kiểm thực trước khi in ba chân còn lại.
4. Đo lại PCB ES3C28P, vị trí loa, pin, USB và MPU6050 trước khi bắt vào gá. Chi tiết điện và quy trình thử tải khác xem README V3.

## Tệp và kiểm tra

- `SpiderMech_RS306_8DOF_V4.FCStd`, `.step`: cụm BRep có nhóm chân/thân. Có camera màu lưu sẵn; chạy `RestoreSpiderView.FCMacro` nếu cần.
- `STL/`: 13 tệp, 15 chi tiết vật lý (3 free horn in); `FitTests/`: 8 tệp.
- `SpiderMech_V4_Preview.png`, `SpiderMech_V4_PrintParts.png`: render CAD thực.
- Build source dùng thư mục helper đồng cấp trong ZIP. `validation.json`, `export_verification.json` chứa các kết quả kiểm tra.
- Đã mở lại FCStd (71 Part::Feature; 8 servo, 8 horn nhôm, 1 free horn gốc, 3 free horn in). STEP hợp lệ, 159 solid; 21 STL kín. 48 lỗ M3/M2 kiểm bằng hình trụ vít danh nghĩa xuyên qua càng. 8 hốc âm được kiểm không có hình học lấn vào vùng hốc và có đáy còn vật liệu. Sáu tư thế mẫu trung tính, yaw ±20°, pitch ±20° và cặp chéo không phát hiện giao thoa cứng >0,15 mm³.
- Chưa kiểm tra lắp vật thật, tải, dây, sàn, toàn bộ quỹ đạo, tuổi thọ hoặc khả năng đi. 
