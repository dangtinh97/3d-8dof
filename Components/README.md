# Components — thư viện linh kiện chung của IOT / 3d-8dof

**Một nguồn tham chiếu duy nhất** dành cho các dự án robot vịt và nhện. Không tạo thêm V1, V2… của thư viện. Chỉnh `catalog.json`, build lại và đo kiểm khi thay số liệu. Không tự thay các vị trí khớp/linh kiện trên những robot đã duyệt.

## Danh mục

| ID | Kích thước / giao diện chính | Độ tin cậy |
|---|---|---|
| RS306MD | 35,8 × 19,6 × 25; thân phẳng 22; gờ 1,5; tâm trục cách đầu 8,8 | Kích thước báo cáo + bản vẽ cùng họ; gờ và trục cần đo |
| Horn_Aluminum_25T | Ø20 danh nghĩa (thực đo Ø19,6); PCD 14; bích 1,7; mặt lắp x=16; 4 vị trí M3 | OD và PCD theo ảnh kích thước; OD thật do người dùng đo; chiều dày/hub vẫn tham chiếu |
| Horn_BS0168_Reference | Ø17; lỗ tâm Ø5,8; khe 2,5 | Bản vẽ họ Futaba; chỉ là lựa chọn bánh phụ, chưa xác nhận bánh spare của người dùng |
| ES3C28P | PCB 86 × 50 × 1,6, R3,5; 4 lỗ Ø3,2, tâm 78 × 42; LCD 69,2 × 50 | Theo bản vẽ LCDWIKI đã ghi trong V8; cổng, nút, SMD mô phỏng keepout |
| GY521_MPU6050 | 20,26 × 15,56 × 1,6; 2 lỗ Ø3; tâm 15,24; header 1×8 bước 2,54 | Kích thước tham chiếu, bước lỗ/mép ước lượng; clone có thể khác |
| Battery_2S_Envelope | 70 × 40 × 21 | Vùng dành chỗ, chưa đo pack thật |
| Battery_1S_Envelope | 30 × 20 × 5 | Vùng dành chỗ |
| Speaker_Envelope | Ø20 × 5 | Vùng dành chỗ |
| ESP32S3_Generic_Envelope | 51 × 23 × 8 | Placeholder kiểu bo không rõ model; **không phải ES3C28P** |
| ServoBus_74HC126, Power_Regulator_BMS | Chưa xác định PCB/package/kích thước | Chỉ có entry trong catalog; không dựng bừa |

Kích thước cụ thể, nguồn lịch sử và mục cần đo có trong `catalog.json`. Chưa đo bằng thước trực tiếp; không gọi đây là CAD chế tạo linh kiện hoặc bảo đảm vừa thật. Không in servo, horn, bo, pin từ thư viện. Horn 25T là hàng mua; hình học lỗ then hoa/ren chỉ là đại diện, không phải bộ spline.

## Cách dùng FreeCAD

- Mỗi component có một file `Models/<ID>.FCStd` với App::Part **Component**, các phần thân, hardware, keepout tách riêng, cùng một file STEP để dùng ở CAD khác.
- Mở FCStd của linh kiện, lưu tài liệu robot đích, rồi tạo App::Link tới App::Part Component (hoặc dùng `load_component.py`). Khi cập nhật file master, mở lại tài liệu liên kết và kiểm tra Placement + giao diện. STEP là snapshot, không cập nhật tự động.
- Native GUI metadata và góc nhìn riêng đã được ghi; chưa trực tiếp chạy GUI trong môi trường headless. Nếu cần chọn Fit All. Các keepout và proxy tùy chọn ẩn mặc định, có thể bật trong cây.
- Tạo hình từ tham số chung qua Python với FreeCAD:

```python
import sys
sys.path.insert(0, "/home/dang-tinh-dev/BackupWin/3d-8dof/Components")
from load_component import dimensions, read_shapes, servo_case, link_component
import FreeCAD as App

# Part shapes có hệ tọa độ cục bộ chuẩn.
body, case_screws = servo_case()
horn = read_shapes("Horn_Aluminum_25T")["AluminumHorn"]
pcb = read_shapes("ES3C28P")["PCB"]
hole_grid = dimensions("ES3C28P")["hole_grid"]

# Dùng native link nếu tài liệu robot đã lưu.
# Cả servo/horn dùng cùng Placement tâm trục.
# link_component(robot, "RS306MD", "L1Servo", joint_placement)
# link_component(robot, "Horn_Aluminum_25T", "L1Horn", joint_placement)
```

`read_shapes` mặc định chỉ lấy body/hardware, không lấy phần mô hình trang trí, bao dây, keepout, shaft proxy. Lấy keepout bằng `roles=("keepout",)` khi kiểm tra va chạm. Các model pin/loa/generic ESP32 là keepout, không đủ dữ liệu khoan lỗ hoặc thiết kế giá chốt.

## Hệ tọa độ và mặt ghép

- Servo: tâm trục tại (0,0,0), +X hướng horn chủ động, -X mặt sau, +Z hướng đầu gần trục. Mặt sau phẳng tại x=-11 danh nghĩa; không gắn trục phụ/gờ phụ tự động. Gờ nhựa trên thân có hình học riêng để làm hốc gá.
- Horn chính: cùng hệ trục +X với servo; mặt ngoài x=16; bốn điểm lỗ trên PCD 14 (khoảng tâm hai lỗ đối diện theo ảnh), đặt ở các góc 45° trong YZ. Lỗ in Ø3,3, hốc Ø21 × 2,0 là giao diện gá Draft theo yêu cầu, không phải kích thước horn thật; cần thử fit.
- Horn sau: model riêng, không mặc định đưa vào CAD vịt/nhện.
- Bo mạch: tâm PCB ở XY=(0,0), mặt dưới z=0, +Z hướng linh kiện/màn hình. ES3C28P lỗ x=±39, y=±21. GY-521 lỗ x=±7,62, y=-5,24; mép lỗ từ bản tham chiếu (cần đo lại). Header ở mép đối diện.

