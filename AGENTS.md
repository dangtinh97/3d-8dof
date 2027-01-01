# IOT / 3d-8dof — quy ước thiết kế cơ khí

Áp dụng cho toàn bộ workspace. Nếu yêu cầu mới của người dùng khác quy ước này, ưu tiên yêu cầu mới và cập nhật quy ước khi cần.

## 1. Dự án và bản thiết kế đang làm

- Robot nhện 8 DOF: `SpiderMech_RS306_8DOF_V8/Draft.FCStd`, 8 servo Futaba RS306MD, ES3C28P 2,8 inch, GY-521/MPU6050.
- Robot vịt Mini 10 DOF: `OpenDuck_RS306_10DOF_V3/Draft.FCStd`, 10 servo Futaba RS306MD, **ESP32-S3 dev board thông thường (KHÔNG phải ES3C28P, không có màn hình)** và GY-521/MPU6050.
- Phần đang chỉnh là **Draft**. Chỉ có một Draft cho mỗi robot; không tự tạo V4/V5/V9 hoặc nhiều bản Draft đánh số. Không sửa bản V chính, bản lưu cũ, thư mục nguồn tham chiếu hoặc thiết kế robot còn lại khi yêu cầu chỉ thuộc một robot.
- Trước khi sửa, đọc file CAD hiện tại, mã dựng và báo cáo kiểm tra tương ứng. Không lấy mã dựng cũ làm bằng chứng rằng hình CAD hiện tại đã có thay đổi.
- Giữ backup tạm ngoài thư mục làm việc nếu cần; không tự xóa tài liệu người dùng hoặc commit Git.

## 2. Thư viện component dùng chung

- **Nguồn chuẩn**: `Components/catalog.json`, `Components/Models/`, `Components/load_component.py`, `Components/README.md`.
- Tái sử dụng mô hình servo RS306MD, horn nhôm 25T, horn sau tùy chọn, MPU6050, bo ESP32-S3 đúng loại, pin, loa, vít M2/M3 và ê-cu từ thư viện; không vẽ lại mỗi lần. Dùng ID ổn định, giữ hệ tọa độ và mặt ghép.
- Dùng native App::Link hoặc đọc shape qua helper. Với nhiều vít, dùng CollisionEnvelope (BRep nhẹ) để kiểm tra lắp và va chạm; dùng mesh ren xoắn/đầu thật khi cần xem cận cảnh. Không thêm STL in cho linh kiện mua sẵn.
- Thay số đo ở catalog và tái dựng component nếu đã có số đo linh kiện thật; kiểm tra lại các gá bị ảnh hưởng. Không tuyên bố CAD đã chuẩn vật thật khi dữ liệu chỉ là tham chiếu, ảnh hoặc giả định.
- Trạng thái hiện tại: thư viện đã dựng và kiểm tra CAD; **chưa đồng bộ toàn bộ linh kiện vào hai Draft**. ESP32-S3 nhỏ của vịt chưa rõ mã bo; 51 × 23 × 8 mm chỉ là bao hình tạm, phải đo bo/lỗ/cổng thật trước khi chốt gá. ES3C28P của nhện là bo 86 × 50 × 1,6 mm, lưới lỗ 78 × 42 mm. Không được nhầm hai bo.

## 3. Quy ước vít, ê-cu và dung sai in FDM (mm)

Các giá trị dưới đây là **mặc định thiết kế ban đầu của dự án**, không phải một dung sai bảo đảm cho mọi máy in/vật liệu. Đường kính lỗ xuyên phải lớn hơn đường kính danh nghĩa vít; không nhầm lỗ xuyên với lỗ mồi để vít ăn ren.

