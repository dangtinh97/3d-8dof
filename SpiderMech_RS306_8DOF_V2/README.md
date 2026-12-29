# SpiderMech RS306MD-DF — 8 DOF, prototype V2

CAD riêng theo hai ảnh concept người dùng cung cấp: thân thấp, bốn chân chéo chữ X, khung hở, đùi ngắn và cẳng cong có ô rỗng. V2 thay hai má song song bằng hai má cong hội tụ vào đầu chân hẹp, bổ sung khung giàn hở phía trên và vành đùi khoét rỗng. Hình mắt màn hình chỉ minh họa trong preview, không nằm trong CAD. **Chỉ dùng 8 servo, 2 mỗi chân.** Không có servo thứ 9/10 hay hộp màn hình.

## Hình học
- X hướng trước, Y sang trái, Z lên. Khớp hông và gối cùng mặt phẳng chân; bốn mặt phẳng quay 45° so với trục thân. Cách bố trí này phù hợp hai ảnh, không phải hip yaw + knee pitch. Di chuyển ngang/xoay hướng bị giới hạn bởi động học 2 DOF, có thể cần trượt chân.
- Tâm hông (±50, ±38, 58) mm, đùi 48 mm, nghiêng lên 20° ở tư thế mẫu.
- Tâm gối cao 74,42 mm, tâm gối đến tâm tiếp xúc chân 80,73 mm (ảnh concept ghi 70/80 mm không nhất quán; lấy 80 mm theo khoảng tâm).
- Bao tư thế mẫu: **229,10 × 205,10 × 130,54 mm**. Đế thấp 96,75 × 72,75 mm; tấm trên 72 × 92 mm gồm tai màn hình.
- Pin giả lập 70 × 37 × 21 mm, lắp dưới đế bằng hai dây đai; chưa đo pack thực. Đáy pin 23,6 mm trên sàn ở tư thế mẫu.
- Màn tích hợp ESP32-S3 ES3C28P, LCDWIKI V1.0: PCB 86 × 50 mm, tâm lỗ 78 × 42 mm, tổng dày 10,60 mm. Hai giá đỡ nghiêng lùi 25° so với phương thẳng đứng, mỗi giá 2 lỗ Ø3,2 mm xuyên, boss đỡ riêng 6 mm, có ô rỗng. Không có hộp màn hình. Đường kính lỗ board có thể khác theo bản; dùng vít phù hợp sau kiểm tra. Bo và đầu nối mặt sau là bao hình, chưa đánh giá lối USB, khe thẻ, cáp.
- Nguồn board: https://www.lcdwiki.com/res/ES3C28P/ES3C28P_Size.pdf (V1.0) và https://www.lcdwiki.com/res/ES3C28P/ES3C28P_ES2N28P_Specification_V1.0.pdf (mục 5.1).

## Giao diện servo (ước lượng ảnh, thử thực tế trước)
- Bao Rev B 35,8 × 19,6 × 25 mm; horn nhôm **25T thương mại đúng mẫu** OD 18,6 mm; PCD 4 lỗ 13,4 mm, khe bù bán kính ±0,5 mm.
- Bánh đỡ đen nguyên bản OD 17 mm; bốn lỗ chéo với bù bán kính ±0,35 mm, rãnh thoát dây 3,4 mm. Không bỏ bánh đỡ và không in then hoa nhựa truyền lực.
- Mặt ghép hai bên +16 và −14,5 mm, khoảng mặt ghép **30,5 mm giả định**, càng dày 3,5 mm. Coupon 04_ForkSpan_Gauge.stl kiểm tra khoảng cách; coupon trước đây dày 3,2 mm nhưng cùng khoảng mặt ghép. Nếu không vừa sửa thông số và xuất lại.
- Cốc đuôi servo với 4 khe vít vỏ có độ bù. Không dùng vít quá dài xuyên vào bộ truyền động, không ép then hoa bằng nhựa.