## Hiện trạng hai robot

- Nhện V8 đã dùng kích thước danh nghĩa ES3C28P và GY-521; vẫn chưa xác nhận trên bo của người dùng.
- Vịt Draft hiện tại dùng **ESP32-S3 generic 51 × 23 × 8**, không phải bo ES3C28P 86 × 50; gá hiện tại không đủ căn cứ để lắp bo màn hình. IMU dùng envelope 20,26 × 15,56 nhưng lỗ/mép/header cần đồng bộ theo component này sau khi xác nhận module.
- Chưa thay vị trí PCB trong robot, chưa tự di chuyển linh kiện, chưa sửa bản Draft/nhện ở bước tạo thư viện. Sau khi xác nhận dùng ES3C28P ở vị trí nào, chuyển sang các component dùng chung, dựng gá mới và chạy lại kiểm tra.
- Source `load_component.py` giúp các thiết kế mới không phải vẽ lại servo/horn/PCB. Bản thân CAD lịch sử chưa được liên kết lại.

## Quy trình cập nhật

1. Đo lại vật thật, sửa giá trị trong catalog và cập nhật trạng thái căn cứ; nếu hình dạng khác (không chỉ kích thước), chỉnh hàm tạo tương ứng.
2. Chạy `build_library.py` bằng FreeCAD Python; `prepare_views.py` bằng Python thường; `verify_library.py` bằng FreeCAD Python; `render_library.py` bằng Python có Pillow.
3. Kiểm tra file `verification.json`, bản xem trước và thử mẫu lắp. Mọi robot dùng các giá trị mới phải kiểm tra lại chuyển động/khe/gá trước khi in.
4. Với bo nguồn/bus chưa biết mã: chỉ bổ sung model sau khi có ảnh trước/sau và thước đo, kích thước lỗ/đầu nối.

Các kiểm tra hiện tại: đọc lại FCStd + STEP 9 model, kiểm tra BRep, đường kính/đường lỗ danh nghĩa, so hình học thân servo với tham chiếu trước, API App::Link lưu/mở lại. Không kiểm chứng vật thật, ren, độ bền hoặc điện.

## Vít và ê-cu M2, M3

Thêm 20 component (18 vít, 2 ê-cu), trong cùng thư viện, không tạo phiên bản riêng.

| Dòng | Chiều dài dưới đầu vít (mm) | Kích thước đầu / ê-cu |
|---|---|---|
| M2 đầu trụ lục giác chìm ISO 4762 / DIN 912 | 4, 5, 6, 8, 10, 12 | Ren 0,4; đầu Ø3,8 × 2,0; lục giác 1,5 |
| M3 đầu trụ lục giác chìm ISO 4762 / DIN 912 | 4, 5, 6, 8, 10, 12, 16 | Ren 0,5; đầu Ø5,5 × 3,0; lục giác 2,5 |
| M3 đầu tròn thấp ISO 7380-1 | 5, 6, 8, 10, 12 | Ren 0,5; đầu Ø5,7 × 1,65; lục giác 2 |
| Ê-cu M2 DIN 934 | — | Ren 0,4; ngang hai mặt phẳng 4; cao 1,6 |
| Ê-cu M3 DIN 934 | — | Ren 0,5; ngang hai mặt phẳng 5,5; cao 2,4 |

Nguồn kích thước danh nghĩa/max: [ISO 4762 / DIN 912](https://www.wasishop.de/pdf_datenblatt/din912_en.pdf#page=1), [ISO 7380-1](https://www.keller-kalmbach.com/products/fasteners/screws/round-head-screws/din-en-iso-7380-1-button-head-screw/p/25738035), [DIN 934](https://eshop.boellhoff.de/out/media/pdf/DIN_934_Stahl_8___en.pdf#page=1). Biên dạng vát, độ sâu lỗ đầu thấp và ren xoắn mô phỏng là tham chiếu, không phải cấp dung sai ren sản xuất. Phải đối chiếu đầu vít thật.

FCStd có đầu vít BRep với ổ lục giác chìm, ren xoắn mesh kín hoặc ê-cu mesh kín với ren trong, sáu mặt và vát đầu. CollisionEnvelope BRep ẩn mặc định là thân danh nghĩa + đầu vít; không mang ren xoắn. STEP chứa hình bao nhẹ, không chứa ren mesh. Cặp vít/ê-cu lắp chồng trong mô hình kiểm tra bao phải được xử lý như giao diện ren, không coi giao thể tích hình bao là va chạm thật.
Dùng link_component(robot, "Screw_M3x10_Socket", "FootScrew", placement, lightweight=True) để giảm tải khi robot có nhiều vít. Với ảnh cận cảnh, link nguyên Component chi tiết.
Trục vít local Z; gốc = mặt dưới đầu vít; thân ở -Z; chiều dài danh nghĩa không gồm đầu. Ê-cu có mặt đáy z=0. Fasteners.png là render từ hình học này.

Tái dựng đủ thư viện: build_library.py → build_fasteners.py (FreeCAD Python) → prepare_views.py (Python) → verify_library.py (FreeCAD Python) → render_library.py (Python Pillow). Để làm ảnh vít: extract_fasteners.py (FreeCAD Python) → render_fasteners.py (Python Pillow). Đã kiểm tra đọc lại FCStd + STEP 29 model và 20 lưới ren kín.
