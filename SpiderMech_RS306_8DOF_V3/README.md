# SpiderMech RS306MD-DF · V3 (nhen1)

Bản thiết kế mới theo ảnh chia bộ linh kiện `../nhen1.webp`, không ghi đè V1/V2. **8 servo, 4 chân, 8 DOF**. Đế phẳng, bốn hốc servo bo tròn, coxa chữ U, tibia cong có ba cửa giảm nhựa và chân tròn thu hẹp, gá màn hình trần nghiêng 25° so với phương đứng. Hai khớp vuông góc: hông yaw, gối pitch. Thiết kế không dựa trên các tai bắt vít kiểu servo RC trong ảnh minh họa (RS306MD thực tế không có tai đó).

## Kích thước và nguồn

| Thông số | CAD V3 | Nguồn / lưu ý |
|---|---:|---|
| Thân servo | 35,8 × 19,6 × 25 mm | mô hình Rev B, ảnh 3306/3307 cho thấy dài khoảng 35–36 mm, rộng khoảng 18–19 mm tại vị trí đo; giữ bao hình Rev B bảo thủ |
| Horn động nhôm | Ø18,6 mm | IMG_3296, xấp xỉ đọc thước |
| Vòng tâm 4 lỗ horn nhôm | Ø13,4 mm | IMG_3297/3298, gần đúng từ ảnh; gá có khe điều chỉnh ±0,35 mm theo bán kính |
| 4 lỗ coxa/tibia phía chủ động | Ø3,3 mm + khe ngắn | **vít M3** theo xác nhận người dùng; không mô hình ren |
| Horn trục phụ | Ø17 mm | IMG_3299; theo biên dạng horn gốc |
| 4 lỗ coxa/tibia phía phụ | Ø2,2 mm + khe ngắn | **vít M2** theo xác nhận người dùng; horn in có lỗ mồi Ø1,7 mm |
| Lỗ trục phụ in thử | Ø5,8–6,2 mm | 5 mẫu, mặc định lắp CAD Ø6,0; chọn theo độ rơ thực tế, không ép |
| Khe giữa hai mặt lắp horn | 30,5 mm | ước lượng dựa vào ảnh IMG_9593 và tham chiếu horn sau; cần đo khi lắp cả hai horn |
| Thành càng | 3,6 mm | quyết định thiết kế |
| Đế | 115,04 × 93,04 mm | tăng từ mục tiêu hình tham chiếu 105 × 80 để đủ viền hốc 4 servo thực |
| Đùi (tâm hông–gối) | 51 mm | đủ chỗ coxa và gối thật |
| Cẳng (tâm gối–tâm đầu tròn) | 70 mm | theo nhãn “70 mm” của nhen1 |
| Cao tâm trục khi đứng | 60 mm | tư thế CAD mẫu |
| Kích thước toàn cụm | 237,91 × 215,91 × 126,33 mm | tư thế mẫu |
| ES3C28P | 86 × 50, lỗ 78 × 42 | kích thước danh nghĩa đang dùng từ dự án trước; chưa có ảnh đo PCB |
| Loa, pin màn hình | Ø20 × 5, 30 × 20 × 5 mm | **bao hình giả định** để chừa khe, không mua thêm loa/pin |
| MPU6050 | PCB 18 × 19 mm, lỗ cách 15 mm | bao hình module tham khảo, chưa biết loại PCB thực |

Ảnh chụp thước không đủ để xác nhận đến 0,01 mm. Tâm trục, bước lỗ vít vỏ, chiều nhô horn và kích thước PCB phải kiểm tra bằng vật thật. Tất cả kích thước theo mm.

## Linh kiện và vít

- 8 RS306MD-DF (4 hông, 4 gối), **8 horn nhôm 25T có sẵn**, 2 horn nhôm để dự phòng. Không in then hoa nhựa chịu mô-men.
- 1 free horn gốc (đặt ở gối FL trong CAD), **7 free horn thử in** cùng dạng có rãnh dây. Không dùng horn nhôm 25T thay cho trục tự do. Dùng horn gốc hoặc phụ kiện đã kiểm chứng nếu bản in bị rơ/nứt.
- 4 điểm bắt vít mỗi mặt: 32 vít M3 cho 8 horn chính, 32 vít M2 cho 8 horn phụ; vít tâm giữ horn là phụ kiện riêng. Chiều dài vít chọn sau khi đo bề dày thực của horn, chiều sâu ren và khe với vỏ. Không siết vít quá dài chạm vỏ.
- Gá case dùng các lỗ/gờ vỏ kiểu RS306 tham chiếu và khe bù dọc. Không thay tùy tiện vít vỏ bằng M2/M3 của horn. Đo và dùng vít đúng chuẩn case.
- ES3C28P bare board với loa + pin nhỏ đã có; 1 MPU6050 dưới giữa thân. Giữ chỗ dây/USB. Không có hộp màn hình.
- Nguồn công suất cho 8 servo, bus half-duplex, dây và bảo vệ vẫn cần chuẩn bị; không cấp 8 servo từ pin nhỏ 3,7 V của màn hình hay từ chân ESP32. Không đặt một pin servo chưa biết kích thước vào mô hình. Hai khe dây/đai trên thân cho phép bố trí sau khi chọn nguồn. 

