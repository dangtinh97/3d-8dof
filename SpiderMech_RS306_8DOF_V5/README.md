# SpiderMech RS306MD-DF V5 — gờ đỡ liền, bỏ horn phụ

Bản V5 theo xác nhận của người dùng: **mặt sau servo phẳng**, bỏ bánh horn phụ duy nhất, làm gờ nhô trực tiếp trên càng và chừa lối dây. Giữ cẳng một bên theo V4, hốc âm horn chính 1,5 mm. Không ghi đè V4.

## Thiết kế

- 8 servo RS306MD-DF, 4 hông yaw + 4 gối pitch. Dùng 8 bánh nhôm 25T, còn 2 dự phòng. Không lắp bất kỳ horn phụ nào, không in horn phụ, không có lỗ M2 phía gờ. 1 horn phụ gốc không dùng.
- Mặt sau servo phẳng theo người dùng; bỏ các chi tiết trục phụ nhô minh họa trong CAD cũ. Gờ đỡ là một phần của càng U, không phải bánh xoay rời.
- Ảnh IMG_3300 đọc xấp xỉ 7 mm ở vùng gờ tâm; không phải phép đo chính xác đường kính lỗ bo tròn. Áp dụng yêu cầu nhỏ hơn 0,5 mm: gờ mặc định Ø6,5 mm. Có mẫu Ø6/6,25/6,5/6,75/7 mm. Nếu kích thước đo chính xác khác 7 mm, đặt biến môi trường SPIDER_REAR_PAD_OD = số đo - 0,5 (mm) khi dựng lại.
- Gờ cao 3,2 mm, còn khe danh nghĩa 0,3 mm tới mặt sau phẳng trong mô hình Rev B. Rãnh hở 3,4 mm thông ra mép trong, cho dây đi ra, không khoét 4 lỗ M2. Kiểm tra đường kính dây và khoảng hở thực.
- Gờ chỉ là cữ đỡ/giới hạn dọc trục nếu thân dịch chuyển, **không thay thế một ổ quay hoặc gối đỡ hướng kính thực sự**. Horn M3 chính vẫn chịu tải uốn và mô-men. Không ép gờ vào vỏ hoặc dây.
- Mặt chủ động: horn nhôm Ø18,6, hốc Ø19,1 sâu 1,5 mm, PCD Ø13,4, 4 lỗ M3 xuyên Ø3,3 (khe bù +/-0,35 mm). Má chính coxa dày 5,1 mm, còn 3,6 mm đáy hốc; cẳng chân một tấm phẳng 6,5 mm, còn 5 mm đáy hốc, tâm gối tới tâm đầu tròn 70 mm trong mặt phẳng.
- **Hốc horn coxa có miệng hở về phía trong ở riêng lớp sâu 1,5 mm**; 4 lỗ M3 ở phần đáy còn nguyên. Điều này cho phép trượt càng U lên bánh đã gắn vào spline khi chưa lắp vít tâm, không phải bẻ càng hay ép gờ. Hốc cẳng chân vẫn tròn kín như V4.
- Giữ đế, màn hình trần ES3C28P (loa/pin có sẵn, bao hình giả định), MPU6050 dưới thân, kích thước tổng thể 203,10 × 231,30 × 126,33 mm (CAD trung tính). Nguồn cấp servo và dây thực tế chưa xác nhận; không dùng pin màn hình nuôi 8 servo.

## Lắp thử trước khi in hết

1. In `FitTests/DriveHorn_Face.stl`, kiểm tra 4 M3 và hốc Ø19,1 × 1,5; thử chiều dài vít theo bề dày thực.
2. In `FitTests/RearPad_D6p5.stl` trước; các cỡ lân cận cũng có trong FitTests. Áp mẫu vào mặt servo thật, kiểm tra khe 0,3 mm và dây đi qua rãnh tự do. Không để nhựa tì vào dây hoặc ép lên vỏ. Mẫu không phải một horn rời dùng trên robot.
3. In gauge `ForkSpan_30p5.stl` để kiểm nghiệm độ rộng hai mặt, đường trượt và gờ phía sau. Test `CaseTailSocket.stl` cho cốc gá case.
4. Lắp bánh nhôm vào spline đúng hướng tâm lỗ, chưa siết vít tâm. Đưa coxa từ phía ngoài hướng vào hông, qua miệng hốc 1,5 mm phía trên và qua rãnh dây phía dưới; sau khi áp mặt, lắp vít tâm qua lỗ giữa và bốn vít M3. Quay bằng tay khi chưa cấp điện. Nếu có cấn, không ép; đo lại kích thước.
5. Lắp một chân và kiểm tra tải nhỏ trước khi nhân ra cả robot. Cẳng một bên làm tăng tải lệch trục chính so với càng hai má; chưa xác nhận bền mỏi, chịu va đập hoặc khả năng đi. Dùng vật liệu in phù hợp, bảo vệ dây, không để servo kẹt.

## Tệp

- FCStd / STEP: cụm BRep có nhóm từng chân, view/màu đã lưu.
- GLB: 59 đối tượng CAD được tessellate trực tiếp từ FCStd, đơn vị mét theo glTF, Y hướng lên. Đây là mô hình hiển thị, không dùng làm dữ liệu in thay STL.
- `SpiderMech_V5_3D.html`: viewer WebGL2 chạy offline, chọn toàn robot, khung in, một chân, coxa hoặc tibia; kéo xoay, cuộn zoom. Có kiểm mã và luồng điều khiển bằng API đồ họa mô phỏng; chưa xác minh render trực tiếp trong trình duyệt vì môi trường chặn khởi chạy Chrome.
- STL: 12 chi tiết vật lý, không có horn phụ. FitTests: 8 mẫu kiểm tra. 
- `RearPad_V5.png` và hai ảnh tổng cấu hình là ảnh render trực tiếp từ mesh CAD, không phải hình ảnh AI.
- Macro và helper đồng cấp trong ZIP. `export_view_mesh.py`, `export_glb.py`, `make_viewer.py` dựng lại GLB/HTML qua FreeCAD (mesh JSON trung gian không kèm gói).

## Kết quả kiểm tra

Đã mở lại FCStd: 59 Part::Feature, 8 servo, 8 horn nhôm, 0 horn phụ; STEP 147 solid. 20 STL kín, sai khác volume STL/BRep của chi tiết in <3%. Kiểm tra 32 lỗ M3, 8 hốc horn chính, 4 gờ và rãnh dây qua probe. 6 tư thế CAD mẫu không giao thể tích >0,15 mm³ giữa chi tiết cứng được kiểm tra; 11 vị trí dọc đường trượt coxa FL (30 → 0 mm) không giao thoa với thân servo, horn nhôm và đế; không có vít tâm khi trượt. Không chứng minh toàn quỹ đạo hay lắp vật thật. Tổng thể tích nhựa đặc 115,47 cm³ (~146,65 g PETG đặc); slicer quyết định lượng nhựa thực.
