# SpiderMech V6 — RS306MD 8 DOF

Bản V6 giữ nguyên cơ cấu V5, bổ sung khay pin 2S và các khe dây thật trên chi tiết in. Không sửa các bản V1–V5. Đơn vị mm.

## Bố trí pin, mạch và đường dây

- 2 cell 18650 đặt song song về mặt cơ khí, trục dọc thân. Bao lắp giả định **70 × 40 × 21 mm** gồm hai cell đã bọc; CAD minh họa mỗi cell Ø19 × 69 mm. Đo pack thật kể cả mạch bảo vệ, đầu nối, dây và lớp bọc trước khi in; nếu dùng hộp pin rời có thể cần đổi khay. Không phải thiết kế đấu điện hay bộ pin đã xác nhận.
- Khay tháo rời 76 × 44 mm (phần sàn), dày 2,7 mm, bốn chân gá tới mặt dưới khung, bốn vị trí vít M3 (lỗ thân Ø3,3 mm và lỗ mồi Ø2,7 mm trên trụ). Chọn vít và phương pháp tạo ren phù hợp chi tiết in; không để vít xuyên tới cell. Có gờ chặn hai đầu, lối dây giữa hai gờ và bốn khe 10 × 3,5 mm để buộc đai mềm. Bảo vệ vỏ bọc cell, giữ pack chắc và không siết đai vào cạnh sắc. Khay thấp: khoảng sáng dưới sàn 18,5 mm ở tư thế CAD neutral; cần kiểm tra thực khi gập chân, ngã hoặc bước trên vật cản.
- Khay mạch trên thân sau màn hình 34 × 30 mm, có 6 khe giữ 7 × 3 mm và hai chân gá. Hai khối mạch chỉ là vùng giữ chỗ: 16 × 24 × 5 mm nguồn/BMS hoặc regulator, 14 × 24 × 5 mm bus servo/logic. Cần kích thước thực của mạch, đầu nối và dòng tải trước khi chốt; không cấp trực tiếp pin 2S vào mạch chưa kiểm tra điện áp cho phép. ES3C28P giữ nguyên loa và pin 3,7 V nhỏ; MPU6050 nằm dưới thân, trên pin chính.
- 4 coxa đều thêm lỗ xuyên **7 × 5,5 mm** ở má dưới và móc chữ C gần vỏ servo gối (bore Ø5,5, miệng 3,8). 4 lỗ thân **10 × 6,5 mm**; rãnh hở 3,4 mm của gờ đỡ mặt sau được giữ. Các đoạn màu cam Ø2,5 mm đánh dấu lỗ dẫn dây, không phải bó dây hoàn chỉnh. Lắp dây khi chưa siết khớp, chừa vòng dây động, kiểm tra kích thước đầu giắc, bán kính uốn, vị trí dây ra thật và toàn bộ góc quay trước khi cấp điện. Nếu đầu giắc không lọt qua lỗ kín, phải sửa thiết kế theo kích thước thật, không ép.
- Hốc horn chính Ø19,1 × sâu 1,5; bốn lỗ M3 Ø3,3 mỗi khớp với PCD Ø13,4. Má coxa 5,1 mm ở vùng horn, cẳng một bên dày 6,5 mm. Giữ gờ sau liền càng Ø6,5 × 3,2 mm, khe hở danh nghĩa 0,3 mm từ mặt sau servo, không thêm bánh phụ, không lỗ M2. Vẫn dùng 8 horn nhôm, còn 2 dự phòng và 1 bánh phụ không dùng.

## In thử và lắp

Kiểm tra các mẫu FitTests trước: DriveHorn_Face, RearPad_D6p5 hoặc các cỡ lân cận, ForkSpan_30p5, CaseTailSocket. Không ép gờ vào mặt servo hay dây. Lắp thử một coxa trước; trượt từ ngoài vào bằng hốc horn mở cạnh, lắp vít sau khi đã áp mặt. Kiểm tra đường kính và chiều dài vít thật. Khay pin bắt vào khung từ trên, có thể tháo để lắp pack. Dùng dây đai ở các khe sàn. Không in hàng loạt trước khi thử phần lắp ráp và dây, kiểm tra tải và nhiệt.

## Kết quả kiểm tra CAD

- 77 feature, 8 servo, 8 horn chính, 0 horn phụ. STEP 165 solid.
- 14 STL chi tiết in và 8 STL mẫu thử, tất cả 22 mesh kín; thể tích BRep/STL của chi tiết in lệch dưới 3%.
- 32 lỗ M3 và 8 hốc horn kiểm tra bằng probe; 4 lỗ coxa, 4 móc dẫn, 4 lỗ thân thông; 12 đoạn dây mẫu không giao thể tích với chi tiết cứng ở neutral.
- Khối bao pin 70 × 40 × 21 mm không giao chi tiết cứng ở neutral, không kiểm chứng pack vật lý. 6 tư thế mẫu không có va chạm cứng trên ngưỡng 0,15 mm³; 11 vị trí trượt coxa FL không giao thoa với thân servo, horn và đế.
- Kích thước robot trung tính 203,1 × 231,3 × 126,33 mm. Tổng thể tích nhựa đặc 136,95 cm³; lượng nhựa thực tùy slicer/infill, chưa cân robot.
- Mô hình nguyên mẫu: chưa xác minh độ bền, va chạm liên tục, dây trên toàn quỹ đạo, kích thước điện tử thực, chất lượng in hoặc dáng đi.

## Tệp

- FCStd: mô hình BRep theo nhóm, có view/màu lưu sẵn. STEP: trao đổi CAD.
- STL: từng chi tiết in (không phải servo/horn/cell). FitTests: các mẫu giao diện.
- SpiderMech_V6_3D.html: viewer WebGL2 offline, chế độ pin, khay mạch, lỗ dẫn dây, toàn bộ, coxa, tibia, từng chân. GLB hiển thị trực tiếp từ CAD. Chưa xác nhận mở WebGL trực tiếp trong trình duyệt trên máy người dùng.
- Preview / PrintParts / Wiring PNG: kết xuất trực tiếp từ tessellation CAD, không phải ảnh tạo sinh.
- validation.json, export_verification.json, neutral_check.json, wire_passage_check.json: số đo và kiểm tra.
- BuildSpider.FCMacro / helper: tái dựng model trong FreeCAD. File tham chiếu và toàn bộ helper cần thiết có trong kit.

## Sửa khả năng mở trong FreeCAD

File FCStd chính đã được làm lại metadata hiển thị đầy đủ từ cấu trúc FreeCAD native. Có thêm `SpiderMech_RS306_8DOF_V6_Clean.FCStd` không kèm metadata GUI tùy chỉnh; nội dung hình học của hai file giống hệt. `Open_V6.FCMacro` mở bản Clean và khôi phục màu, độ hiển thị, góc nhìn axonometric cùng Fit All thông qua FreeCAD GUI. Mở macro trực tiếp bằng FreeCAD hoặc chạy từ FreeCAD Macro menu khi đặt cùng thư mục với bản Clean. Cả hai FCStd đã được đọc lại bằng FreeCAD 1.1.4: 90 đối tượng, 77 feature hợp lệ; chưa xác minh mở cửa sổ GUI trực tiếp do môi trường không hỗ trợ OpenGL GUI.
