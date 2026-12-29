# SpiderMech V8 — RS306MD 8 DOF

V8 chỉnh đúng bốn coxa theo yêu cầu: nâng má thụ động 3 mm, bỏ gờ Ø6,5 cao 3,2 mm, giữ má phẳng cách mặt sau servo danh nghĩa 0,5 mm. Không thay đổi cơ cấu khớp, màn hình/IMU, pin, đế, cẳng chân hoặc các chi tiết khác của V7. Không sửa V1–V7. Đơn vị mm.

## Thay đổi coxa V8

- Mặt trong má dưới từ z=45,5 lên z=48,5 (servo hông tại z=60, mặt sau danh nghĩa z=49). Khoảng giữa mặt horn chủ động và mặt trong má dưới 27,5 mm, giảm từ 30,5 mm. Má dưới vẫn dày 3,6 mm, gờ tròn cao đã bỏ hoàn toàn.
- Giữ lỗ chính M3, hốc horn Ø19,1 sâu 1,5 mm, rãnh hở xuyên 3,4 mm ở má dưới, lỗ 7 × 5,5 mm và móc dây servo gối. Không có lỗ M2 hoặc bánh phụ trên má dưới.
- 76 vị trí mẫu riêng má dưới (mỗi chân 19 vị trí, -90° tới +90° bước 10°) không giao thoa với vỏ/vít case servo, khoảng cách nhỏ nhất đo tới vỏ servo 0,5 mm theo CAD. Không có nghĩa robot nguyên cụm có dải hoạt động ±90° không vướng.
- Chỉ FLCoxa.stl, FRCoxa.stl, RLCoxa.stl, RRCoxa.stl thay đổi; 8 STL chi tiết còn lại trùng byte với V7. Nếu đã in V7 thì chỉ cần in lại bốn càng hông. In FitTests/ForkSpan_27p5.stl và thử với servo thật trước.


## Gá PCB theo kích thước tham chiếu

- **GY-521 / MPU6050**: PCB 20,26 × 15,56 × 1,6 mm, hai lỗ Ø3 ở cùng mép, header 1×8 bước 2,54. Khoảng cách tâm danh nghĩa 15,24 mm suy ra từ lưới 2,54 mm trên bản vẽ, chưa đo trên module thật. Kích thước clone có thể khác. Mô hình linh kiện trên PCB (chip, header, bộ ổn áp) là bao hình tham khảo.
- IMU chuyển lên trên vùng giữa khung; trụ Ø7 cao 4 mm tích hợp trực tiếp vào BaseChassis, không cần 2 spacer rời. Mỗi trụ có khe xuyên 3,3 × 4,1 mm, hỗ trợ sai lệch vị trí tâm dọc khoảng ±0,55 mm đã kiểm tra bằng probe vít M2.5. Dùng vít M2.5 xuyên qua PCB + trụ + sàn, vòng đệm và ê-cu phía dưới. Chọn chiều dài vít thực tế, không ép PCB. Nếu chỉ có M2 thì chọn vòng đệm phù hợp; không ép M3 vào lỗ PCB Ø3. In FitTests/GY521_Mount.stl để kiểm tra trước khi in thân.
- **ES3C28P**: theo bản vẽ LCDWIKI CR2025-MI6872 V1.0, trang 12: bo 86 × 50 × 1,6, R3,5, grid tâm 78 × 42, lỗ PCB Ø3,2; LCD/TP 69,2 × 50, dày cụm mặt trước 5,9 kể từ mặt sau PCB, SMD cao tối đa 4,7. Gá có 4 lỗ xuyên Ø3,3, cải thiện OD trụ xuống Ø7. Có vùng tiếp cận USB-C và nút cạnh, không phải mô hình populated PCB chính xác; speaker/pin 1S vẫn giả định bao hình. FitTests/ES3C28P_M3_Pattern.stl dùng kiểm tra khoảng tâm.
- Khay nguồn/bus có 6 khe bắt vít 7 × 3,3; kiểm tra thông Ø3. Chưa có mã PCB nguồn/BMS/mạch bus cụ thể, không bịa bố trí lỗ chính xác. Đo module thật trước khi chốt.

