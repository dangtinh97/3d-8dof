# Futaba RS306MD — bộ bánh lái in thử, Rev H1

**Mức độ hoàn thiện:** CAD có biên dạng then 25 răng và file STL kín. Chưa đo trực tiếp then hoa RS306MD, chưa thử độ khít, chưa thử mô-men. Không coi đây là phụ tùng chịu tải đã được chứng nhận. Người dùng có servo nhưng không có horn gốc để so sánh; quy trình bắt đầu bằng mẫu thử trên chính servo.

## 1. Nền tảng kích thước

| Chi tiết | Bánh chủ động | Bánh tự do |
|---|---:|---:|
| Đĩa | Ø16 | Ø17 |
| Bích nguyên mẫu | 1,5 | 1,5 |
| Gờ phía servo | Ø8 × 2 | Ø8 × 2 |
| Gờ ngoài | Ø8 × 1,2 | Không có |
| Bước lỗ vuông | 8,8 | 8,8 |
| Lỗ bắt vít | 4 × Ø1,7 | 7 × Ø1,7 |
| Lỗ tâm | Then 25T ứng viên | Ø5,8 danh nghĩa |
| Rãnh dây | — | 2,5 |
| Chiều dày toàn bộ | 4,7 | 3,5 |

Nguồn chính: [Futaba RS303MR/RS304MD v1.18, Fig. 5.2, 5.3](https://d21xsz2za2b5mz.cloudfront.net/6716/1916/2540/RS303MR_RS304MD_118.pdf#page=46). Bản vẽ ghi kích thước horn dòng RS30x nhưng không ghi kích thước then chi tiết. [Futaba RS304MD](https://www.futaba.co.jp/product/industrial_servo/command_type_servos/rs304md) nêu khả năng dùng horn RC A–K; [Futaba S6](https://www.futaba.co.jp/en/product/industrial_servo/lineup/parts_accessories/servo_horn) nêu 6 mm danh nghĩa, 25 răng. [Bản vẽ BLA1HF, trang 2](https://d21xsz2za2b5mz.cloudfront.net/7616/2337/7636/200302-03_BLA1HF.pdf#page=2) có mặt cắt chi tiết chuẩn then tam giác **5.2 × 6.2**. Đây là giả thiết tương thích có bằng chứng, **không phải bản vẽ then RS306MD riêng**.

### Then hoa ứng viên

| Thông số | Giá trị (mm trừ góc/số răng) |
|---|---:|
| Số răng | 25 |
| Bước góc | 14,4° |
| Góc răng | 60° |
| Đỉnh/chân răng trục ngoài danh nghĩa | Ø6,0 / Ø5,2 |
| Đỉnh/chân răng lỗ trong danh nghĩa | Ø5,4 / Ø6,2 |
| Bo đỉnh răng trong | R0,2 |
| Chiều sâu lỗ then | 3,7 (tham chiếu BLA1HF) |
| Độ sâu lead-in (vát vào lỗ) | 0,25 (thiết kế để thử) |
| Vách giữ vít tâm | 1,0 |
| Lỗ vít tâm | Ø2,2 (thiết kế cho vít 2 mm) |

Macro dựng 25 răng bằng đường thẳng, cung tròn R0,2 tiếp tuyến và cung chân răng. Kích thước kiểm bằng chốt Ø0,4 tính từ hình dạng là 5,0084 mm, so với 5,008 mm trên tài liệu BLA1HF. Đây là kiểm tra công thức hình học, không phải phép đo vật thật. Trục ứng viên 25T cũng được dựng để kiểm tra can thiệp CAD, không dùng làm trục in.

## 2. File bắt đầu: in mẫu thử trước

File `STL/00_PRINT_FIRST_FitPlate.stl` có **10 chi tiết tách rời**, không nối với nhau, đã hướng mặt in. Hai hàng:

| Vị trí trái → phải / số vết khuyết đánh dấu | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| Hàng chủ động, tăng cả 2 đường kính then | +0,00 | +0,10 | +0,20 | +0,30 | +0,40 |
| Hàng tự do, đường kính lỗ | 5,80 | 5,90 | 6,00 | 6,10 | 6,20 |

Ví dụ D0p20: đỉnh răng lỗ Ø5,60, chân răng lỗ Ø6,40; không phải tăng bán kính 0,20. Mẫu D có pocket 3,7 mm và vách vít như bánh hoàn chỉnh; mẫu B có rãnh dây như bánh tự do. Vết khuyết rìa đánh dấu cỡ 1–5, không liên quan góc zero của horn.

Nếu muốn tiết kiệm vật liệu, in từng file `DriveFit_D*.stl`, `FreeFit_B*.stl`. Các cỡ này là **bù kích thước CAD thử nghiệm**, không phải dung sai sản xuất đã đo.

### Thử trực tiếp trên servo (không cần horn nguyên bản)

1. Ngắt nguồn servo. Xác nhận bằng mắt trục có răng, nếu có thể đếm và đo đường kính bằng thước cặp. Nếu số răng khác 25 hoặc kích thước lệch đáng kể, dừng thử bộ này.
2. Thử mẫu chủ động lỏng nhất (+0,40) trước, rồi giảm từng cỡ. Căn răng, ấn **nhẹ bằng tay**, không ép gõ hoặc dùng vít tâm kéo mẫu vào trục. Chọn mẫu khít, ngồi hết độ sâu, không lắc đáng kể, không bị kẹt và tháo được. Nếu không có mẫu nào phù hợp, cần đo trục hoặc sửa biên dạng.
3. Thử mẫu tự do từ Ø6,20 giảm dần; luồn dây qua rãnh, không kẹp dây. Chọn mẫu quay trơn không bó, độ rơ vừa đủ. Không ép rãnh C lên trục hoặc kéo dây.
4. In đúng một bánh chủ động và một bánh tự do ứng với 2 cỡ vừa chọn, dùng cùng máy/vật liệu/cài đặt như mẫu. Kiểm tra khe chủ động tham chiếu 0,3 mm, lắp hết, vít tâm và hơi rơ dọc trục. Bánh tự do vốn không có vít tâm khóa trục; càng phải giữ đúng vị trí mà không ép ngang.
5. Vít tâm gốc theo họ RS30x là BS0532, tự ren 2×8. Chỉ dùng sau khi xác nhận loại lỗ và chiều sâu thực của RS306MD; không dùng vít dài hơn hoặc kéo ép horn bằng vít. Lỗ bắt link Ø1,7 là lỗ mồi, không phải lỗ thông M2; tùy in có thể cần doa lại bằng tay. Không vặn mạnh gây nứt.
6. Test chuyển động chậm, không gắn tải, rồi tăng tải có kiểm soát và kiểm tra mòn răng/tuột răng, nứt, độ rơ. Không nhân 8 bản nếu một khớp chưa đạt; không dựa vào 5 kgf·cm danh nghĩa của servo để coi chi tiết nhựa in chịu được mô-men đó.

## 3. File in bánh đầy đủ

- `Driven_Original_D0p00.stl` … `Driven_Original_D0p40.stl`: 5 horn chủ động đúng bố cục mặt ghép nguyên mẫu, có 25T và lỗ vít tâm.
- `Free_Original_B5p80.stl` … `Free_Original_B6p20.stl`: 5 horn tự do.
- `Driven_Reinforced_D0p20.stl`, `Free_Reinforced_B6p00.stl`: biến thể dày bích 2,5 thay cho 1,5, mặc định **chỉ cỡ thử giữa**, chưa biết vừa servo. Nếu xác nhận cỡ khác, chạy lại macro với `RS306_HORN_DRIVE_EXTRA`, `RS306_HORN_FREE_BORE` tương ứng.

Cặp original có khoảng cách ngoài 2 mặt lắp **29,3 mm tham chiếu** từ Fig. 5.2. Reinforced dày thêm 1 mm ra phía ngoài mỗi horn → khoảng cách danh nghĩa **31,3 mm** nếu dùng cả hai, hoặc 30,3 nếu chỉ tăng một horn. Không thay đổi gờ phía servo và giữ mặt tựa vít tâm chủ động tại độ cao 4,7 mm (counterbore Ø4,6), nhưng phải xác nhận thực tế với đầu vít, dụng cụ và càng. Không dùng biến thể reinforced trong khung đã khóa 29,3 mm. Tăng độ dày không đồng nghĩa chứng minh chịu tải.

Bánh original chỉ giữ một vết đánh dấu zero nhỏ ở mép và bỏ các vết phụ ngoài vành để không làm yếu cạnh khi in; không ảnh hưởng số/lỗ ghép. Định hướng zero thực sự phải hiệu chỉnh trên servo.

## 4. In và vật liệu

- Chọn cùng quy trình in cho mẫu thử và bánh cuối. FDM: ưu tiên nozzle 0,2–0,25 mm, 0,10–0,15 mm/layer, chạy chậm và nhiều thành (hoặc gần đặc); răng nhỏ dễ bị mất nét với nozzle 0,4. Xem đường chạy slicer để chắc còn đủ 25 răng, không biến thành lỗ tròn.
- Mẫu D và file bánh chủ động đã được lật sao cho lỗ then mở lên trên: coupon không cần support, horn đầy đủ có thể cần support **chỉ dưới phần nhô của bích**, không để support chui vào pocket. Bánh tự do mặt phẳng đặt trên bàn, không cần support nếu máy in tốt.
- PETG là lựa chọn dễ thử kích thước. Nylon PA (đặc biệt PA12 SLS/MJF của dịch vụ in) hoặc quy trình gia công phù hợp hơn cho chi tiết khớp chịu lực, nhưng vẫn phải thử; tránh nhựa giòn cho khớp vận động. Nếu răng bị tuôn hoặc không thể in rõ, nên dùng lõi horn 25T thương mại tương thích (nhựa kỹ thuật/kim loại, kiểm tra kiểu vít) kết hợp adapter riêng, hoặc gia công theo trục đo thực.
- Không dùng nung nóng trục servo nhựa để ép spline. Không chủ quan với tải va đập ở khớp robot.

## 5. Tệp CAD và kiểm tra

- `RS306MD_HornFit.FCStd`: FreeCAD, tất cả mẫu thử và horn riêng, nhóm tham chiếu trục ứng viên.
- `RS306MD_HornFit.step`: 12 bánh hoàn chỉnh (10 cỡ original và 2 reinforced).
- `RS306MD_HornFit.FCMacro`: tái tạo hình học, kích thước và cỡ thử ở đầu file. Có thể chạy bằng FreeCAD hoặc Python trong môi trường FreeCAD: `runpy.run_path("RS306MD_HornFit.FCMacro",run_name="__main__")`.
- `RS306MD_HornFit_Preview.png`: ảnh dựng từ lưới CAD thực.
- `validation.json`: kết quả mô hình, số mặt từng mesh, thể tích, kích thước chốt và kiểm tra giao thoa.
- Không chỉnh thân servo REV A/B, không chỉnh toàn bộ robot 8 DOF. Tất cả file sử dụng trong mm.