| Hạng mục | Vít M2 (Ø2) | Vít M3 (Ø3) |
|---|---:|---:|
| Bước ren thô danh nghĩa | 0,4 | 0,5 |
| Lỗ xuyên mặc định trên chi tiết in | Ø2,2 | Ø3,3 |
| Khe hở đường kính / mỗi bên | +0,2 / 0,1 | +0,3 / 0,15 |
| Lỗ xuyên lắp lỏng nếu cần bù co in (thử coupon trước) | Ø2,3–2,4 | Ø3,4–3,5 |
| Lỗ mồi tạo ren trong nhựa (giá trị dự án, phải thử) | Ø1,65 | Ø2,7 |
| Đầu trụ lục giác chìm ISO 4762, đường kính × cao danh nghĩa/max | Ø3,8 × 2,0 | Ø5,5 × 3,0 |
| Lục giác chìm đầu trụ, ngang hai mặt | 1,5 | 2,5 |
| Bao khoảng trống đầu vít trụ đề xuất | Ø4,2 × 2,2 | Ø6,5 × 3,2 |
| Ê-cu DIN 934, ngang hai mặt phẳng × cao danh nghĩa/max | 4 × 1,6 | 5,5 × 2,4 |
| Hốc giữ ê-cu in, ngang hai mặt phẳng × sâu đề xuất | 4,3 × 1,8–2,0 | 5,8 × 2,6–2,8 |

- Hốc đầu vít phải ứng đúng loại đầu vít và loại dụng cụ. M3 đầu tròn thấp ISO 7380-1: Ø5,7 × cao 1,65, chìm lục giác 2; dùng khi cần thấp hơn và đã xác nhận phần cứng. Không mặc định người dùng có đúng loại đầu vít.
- M2×8 thường dùng cho nắp gá servo; M3×10 cùng ê-cu cho má dẫn hướng/đế chân theo Draft hiện tại. Chiều dài vít tính từ dưới đầu đối với đầu trụ/tròn. Chọn chiều dài từ tổng bề dày chi tiết + đệm/ê-cu + độ ăn ren yêu cầu. Không để vít xuyên vào case, pin, PCB hay chạm đáy lỗ horn.
- Lỗ mồi trong bảng dành cho phương án bắt vít vào nhựa in; không lấy làm thông số khoan/taro kim loại hoặc PCB. Nếu dùng insert nhiệt, dùng lỗ theo kích thước insert thực và test riêng.
- Hốc ê-cu tính theo **khoảng cách hai mặt phẳng** (không phải đường kính đường tròn ngoại tiếp); tạo lối đặt ê-cu, khóa xoay và lối vặn vít. Kiểm tra đủ bề dày nhựa quanh lỗ và khoảng cách đến mép.
- PCB MPU6050 có lỗ Ø3 tham chiếu; ưu tiên M2.5 xuyên qua và ê-cu/vòng đệm nếu phù hợp module thật; không ép vít M3 vào lỗ PCB. Gá V8 dùng khe 3,3 × 4,1 để bù sai lệch; không thay lỗ trên model PCB tùy tiện.
- Trước khi in hàng loạt, kiểm tra hướng in, đường kính thực sau in, lỗ mồi, ôm ê-cu và dụng cụ trên mẫu nhỏ với đúng vít, máy in, vật liệu. Chỉnh dung sai thiết kế dựa trên kết quả, không scale cả chi tiết.

## 4. Hướng thiết kế cơ khí

- Ưu tiên nhỏ gọn, nhẹ, giảm nhựa và số chi tiết, dễ lắp/tháo/bảo trì; lực truyền phải có đường đi rõ ràng. Không tự giảm bề dày vùng chịu lực, vị trí vít hoặc chân gân chỉ để làm đẹp/giảm cân. So sánh tiết diện và kiểm tra tải khi có dữ liệu.
- Tận dụng gờ nhựa nguyên bản 1–1,5 mm của servo bằng hốc âm, vai chặn; không ép vào servo, không khoan vỏ hoặc bắt vít xuyên vào servo. Gờ/chiều cao/hình biên là kích thước cần xác nhận bằng vật thật. Gá tháo nắp và lắp từ bên hông phải thực sự đi vào được.
- Servo local +X là trục horn chủ động; mặt sau phẳng theo cấu hình hiện tại. Horn nhôm 25T mua sẵn, không in spline để chịu tải. Horn theo ảnh chuẩn: OD danh nghĩa Ø20, PCD Ø14 (14 mm giữa hai lỗ đối diện), 4 lỗ ren M3; OD người dùng đo Ø19,6. Cả hai Draft dùng hốc Ø21 × sâu 2,0, bốn lỗ xuyên Ø3,3 đặt trên PCD Ø14 cũng như slot radial ±0,35 vốn có ở nhện; giữ tâm khớp và lỗ tâm Ø6. Tăng độ sâu bằng cách kéo dài vành hốc 0,5 mm về phía servo, giữ mặt tì horn và phần đáy chịu lực, không đổi vị trí horn. Không suy diễn kích thước hub/chiều dày từ ảnh. Kiểm tra mặt tì đầu vít bằng phẳng, không để gân cắt ngang lỗ.
- Dây servo là dây dẹt; rãnh chỉ vừa luồn dây, không thiết kế theo dây tròn giả định. Đo chiều rộng, dày, đầu giắc; không ép dây/giắc, chừa vòng dây động và tránh kẹp khi xoay.
- Ưu tiên hình chuyển tiếp thuôn hoặc bo/gân hợp lý, vùng bắt vít chắc, mặt tiếp xúc chuẩn, hướng in phù hợp. Hạn chế phần nhựa đặc dư thừa và góc nhọn dễ tập trung ứng suất.