## Quy trình kiểm tra trước khi in toàn bộ

1. In `FitTests/DriveHorn_Face.stl`: thử horn nhôm thật, bốn vít M3; kiểm tra mặt bích áp sát và vít tâm có thể thao tác.
2. In một hoặc vài `FitTests/FreeHorn_B58.stl` … `FreeHorn_B62.stl`; thử trục sau và vít M2. Ø 5,8–6,2 mm là đường kính **lỗ trục**, không phải lỗ vít. Đảm bảo quay nhẹ trên trục sau, không kẹp dây. Chọn đúng biến thể rồi in đủ 7 chiếc. `STL/FreeHorn_Print7.stl` là bản mặc định B60, chỉ chứa 1 chiếc.
3. `FitTests/ForkSpan_30p5.stl` kiểm tra hai mặt horn đã lắp, không ép càng vào. `FitTests/CaseTailSocket.stl` kiểm tra cốc đuôi và vị trí vít vỏ. Nếu không đúng thì sửa tham số trước khi in kết cấu.
4. In một chân `FLCoxa.stl` + `FLTibia.stl`. Luồn dây trục sau qua rãnh trước khi siết. Lắp horn kim loại vào trục chính trước, đưa U-fork qua case từ phía đầu, lắp free horn vào trục tự do và bắt đúng vít M2. Bắt 4 vít M3 qua càng vào horn chính. Lắp servo gối vào cốc đuôi và kiểm tra chuyển động tay khi chưa cấp điện.
5. Kiểm tra dây, độ rơ, vít, khả năng tháo/lắp và chịu tải nhẹ. Sau đó in cả bốn coxa/tibia và đế. Lắp từng servo vào hốc, cố định đuôi vào cốc gá đúng vị trí. Không dựa duy nhất vào ma sát hốc.
6. Gá màn hình riêng: thử 4 tâm lỗ PCB. Khung nằm phía sau; 4 trụ khoảng cách tạo vùng trống cho linh kiện, loa và pin đã có. Đo vị trí cổng USB/đầu nối thực. MPU6050 gắn dưới thân bằng 2 spacer; kiểm tra trục cảm biến trong firmware.
7. Gắn vật liệu chống trượt thích hợp vào đầu chân tròn. Lỗ Ø5,2 mm xuyên đầu tròn là phương án gắn trục/chụp chân, không phải lỗ bắt horn.

Gợi ý thử PETG hoặc PA phù hợp, layer 0,2 mm, 4–5 đường thành cho chi tiết kết cấu; support ở má trên càng, không lấp các lỗ vít/rãnh dây. Cần thử độ bền horn phụ in dưới tải nhỏ trước, không xem horn in là phụ kiện đã chứng nhận. Tổng thể tích đặc khoảng 123,95 cm³ (đã tính 7 free horn), tương đương khoảng 157 g PETG nếu đặc hoàn toàn; slicer mới là căn cứ lượng filament thực.

## Tệp

- `SpiderMech_RS306_8DOF_V3.FCStd`: cụm CAD BRep, nhóm thân/chân, thuộc tính MotionLink và MechanicalRole, có view/màu lưu sẵn. Đây là cụm hình học, không phải FreeCAD Assembly với ràng buộc chuyển động.
- `SpiderMech_RS306_8DOF_V3.step`: hình học STEP.
- `SpiderMech_V3_Preview.png`, `SpiderMech_V3_PrintParts.png`: ảnh render từ hình học CAD/STL, không phải ảnh AI.
- `STL/`: 13 loại/tệp in, tổng 19 chi tiết vật lý (tính 7 horn phụ).
- `FitTests/`: 8 mẫu in thử; in trước khi in toàn bộ.
- `BuildSpider.FCMacro`: nguồn tham số; cần hai thư mục tham chiếu đồng cấp trong ZIP. Có thể đặt SPIDER_DRIVE_FACE, SPIDER_FREE_FACE, SPIDER_FREE_BORE trước khi chạy. `RestoreSpiderView.FCMacro`: chạy nếu FreeCAD chưa tự fit view.
- `validation.json`, `export_verification.json`: kiểm tra hình học/hoạt động mẫu.

## Kiểm tra đã thực hiện

- Mở lại FCStd: 75 Part::Feature, đúng 8 servo + 8 horn nhôm + 1 free horn gốc + 7 free horn mẫu.
- STEP đọc lại thành công, 163 solid. 21 STL (13 chi tiết + 8 mẫu) kín; thể tích mesh chi tiết sai lệch <3% so với BRep.
- 64 lỗ của 8 khớp được thử bằng hình trụ Ø3 hoặc Ø2 xuyên càng; không cấn với vít danh nghĩa trong CAD.
- 6 tư thế mẫu (trung tính, yaw +/-20°, pitch +/-20°, và cặp chéo) không giao thể tích >0,15 mm³ giữa bộ phận cứng đã kiểm tra.
- **Không** chứng minh toàn bộ quỹ đạo, khoảng hở dây, sàn, tải, độ bền, lắp thực, khả năng đi hay tự đứng dậy. Không coi ±20° là giới hạn servo đã phê duyệt. 