Nguồn kích thước: [LCDWIKI ES3C28P specification](https://www.lcdwiki.com/res/ES3C28P/ES3C28P_ES3N28P%E4%BA%A7%E5%93%81%E8%A7%84%E6%A0%BC%E4%B9%A6_V1.0.pdf#page=12), [GY-521 dimension drawing trang 7](https://manuals.plus/asin/B008BOPN40.pdf#page=7), [hình module và kích thước 20,261 × 15,56](https://dspace.vut.cz/bitstreams/2d28e586-fed5-4e80-8ca9-d84f1794261b/download#page=40).

## Bố trí pin, mạch và đường dây

- 2 cell 18650 đặt song song về mặt cơ khí, trục dọc thân. Bao lắp giả định **70 × 40 × 21 mm** gồm hai cell đã bọc; CAD minh họa mỗi cell Ø19 × 69 mm. Đo pack thật kể cả mạch bảo vệ, đầu nối, dây và lớp bọc trước khi in; nếu dùng hộp pin rời có thể cần đổi khay. Không phải thiết kế đấu điện hay bộ pin đã xác nhận.
- Khay tháo rời 76 × 44 mm (phần sàn), dày 2,7 mm, bốn chân gá tới mặt dưới khung, bốn vị trí vít M3 (lỗ thân Ø3,3 mm và lỗ mồi Ø2,7 mm trên trụ). Chọn vít và phương pháp tạo ren phù hợp chi tiết in; không để vít xuyên tới cell. Có gờ chặn hai đầu, lối dây giữa hai gờ và bốn khe 10 × 3,5 mm để buộc đai mềm. Bảo vệ vỏ bọc cell, giữ pack chắc và không siết đai vào cạnh sắc. Khay thấp: khoảng sáng dưới sàn 18,5 mm ở tư thế CAD neutral; cần kiểm tra thực khi gập chân, ngã hoặc bước trên vật cản.
- Khay mạch trên thân sau màn hình 34 × 30 mm, có 6 khe bắt vít 7 × 3,3 mm và hai chân gá. Hai khối mạch chỉ là vùng giữ chỗ: 16 × 24 × 5 mm nguồn/BMS hoặc regulator, 14 × 24 × 5 mm bus servo/logic. Cần kích thước thực của mạch, đầu nối và dòng tải trước khi chốt; không cấp trực tiếp pin 2S vào mạch chưa kiểm tra điện áp cho phép. ES3C28P giữ nguyên loa và pin 3,7 V nhỏ; GY-521 nằm trên khung thân gần trọng tâm.
- 4 coxa đều thêm lỗ xuyên **7 × 5,5 mm** ở má dưới và móc chữ C gần vỏ servo gối (bore Ø5,5, miệng 3,8). 4 lỗ thân **10 × 6,5 mm**; rãnh hở xuyên 3,4 mm của má dưới được giữ. Các đoạn màu cam Ø2,5 mm đánh dấu lỗ dẫn dây, không phải bó dây hoàn chỉnh. Lắp dây khi chưa siết khớp, chừa vòng dây động, kiểm tra kích thước đầu giắc, bán kính uốn, vị trí dây ra thật và toàn bộ góc quay trước khi cấp điện. Nếu đầu giắc không lọt qua lỗ kín, phải sửa thiết kế theo kích thước thật, không ép.
- Hốc horn chính Ø19,1 × sâu 1,5; bốn lỗ M3 Ø3,3 mỗi khớp với PCD Ø13,4. Má coxa 5,1 mm ở vùng horn, cẳng một bên dày 6,5 mm. Má sau phẳng cách vỏ danh nghĩa 0,5 mm; không bánh phụ, không gờ cao, không lỗ M2. Vẫn dùng 8 horn nhôm, còn 2 dự phòng và 1 bánh phụ không dùng.

## In thử và lắp

Kiểm tra các mẫu FitTests trước: DriveHorn_Face, FlatRearCheek, ForkSpan_27p5, CaseTailSocket. Không ép má dưới vào mặt servo hay dây. Lắp thử một coxa trước; trượt từ ngoài vào bằng hốc horn mở cạnh, lắp vít sau khi đã áp mặt. Kiểm tra đường kính và chiều dài vít thật. Khay pin bắt vào khung từ trên, có thể tháo để lắp pack. Dùng dây đai ở các khe sàn. Không in hàng loạt trước khi thử phần lắp ráp và dây, kiểm tra tải và nhiệt.

## Kết quả kiểm tra CAD

- 2 trục bắt vít GY-521, 4 kiểm tra khe bù, vùng đầu vít/dụng cụ 7 mm phía trên PCB thông; 4 vị trí M3 ES3C28P, 6 khe M3 khay mạch đều thông.

- 82 feature, 8 servo, 8 horn chính, 0 horn phụ. STEP 177 solid.
- 12 STL chi tiết in và 6 STL mẫu thử, tất cả 18 mesh kín; thể tích BRep/STL của chi tiết in lệch dưới 3%.
- 32 lỗ M3 và 8 hốc horn kiểm tra bằng probe; 4 lỗ coxa, 4 móc dẫn, 4 lỗ thân thông; 12 đoạn dây mẫu không giao thể tích với chi tiết cứng ở neutral.
- Khối bao pin 70 × 40 × 21 mm không giao chi tiết cứng ở neutral, không kiểm chứng pack vật lý. 6 tư thế mẫu không có va chạm cứng trên ngưỡng 0,15 mm³; 11 vị trí trượt coxa FL không giao thoa với thân servo, horn và đế.
- Kích thước robot trung tính 203,1 × 231,3 × 128,15 mm. Tổng thể tích nhựa đặc 134,75 cm³; lượng nhựa thực tùy slicer/infill, chưa cân robot.
- Mô hình nguyên mẫu: chưa xác minh độ bền, va chạm liên tục, dây trên toàn quỹ đạo, kích thước điện tử thực, chất lượng in hoặc dáng đi.

## Tệp

- FCStd: mô hình BRep theo nhóm, có view/màu lưu sẵn. STEP: trao đổi CAD.
- STL: từng chi tiết in (không phải servo/horn/cell). FitTests: các mẫu giao diện.
- SpiderMech_V8_3D.html: viewer WebGL2 offline, chế độ pin, khay mạch, lỗ dẫn dây, toàn bộ, coxa, tibia, từng chân. GLB hiển thị trực tiếp từ CAD. Chưa xác nhận mở WebGL trực tiếp trong trình duyệt trên máy người dùng.
- Preview / PrintParts / Wiring / Electronics / RearCheek PNG: kết xuất trực tiếp từ tessellation CAD, không phải ảnh tạo sinh.
- validation.json, export_verification.json, neutral_check.json, wire_passage_check.json, rear_clearance_check.json: số đo và kiểm tra.
- BuildSpider.FCMacro / helper: tái dựng model trong FreeCAD; make_electronics_fit.py tạo mẫu lỗ PCB và ảnh kiểm tra cắt vùng thân. File tham chiếu và toàn bộ helper cần thiết có trong kit.

## Sửa khả năng mở trong FreeCAD

File FCStd chính có metadata hiển thị đầy đủ từ cấu trúc FreeCAD native. Có thêm `SpiderMech_RS306_8DOF_V8_Clean.FCStd` không kèm metadata GUI tùy chỉnh; nội dung hình học của hai file giống hệt. `Open_V8.FCMacro` mở bản Clean và khôi phục màu, độ hiển thị, góc nhìn axonometric cùng Fit All thông qua FreeCAD GUI. Mở macro trực tiếp bằng FreeCAD hoặc chạy từ FreeCAD Macro menu khi đặt cùng thư mục với bản Clean. Cả hai FCStd đã được đọc lại bằng FreeCAD 1.1.4: 95 đối tượng, 82 feature hợp lệ; chưa xác minh mở cửa sổ GUI trực tiếp do môi trường không hỗ trợ OpenGL GUI.