## File và lắp từ dưới lên
- SpiderMech_RS306_8DOF_V2.FCStd: cụm BRep có tên từng bộ phận, cả servo, horn, pin, màn. RestoreSpiderView.FCMacro nếu FreeCAD mở ra chưa fit view/màu. Không phải mô hình đã lắp thật hoặc file Assembly có constraints.
- SpiderMech_RS306_8DOF_V2.step: cụm trung tính; STL/: 16 chi tiết nhựa/TPU; FitTests/: 4 mẫu giao diện từ dự án trước.
- BuildSpider.FCMacro: nguồn dựng theo kích thước, gọi hình servo và helper từ ../EmoDuck_RS306_10DOF/BuildDuck.FCMacro cùng ../components/RS306MD/. ZIP chứa các phụ thuộc tối thiểu theo cấu trúc thư mục đồng cấp, có thể giải nén để tái sinh CAD hoặc xem/in trực tiếp.
- validation.json: thể tích, tâm trục, 7 nhóm tư thế; export_verification.json: tái mở CAD/STEP và kiểm tra STL kín.

**Không in một lúc 16 chi tiết.**
1. In 4 coupon FitTests. Thử mặt horn nhôm, free horn, dây, cốc đuôi và khoảng 30,5 mm.
2. In một FLTibia.stl + FLPad.stl (TPU), lắp hai mặt servo gối vào càng, kiểm tra 4 vít mỗi mặt đúng mẫu. Lắp pad, vít chìm dưới TPU.
3. In FLCoxa.stl, lắp servo hông và gối. Kiểm tra chuyển động với góc hạn chế và nguồn có giới hạn dòng. Kiểm tra lối đi dây và tháo servo.
4. Khi một chân đạt, in coxa/tibia/pad ba chân còn lại và BaseChassis.stl. Bắt cốc hông, luồn dây, lắp pin sau các vít trụ.
5. In TopDeck.stl, kiểm tra chỗ bus servo, nguồn và IMU (bao board tham chiếu). ScreenMountL.stl, ScreenMountR.stl bắt vào tấm trên bằng 4 vít; gắn PCB bằng 4 vít qua boss. Kiểm tra mặt sau, USB và khe thẻ trước khi cấp điện.

## In và vật liệu
- 16 mesh BRep đều kín: 4 coxa + 4 tibia + 4 pad + đế dưới + đế trên + 2 giá màn. Rigid 139,46 cm³, TPU 3,38 cm³ **thể tích hình học đặc**. PETG 1,27 g/cm³, khối lượng đặc khoảng 177 g rigid; nhựa thực phụ thuộc infill, perimeter, support và slicer. Tấm/càng mỏng sẽ gần đặc ngay cả khi infill thấp.
- Đề xuất thử PETG/PA phù hợp, 0,2 mm layer, 4–5 perimeter cho gá khớp. Pad TPU.
- Đế, tấm trên, pad và giá màn có mặt chuẩn đặt bàn; coxa/tibia có hai má và cầu nối, khi đặt một má phẳng cần support má trên hoặc đổi hướng theo preview slicer. Tránh support kín lỗ vít/rãnh dây. Không có G-code, chưa FEA hay test va đập.
- Cần 8 RS306MD-DF, 8 horn nhôm, 8 free horn đúng mẫu, vít horn/case đúng loại, vít M3 phù hợp cho tấm trên/gá màn, vít M2.5 cho pad, 4 vít PCB đúng kích cỡ, dây đai pin, IMU, bus serial half duplex và nguồn phù hợp. Không cấp servo từ chân ESP32. Chưa làm sơ đồ điện/firmware.

## Kiểm tra kỹ thuật
- 8 case servo, 84 Part::Feature (kể cả phụ kiện/linh kiện tham chiếu), 16 STL kín, STEP đọc lại thành công.
- 7 nhóm tư thế tĩnh không có giao thể tích > 0,12 mm³ giữa khối cứng kiểm tra. Không kiểm tra dây mềm, chi tiết vít/cốt có tiếp xúc chủ đích, sàn hay quỹ đạo liên tục. Không phải hành trình được phép vận hành và **không chứng minh tự đứng dậy/đi được**.
- Để test RL thật cần xây mô hình động học, khối lượng, quán tính, giới hạn, mô-men, ma sát và bộ điều khiển RS306 đúng thực tế. 2 khớp pitch chéo có thể gây trượt chân khi bước; lật ngửa có thể không tự phục hồi do thiếu khớp roll/yaw. Chưa huấn luyện RL.