## 5. Điện tử và khả năng nạp firmware

- **Bắt buộc ưu tiên cắm USB để nạp ESP32-S3 khi robot đã lắp kín vỏ**, không cần tháo đầu/thân hay tháo gá PCB. Xem cả hai robot khi thiết kế gá mới, nhưng không sửa robot khác khi chưa được yêu cầu.
- Đưa cổng USB ra sát một mặt vỏ có thể tiếp cận (sau/hông hoặc vị trí ít vướng chuyển động). Nếu không bố trí được, đề xuất cổng USB nối dài gắn vỏ dạng dữ liệu, không phải dây chỉ cấp nguồn, có chống kéo giật và đủ khoảng trống cáp; không tự chọn cổng, kích thước hoặc lỗ vỏ nếu chưa biết bo/cáp thật.
- Kiểm tra cả kích thước đầu cắm và thân bọc USB, đường cắm/rút thẳng, phần nhô khỏi vỏ, bán kính gập dây, cách cố định PCB, tiếp cận BOOT/RESET khi cần, khoảng cách đến pin và vận hành khớp. Ghi nhận nếu bo dùng chế độ nạp USB khác hoặc có hai cổng; chọn cổng nạp theo đúng model.
- Cảm biến MPU6050 bắt chắc trên thân, không đặt trên bộ phận chuyển động của chân; ghi hệ trục IMU, để khe hàn chân và vị trí cắm/rút dây. Không đổi hướng IMU mà không cập nhật hệ trục firmware/mô phỏng.
- Không tự giả định kích thước mạch bus 74HC126, nguồn/BMS, pin hay đầu nối. Phân biệt mô hình đo thực, bản vẽ nhà sản xuất và bao hình dự phòng. Không cấp nguồn servo qua ESP32, không thay đổi mạch điện chưa xác minh.

## 6. Kiểm tra trước khi bàn giao Draft

- Sau mỗi đợt thay đổi hình học: kiểm tra BRep hợp lệ, mỗi chi tiết in có solid liên tục, STL kín; kiểm tra cổng/lỗ, khe hở, mặt ghép, đường lắp và tháo, vít/ê-cu, đầu dụng cụ, dây, giao thoa vật lý ở tư thế trung tính và quỹ đạo chuyển động đại diện.
- Với vịt: chạy lại CheckDraft.py (19 tư thế mẫu hiện có + các thử cần bổ sung), đồng bộ Draft.FCStd, Draft.glb, Draft_Core.step, Draft.png, các STL trong Print_Draft, Print_Draft.zip, Draft_build.json, Draft_verification.json, README_Draft.md. Hash verification phải đúng chính file CAD đã bàn giao; không tái dùng báo cáo cũ.
- Với nhện: dùng file Draft và quy trình kiểm tra tương ứng V8, cập nhật đúng bộ in Draft đang làm. Không vô tình thay bản V8 chính hoặc thư mục đã chốt gửi in.
- Bản vẽ phải mở được trong FreeCAD; cung cấp ảnh từ hình học CAD để xem phần thay đổi, không dùng ảnh tạo sinh thay cho kiểm tra cơ khí.
- Cần thử mẫu giữ servo, mặt horn, lỗ/ê-cu và gá PCB thật trước khi in toàn robot. Chỉ tuyên bố những phép kiểm đã chạy; CAD không chứng minh robot có thể đi, tải thực, độ bền, dung sai in hoặc an toàn điện.

## 7. Firmware + RL nhện (bàn giao giữa máy)

