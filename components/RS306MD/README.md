# Futaba RS306MD — cụm tham chiếu cơ khí REV A / REV B

**Trạng thái:** dựng theo kích thước công bố, bản vẽ Futaba RS30x và ảnh sản phẩm thật. Đây là mô hình bao hình và mặt ghép, **chưa phải bản sao đo kiểm RS306MD hoặc bản vẽ chế tạo horn**. Không đưa trực tiếp vào robot trước khi xác nhận kích thước lắp thực tế.

## Tệp
- `RS306MD_Reference.FCStd`: FreeCAD, 3 nhóm riêng Servo / Driven horn / Free horn.
- `RS306MD_Reference.step`: BRep trao đổi CAD.
- `RS306MD_Reference.FCMacro`: mã dựng, biến kích thước ở đầu và kiểm tra giao thoa.
- `RS306MD_Reference.png`: ảnh dựng từ hình học CAD, gồm hai mặt lắp và ba chi tiết độc lập.
- `render_reference.py`: dựng ảnh kiểm tra từ mesh JSON xuất bằng macro.

## Nguồn tài liệu
1. [Phản hồi DeAgostini về RS306MD, 10/02/2011](https://robozak.jugem.jp/?month=201102): nguồn thứ cấp nêu 36.8 × 19.5 × 25 mm; 21 g, 5 kgf·cm, 0.16 s/60°, 7.4 V, 300° điều khiển lệnh.
2. [Futaba RS303MR/RS304MD manual v1.18, Fig. 5.1, 5.2, 5.3 (trang in 44–46)](https://d21xsz2za2b5mz.cloudfront.net/6716/1916/2540/RS303MR_RS304MD_118.pdf#page=44): nguồn chính cho hình dạng RS30x, số lỗ, bước lỗ, bề dày horn. Không coi bản vẽ RS304MD là bản vẽ riêng RS306MD.
3. [Futaba — danh mục BS3354 và BS0168](https://www.futaba.co.jp/product/industrial_servo/command_type_servos/option_parts/servo_horn): xác nhận mã phụ kiện, vật liệu nhựa và ảnh sản phẩm thật.
4. [Ảnh RS306MD-DC thực tế](https://www.doorzo.com/en/mall/yahoo/detail/68747470733a2f2f61756374696f6e732e7961686f6f2e636f2e6a702f6a702f61756374696f6e2f7131323337373430343433): hình dạng vỏ, 4 vít mặt trước, trục lệch gần đầu, gờ vỏ/nhãn. Không suy ra kích thước chuẩn từ ảnh góc xiên.
5. [Bài lắp RS306MD tháng 3/2011](https://robozak.jugem.jp/?month=201103): người lắp thực tế nêu dây đi ra ở trục free horn, xác nhận dùng BS3354, BS0168 và vít BS0532 M2×8.
6. [Futaba — dữ liệu 2D / STEP dòng RS3xx](https://www.futaba.co.jp/en/product/industrial_servo/command_type_servos/robot_download/dimensions): tài liệu dạng bao hình không biểu diễn đầy đủ răng then hoa, ngay cả trong CAD của hãng. Không thấy bản vẽ riêng RS306MD trong danh sách công bố. Link ZIP STEP dòng RS3xx không tải được trong môi trường hiện tại.

## Bảng kích thước (mm)
| Hạng mục | Giá trị | Độ tin cậy / căn cứ |
|---|---:|---|
| Bao thân servo | 36.8 × 19.5 × 25 | Nguồn 1, chưa đo vật thật |
| Khối thân chính theo trục X | 22 | Chuyển từ Fig. 5.1 RS304MD |
| Gờ hai mặt vỏ | 1.5 mỗi bên | Chuyển từ Fig. 5.1 |
| Trục cách đầu gần | 8.8 | Chuyển từ Fig. 5.1 |
| Bo đầu gần / xa | R5 / R3 | Chuyển từ Fig. 5.1 |
| Tâm vít vỏ | gần: 2.6 từ cạnh; xa: 2.1 từ cạnh | Chuyển từ Fig. 5.1; đường kính rãnh/vít ở CAD là minh họa |
| BS3354 đường kính ngoài | 16 | Fig. 5.3 |
| BS3354 lỗ bắt horn | 4 × Ø1.7; hình vuông 8.8 × 8.8 | Fig. 5.3 |
| BS3354 bích / gờ trong / gờ ngoài | 1.5 / 2.0 / 1.2 | Fig. 5.3; gờ Ø8 |
| BS3354 rãnh định hướng | rộng 1.0 | Fig. 5.3; hình học lỗ then và chiều sâu rãnh là proxy |
| BS0168 đường kính ngoài | 17 | Fig. 5.3 |
| BS0168 lỗ bắt horn | 7 × Ø1.7 | Fig. 5.3, bốn lỗ góc + ba lỗ trung gian |
| BS0168 bán kính tâm 7 lỗ | 8.8/√2 ≈ 6.223 | Từ bước 8.8 trên Fig. 5.3 |
| BS0168 lỗ trục / rãnh hở | Ø5.8 / rộng 2.5 | Fig. 5.3 |
| BS0168 bích / gờ trong | 1.5 / 2.0 | Fig. 5.3; gờ Ø8 |
| Mặt ghép horn tới horn | 29.3 | Fig. 5.2 của RS304MD, không xác nhận riêng RS306MD |
| Khe horn chủ động tới vỏ | 0.3 | Fig. 5.2 của RS304MD |
| Trục và lỗ then hoa chủ động | Ø5.6 đại diện | **Proxy, không phải thông số nhà sản xuất** |
| Ống dây qua trục sau | Ø2.4 đại diện | Vị trí theo nguồn 5, đường kính chưa đo |

Local X = trục quay (+X horn chủ động, -X horn tự do); Y = bề rộng; Z = chiều dài, đầu gần trục là +Z. Gốc tọa độ là tâm trục quay ở mặt phẳng giữa thân. Mặt ghép phẳng của bích chủ động x=+14.8, của bích tự do x=-14.5; tránh nhầm bề dày thân lớn nhất 25 mm với vỏ 22 mm ở vùng trục.

Mặt lắp free horn **không được giữ dọc trục bằng vít tâm** theo tài liệu Fig. 5.2; càng đỡ phải khống chế dọc trục, vẫn cho horn quay tự do và chừa đường dây. Vít BS0532 được mô tả bằng thân trơn, không mô hình hóa ren.

## Kiểm tra kích thước thực tế trước khi làm càng
- [ ] Mã DF/DC trên servo; tổng dài, rộng, dày và độ dày thân ở vùng trục.
- [ ] Tâm trục cách đầu gần, vị trí 4 vít thân và hình biên gờ nhô.
- [ ] Ø trục chủ động, số răng then, đường kính chân/đỉnh răng, độ dài then và kiểu khóa.
- [ ] Mặt ghép ngoài hai horn khi đã lắp thật; kiểm tra khoảng cách mặt ghép 29.3 mm.
- [ ] Trục sau và vị trí, kích thước dây thực tế.
- [ ] Bắt thử càng mẫu bằng horn thật, kiểm tra độ rơ, khe quay, dây và vít trước khi nhân thành 8 servo.

## Kiểm tra CAD
Macro xác nhận hình khối hợp lệ, một solid cho mỗi chi tiết, đúng bao thân 36.8 × 19.5 × 25 mm, bước lỗ và 4/7 thông lỗ, khoảng cách 29.3 mm theo hình tham chiếu, không giao thoa horn với thân / trục tương ứng trong hình học tham chiếu. Ren, gân nhỏ, chi tiết nội bộ và spline là đơn giản hóa.

Toàn bộ `Robot8DOF.FCStd` và `Robot8DOF-Robosoup.FCStd` được giữ nguyên ở giai đoạn này. Khi cụm servo được duyệt, mới thiết kế lại interface gá và các khớp quay.

## Đối chiếu bổ sung — 28/12/2026

Các nguồn dưới đây làm rõ lý do dùng RS304MD làm tham chiếu, nhưng không biến nó thành bản vẽ chính thức RS306MD.

- [Futaba RS304MD, thông số hãng](https://www.futaba.co.jp/product/industrial_servo/command_type_servos/rs304md): thân **35.8 × 19.5 × 25.0 mm** so với thông tin RS306MD 36.8 × 19.5 × 25 mm ở nguồn 1. Chênh 1.0 mm cần xác nhận bằng thước; chưa biết khác biệt thực tế hay cách công bố/đo. Giữ bao 36.8 mm làm envelope REV A, tuyệt đối chưa khóa lỗ thân vị trí đầu xa trục.
- [TECH+ phỏng vấn/giới thiệu ROBO-XERO, 25/02/2011](https://news.mynavi.jp/techplus/article/20110225-otokono_robot/2): ngay thời điểm phát hành, RS306MD được mô tả là tương đương RS304MD và chưa xuất hiện trong danh mục Futaba. Đây là chứng cứ độc lập cho nguồn tương đương, không phải chứng chỉ kích thước.
- [Robot Watch — hướng dẫn lắp JO-ZERO bằng RS304MD, 2009](https://robot.watch.impress.co.jp/docs/column/rbkit/311512.html): minh họa kết nối bằng vít M2×3 (một số vị trí 3 vít thay vì đủ 4), vít vỏ M1.7, free horn có hướng lắp và rãnh dây ở phía không bị càng che. Đây là tham chiếu cho lựa chọn vít/càng, không mặc định chiều dài vít cho càng in 3D của ta; tránh tháo vít vỏ nếu không có quy trình lắp tương ứng.
- [RoboZak — nguồn tháng 5/2011](https://robozak.jugem.jp/?month=201105): ghi nhận vít tự ren M2×3 của ROBO XERO và sự khan hiếm vít phụ kiện. Cần phân biệt **vít tự ren M2** ở lỗ horn Ø1.7 với **M1.7** ở thân.
- [Robot Shop Technologia — BS3394](https://www.technologia.co.jp/115_4644.html?view=SmartPhone): nhà bán linh kiện mô tả bánh răng kim loại RS301CR/RS303MR cùng dạng răng với bộ nhựa RS302CD/RS304MD, nêu cả RS306MD (ROBO XERO) tương thích. Chỉ coi đây là bằng chứng tương thích linh kiện và lựa chọn sửa chữa; mô-men cho phép của cả servo sau thay bánh răng chưa được xác nhận.
- [RoboZak — sửa servo RS306MD bị gãy răng](https://robozak.jugem.jp/?cid=37435): ghi nhận gãy răng trung gian khi chuyển động sai giới hạn và khi tải cao. Robot 8 DOF cần giới hạn góc theo hình học, giảm va chạm, kiểm soát tải khớp.
- [Manual Futaba bản tiếng Anh, Fig. 5.2/5.3](https://d21xsz2za2b5mz.cloudfront.net/6116/2919/0942/RS303MR_RS304MD_EN_112.pdf#page=41): xác nhận lại cùng các kích thước horn, free horn không khóa dọc trục, khe 0.3 mm. Phần Features cũng xác nhận dấu định hướng trên vành horn 1/2/3/4 vết tại 0/90/180/270°.
- [Cấu hình horn Futaba công nghiệp](https://www.futaba.co.jp/en/product/industrial_servo/lineup/parts_accessories/servo_horn) có chuẩn phổ biến 6 mm/25 răng; trang RS304MD nêu tương thích nhiều horn RC Futaba. Tuy nhiên, tài liệu không liên kết rõ chuẩn đó với RS306MD; **không thay spline proxy bằng 25T khi chưa có phép đo/ảnh đủ nét xác nhận**.

### Đường dẫn dữ liệu hãng
- [RS3xx PDF/DXF (125.91 KB)](https://www.futaba.co.jp/download_file/view/1360/3302).
- [RS3xx STEP (460.21 KB)](https://www.futaba.co.jp/download_file/view/1378/3302).

Hai đường dẫn được xác nhận trên trang Futaba, nhưng tải archive qua môi trường duyệt web không hoàn tất. Chưa có bản STEP/DXF hãng trong workspace. Hãng nêu rõ file bao hình bỏ qua răng then hoa và đường ren. Nếu có archive, nhập và đối chiếu mặt lắp với Fig. 5.2; vẫn cần kiểm tra RS306MD thật.

**Quyết định tại vòng đối chiếu REV A:** giữ nguyên hình học REV A vì chưa có số đo RS306MD mới đủ tin cậy. Horn BS3354 và BS0168 là các chi tiết có kích thước ngoài được chứng thực rõ nhất. Ưu tiên lắp horn gốc và thiết kế càng theo mặt bích; không chế tạo spline nhựa tự in cho khớp chịu tải. Vòng nghiên cứu tiếp theo bên dưới bổ sung một biến thể REV B.

## Nghiên cứu tiếp theo — REV B, 28/12/2026

### Bằng chứng mới cho kích thước thân

- [RoboZak, tháng 7/2011, phần RZ-1 (ROBOZAK) Junior (2)](https://robozak.jugem.jp/?month=201107): thông số ghi đích danh RS306MD **35.8 × 19.6 × 25 mm (Typ)**, 21 g. Tác giả đã sử dụng RS306MD trong RZ-1 và sửa bánh răng thực tế. Đây là thông số công bố bởi người sử dụng, không trực tiếp xác nhận họ đo bằng thước. Cùng tác giả trước đó (tháng 2/2011) đã chép phản hồi từ DeAgostini: 36.8 × 19.5 × 25 mm. Vì vậy không xem hai bài này là hai phép đo độc lập.
- [Futaba manual v1.18, trang in 43–44, Fig. 5.1](https://d21xsz2za2b5mz.cloudfront.net/6716/1916/2540/RS303MR_RS304MD_118.pdf#page=44): cả bảng thông số và bản vẽ kích thước RS303MR/RS304MD đều ghi 35.8 × 19.6 × 25 mm; web catalog RS304MD lại ghi chiều rộng 19.5. Điều này làm REV B có căn cứ tốt hơn cho hình học danh nghĩa, nhưng không chứng minh 100% kích thước RS306MD.
- [RoboZak, tháng 2/2011](https://robozak.jugem.jp/?month=201102) và [tháng 3/2011](https://robozak.jugem.jp/?month=201103): tác giả dùng kích thước horn từ manual RS304MD để gia công phụ kiện trước khi nhận servo RS306MD-DF, dùng lỗ Ø1.8 trên chi tiết kim loại và báo lắp vừa sau khi nhận servo; có tinh chỉnh với vòng đệm/đai ốc và mở rộng lỗ tâm theo thực tế. Đây là bằng chứng thực hành tốt cho tương thích mặt ghép horn, chứ không phải xác nhận toàn bộ kích thước thân hoặc dung sai in 3D.

| Kích thước (mm) | REV A (bảo toàn nguồn ban đầu) | REV B (tham chiếu ưu tiên) |
|---|---:|---:|
| Dài × rộng × dày tối đa | 36.8 × 19.5 × 25 | 35.8 × 19.6 × 25 |
| Tâm trục từ đầu gần, tham chiếu Fig. 5.1 | 8.8 | 8.8 |
| Bước giữa hàng vít gần và xa theo chiều dài (suy ra) | 32.1 | 31.1 |
| Bước vít ngang hàng gần / xa (suy ra) | 14.3 / 15.3 | 14.4 / 15.4 |
| Khoảng cách 2 mặt horn (tham chiếu Fig. 5.2) | 29.3 | 29.3 |

Các giá trị bước vít suy ra từ tọa độ 2.6 mm phía gần và 2.1 mm phía xa trong Fig. 5.1. Chưa đo vít RS306MD thật. Chênh 1 mm theo chiều dài có thể làm lệch lỗ ở đầu xa; không đưa bản A hoặc B vào đồ gá bắt cứng cả 4 vít mà chưa kiểm tra vật thật.

### Bằng chứng mới từ lắp ráp thực tế ROBO XERO

- [Tado Blog, số 2–9, tháng 4/2011](https://tadblog.seesaa.net/article/2011-04-24.html): ảnh và mô tả lắp horn chủ động, tháo vít vỏ để kẹp chung khung kim loại, lắp càng chữ U bằng bốn vít siết đều và thử quay sau khi lắp. Tác giả lưu ý cả khung và vỏ có ren, nếu không ép sát/căn lỗ trước khi vặn sẽ tạo khe. Kiểm tra chuyển động sau bắt vít vì siết sai có thể ảnh hưởng chuyển động. [Ảnh servo và càng lắp thật](https://tadblog.up.seesaa.net/_imagesblog_87ftadblog/11042325-e17e8.jpg) rõ nhãn RS306MD-DF.
- [Tado Blog, số 46–55, tháng 3/2012](https://tadblog.seesaa.net/article/2012-03-05.html): servo được lắp ở mắt cá, cẳng chân, gối, hông; ảnh và trình tự cho thấy cần dự trù khả năng tháo horn khi ráp khung và đường đưa dụng cụ vào vít. Không dùng ảnh góc xiên để đo mm.
- [Danh mục Futaba BS3396/BS3397](https://www.futaba.co.jp/en/product/industrial_servo/command_type_servos/option_parts/servo_caseset): chung bộ case RS30x BS3396 và nắp có trục BS3397 cho RS303MR/RS304MD. Bài RoboZak tháng 3/2011 liệt kê hai phụ kiện này là linh kiện RS306MD; kết hợp với ảnh và việc lắp horn, giả thuyết thân cùng họ được củng cố. Futaba không công bố trực tiếp RS306MD trong danh sách tương thích này.
- [RoboZak, tháng 2/2011](https://robozak.jugem.jp/?month=201102): bộ số 2 ghi có 1 vít tự ren M2×8 và 9 vít M1.7×3 cho các chi tiết lắp ráp; không suy ra chiều dài của mọi vít case từ danh sách đó. Vít tâm chủ động BS0532 2×8 được xác nhận thêm từ [danh mục linh kiện](https://www.little-bellanca.com/SHOP/21257.html).
- Hai biến thể dây (nguồn tháng 3/2011): DC danh nghĩa 150 mm, phần hữu dụng được báo 120 mm; DF danh nghĩa 300 mm, phần hữu dụng 270 mm. Dây đi ra ở trục free horn; bố trí càng phải chừa đường dây, không kẹp dây giữa mặt horn và càng.

### Then hoa và giới hạn vận động

- [Futaba RS304MD](https://www.futaba.co.jp/product/industrial_servo/command_type_servos/rs304md) tương thích horn RC A–K; [manual Futaba Attack, mục splined horn](https://www.manualslib.com/manual/378296/Futaba-Attack.html?page=11) mô tả horn A/B/C có 25 răng; [chuẩn S6 của hãng](https://www.futaba.co.jp/en/product/industrial_servo/lineup/parts_accessories/servo_horn) có đường kính danh nghĩa 6 mm và 25 răng. Chuỗi đối chiếu này tạo **giả thuyết khá mạnh 6 mm/25T** cho RS306MD, không thay thế phép đếm răng/trắc kích thước thật; không nhầm đường kính danh nghĩa với đỉnh/chân răng. Hình học spline giữ proxy Ø5.6 ở cả A/B. Không in horn truyền động trực tiếp dựa trên proxy.
- Manual v1.18 trang in 17 và 43: RS304MD điều khiển lệnh ±150°, PWM ±144° (288°), phù hợp thông số 288° trong bài RoboZak tháng 7/2011 và thao tác thử 144° trong bài Tado. Đó là phạm vi lệnh tham chiếu, không phải cam kết rằng robot có thể quay đủ phạm vi khi lắp càng. Tác giả RoboZak ghi nhận gãy răng khi sai góc khớp hông và tải lớn. Cần giới hạn góc mỗi khớp, chạy chậm khi thử, tránh kẹt cơ khí.

### Tệp REV B (không ghi đè REV A)

- `RS306MD_Reference_RevB.FCStd`: mô hình FreeCAD theo 35.8 × 19.6 × 25 mm, cùng horn, mặt ghép, trục tham chiếu, thay đổi vị trí các vít theo chiều dài/rộng mới.
- `RS306MD_Reference_RevB.step`: BRep xuất từ cùng hình học.
- `RS306MD_Reference_RevB.png`: hình kiểm tra từ mesh CAD.
- Macro `RS306MD_Reference.FCMacro` mặc định tạo A; đặt biến môi trường `RS306MD_REV=B` để dựng B. Khi dựng ảnh với `render_reference.py`, thêm tham số `B` cuối dòng lệnh.
- Đã mở lại FCStd và đọc STEP bằng FreeCAD: mỗi tệp chứa 21 solid hợp lệ; hộp bao thân B kiểm tra đúng 35.8 × 19.6 × 25 mm, bốn/bảy lỗ horn và kiểm tra giao thoa tham chiếu đều đạt.

**Kết luận mới:** ưu tiên REV B cho mô hình không gian và nghiên cứu càng; giữ REV A so sánh. Chưa khóa kích thước lắp chịu tải (đặc biệt bước vít case và mặt ghép hai horn), chưa thay đổi robot 8 DOF. Cần đo servo thực hoặc thử càng với horn nguyên bản trước khi in hàng loạt.

## Bộ horn tự thiết kế khi không có horn thật — Rev H1

Đã tạo bộ thử in trong `horn_print/`, không thay đổi mô hình servo REV A/B. Dựng then trong 25T theo bản vẽ Futaba BLA1HF cùng chuẩn ứng viên, biên dạng góc 60°, Ø5,4/Ø6,2, bo R0,2, sâu 3,7 mm. Kích thước kiểm bằng chốt từ mô hình khớp 5,0084 mm so với 5,008 mm trong tài liệu. Đây **không phải phép đo RS306MD thật**. In trước `horn_print/STL/00_PRINT_FIRST_FitPlate.stl` để chọn 2 cỡ khít thực tế; có 5 cỡ then chủ động, 5 cỡ lỗ free horn, bánh hoàn chỉnh nguyên kích thước và biến thể dày bích. Xem `horn_print/README.md` cho hướng dẫn và giới hạn sử dụng.