- Xem **`PROJECT_STATE.md`** để biết trạng thái thực tế, cách dựng lại môi trường và bước tiếp theo. Cập nhật file này sau mỗi mốc quan trọng; không ghi mật khẩu, token, đường dẫn máy cá nhân như một yêu cầu bắt buộc hoặc kết quả chưa kiểm chứng.
- Firmware `es32c28p/` dành cho **ESP32-S3**, ESP-IDF 5.5.1; không build target esp32. Mô phỏng/Python nằm trong `SpiderMech_RS306_8DOF_V8/training/`. Ưu tiên build/test trực tiếp; dùng `.venv` Python 3.12 và tuyệt đối không cài pip vào Python hệ thống bằng `--break-system-packages`.
- ID và chiều đi theo `es32c28p/id servo.png`, màn hình là hướng tiến (+X). Thứ tự model: FL yaw/pitch 7/6, FR 5/2, RL 4/1, RR 8/3. Không suy diễn chiều quay thực hoặc hướng IMU từ thứ tự ID. IMU người dùng lắp nằm ngang dưới thân; dùng IMU LEVEL trên thân ngang/yên và IMU FRONT khi nâng đầu màn hình 12–35° để xác lập body frame, không yêu cầu +Z native phải lên và không bỏ ngắt nghiêng. Không đổi map nếu chưa có xác nhận vật thật.
- Giữ TEST AI không chuyển động. AI WALK chỉ là thử chuyển động có bảo vệ; ưu tiên LIFT TEST kê thân và JOG +5 để xác minh dấu. Không bỏ giới hạn góc, timeout, chống kẹt, kiểm tra phản hồi/IMU, STOP/BOOT và tắt torque xác minh; không tự kích hoạt motion lúc boot hay từ MQTT. Nguồn servo cần công tắc ngắt vật lý độc lập. Mọi hệ số bảo vệ là thông số thử ban đầu, chưa chứng nhận phần cứng; không cố tình kẹt servo đang có điện.
- MQTT `mqtt://myoupip.com:1883`, topic `robot8dof/spider/telemetry`, publish từ ESP32 và subscribe trên Mac; dữ liệu phải được thu liên tục kể cả sau khi PPO xong. Không nhận lệnh điều khiển qua broker công khai. Wi-Fi/broker secrets chỉ cấu hình cục bộ qua `idf.py menuconfig` / `sdkconfig` (bị gitignore), không ghi vào file bàn giao.
- Không dùng telemetry chưa xác minh action/axes/CAD/timebase làm rollout PPO, không tự flash policy mới; phải kiểm tra CAD hiện hành, thời gian điều khiển thực và hiệu chuẩn servo. Giữ checkpoint gốc, lưu run riêng. Không tuyên bố đã flash hay kết nối robot nếu chỉ build/host test thành công.

- Web LAN chạy trên ESP32 (`lan_web.c`, `dashboard.html`), không PIN: một phiên browser yêu cầu quyền, người gần nhện chạm IP trực tiếp để cấp; không bỏ cấp quyền vật lý / heartbeat / STOP khi sửa web. Không mở port ra Internet. Gửi lệnh qua queue về main task, không ghi servo từ network task. Chỉ điều khiển chuyển động sau khi người đứng gần nhện xác nhận kê thân/vùng trống và có ngắt nguồn. Python hỗ trợ `--http <IP>` để thu trực tiếp, không điều khiển. Partition app 1500K giữ địa chỉ NVS/PHY cũ; khi nâng cấp từ 1MB phải flash đầy đủ, không erase NVS.

- Profile dấu người dùng đã JOG +5 ngày 2027-01-01: `es32c28p/servo_axis_profile.json`, thứ tự 7−, 6+, 5−, 2−, 4−, 1+, 8−, 3−. Đây là profile theo lựa chọn trên web của người dùng, không xác minh độc lập; không coi là cấp quyền chuyển động tự động, kiểm tra lại khi cơ khí thay đổi.

- Firmware sử dụng dấu JOG đã xác nhận làm mặc định, lưu lần chỉnh SIGN vào NVS `sign_v1`; không reset dấu khi CAL 8 ZERO hoặc reboot. Đổi ID làm mất xác nhận dấu liên quan. IMU LEVEL/FRONT đã hiệu chuẩn thành công lưu vào NVS `imu_v1` với kiểm tra ma trận, giữ qua reboot/CAL. Không bỏ tilt/freshness/gyro guard; phải RECAL nếu gá IMU đổi hướng.
