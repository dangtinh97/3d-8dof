# RS306MD 10 DOF — Draft đang chỉnh

Đây là **bản làm việc duy nhất** trong thư mục V3. File V3 chính và các bộ in V1–V3 cũ không bị sửa. Mọi chỉnh sửa sau này cập nhật Draft, không tạo thư mục V4, V5.

## Mở và kiểm tra

- `Draft.FCStd`: lắp ráp FreeCAD, đủ 10 servo, 10 horn kim loại, 10 nắp gá, 20 đầu vít M2 và 40 đầu vít M3 horn tham chiếu.
- `Open_Draft.FCMacro`: mở, khôi phục hiển thị và Fit All.
- `Draft.png`: ảnh render từ CAD. `Draft_Ankle.png`: cận cảnh má dẫn hướng cổ chân và cách tháo; `Draft_AnkleSlot.png`: rãnh luồn dây dẹt mới; `Draft_ServoKey.png`: rãnh định vị và cách lắp servo từ bên; `Draft_HornSeat.png`: so sánh mặt horn trước/sau chỉnh.
- `Draft.glb`: model để xem 3D; `Draft_Core.step`: phần BRep cơ khí, không bao gồm mesh vỏ.
- `Print_Draft/`: STL riêng theo tên chi tiết; chưa phải bộ in đã xác nhận thực tế.
- `Draft_build.json`: danh mục, thể tích đặc và các thay đổi.
- `Draft_verification.json`: phép thử CAD, hash của file đã kiểm tra.

## Ô mở khớp hông trên vỏ dưới

Bỏ các lá nhựa nhô xuống còn dư từ loạt cắt hộp né servo trước đây. Cả hai ô hông có biên thuôn, bo cung R2 danh nghĩa ở contour cắt YZ và XY; giữ lại rãnh riêng phía L cần cho vùng vít, bo góc thay cho khe vuông. Tại +45° yaw phải, thêm hõm cầu R2,2 sâu danh nghĩa 1 mm tại mặt dốc đáy để né ốp đùi R, không mở thêm lỗ lớn. Chỉ trừ vật liệu tại |X| ≥ 34,49 mm và trong khoảng Y=-26,01..78,11 mm; giữ nguyên vùng tâm thân + bốn trụ lắp, gờ ghép mặt trước/sau, vỏ trên và toàn bộ cụm cơ khí. Không thêm vật liệu vào vùng chuyển động.

Thể tích đặc vỏ dưới giảm khoảng 1,42 cm³ (~3,9% riêng chi tiết). BRep một khối, STL kín, không đổi kích thước bao. Xem hình CAD trước/sau ở `Draft_Shell.png`; chỉ cần in lại `Print_Draft/ODM_body_middle_bottom.stl` nếu các chi tiết khác đã in theo Draft liền trước. Kiểm tra `Draft_verification.json` và `Draft_shell_motion.json` (19 tư thế chung và quét từng trục yaw ±45° / roll ±20° bước 5° với vỏ dưới). Chưa phải giới hạn vận hành hoặc xác nhận sức bền, dung sai in hay đường dây động thực tế.

## Gá servo

Dùng gá tách nắp bên, mỗi nắp 2 vít M2 × 8 (20 vít cho 10 nắp); lỗ xuyên Ø2,2 mm, lỗ mồi Ø1,65 mm. Không dùng vít xuyên vào servo. Hốc horn Ø19,1 mm sâu 1,5 mm, PCD 13,4 mm giữ theo nhện V8. 

Cả 10 gá đã có **hốc âm tận dụng gờ nhựa trước/sau servo**. Mặt thân danh nghĩa 22 mm, phần gờ tham chiếu cao 1,5 mm; mặt định vị chừa 0,4 mm tới thân phẳng, hốc sâu danh nghĩa 1,65 mm. Hai mặt ôm gờ; vai chặn phía sau khóa theo chiều dọc servo, khe dọc danh nghĩa khoảng 0,45 mm. Gờ trước gần horn không kéo dài vai vào vùng quay horn. Kích thước biên gờ của CAD tham chiếu có phần suy ra từ dòng servo tương tự; cần đo chiều cao, chiều dài, vị trí gờ thật (người dùng ước 1–1,5 mm).

**Cách lắp mới: tháo nắp, trượt servo vào từ bên hông, bắt lại nắp. Không cố đẩy servo dọc trục qua vai chặn.** Tháo horn/cụm con nếu cần để lắp riêng servo. Probe CAD xác nhận đường trượt ngang khi tháo nắp và chặn hình học khi cố kéo dọc; không phải thử lực. Không ép nhựa vỏ servo, không dùng vít xuyên vào servo. Trước cấp điện cần thử coupon với servo thật, kiểm tra độ chắc, độ bền gờ nhựa, ren/độ rơ/dây; nếu cần chỉnh hốc theo kích thước đo. 

Đã mở lối dây tại các chỗ chắn theo proxy dẹt 5 × 2 mm từ phía sau servo, có bù khe. Chưa đo kích thước dây/đầu giắc thực hoặc mô phỏng bó dây khi chuyển động. Tháo vỏ để lắp, kiểm tra từng servo trước khi lắp cụm con và chừa vòng dây động.

## Mặt bắt horn và thanh ngang hông

Đã bỏ phần thanh nối nhô lên mặt bắt vít (khoảng 0,9–1,0 mm) ở 8/10 mặt horn, không đổi tâm trục, hốc horn Ø19,1 sâu 1,5 mm, PCD 13,4 hay lỗ vít Ø3,3. Hai đĩa bàn chân đã phẳng nên giữ nguyên. Thanh RollPitch hai bên chuyển tiếp dốc dài 6 mm từ mặt đĩa vào thân thanh; tăng bề rộng cổ thanh quanh đĩa trong vùng không cản khớp. So với Draft trước sửa, 15 mặt cắt thử trên mỗi thanh không giảm diện tích đặc; không đồng nghĩa đã chứng minh độ cứng/độ bền. Tổng thể tích đặc giảm khoảng 0,53 cm³.

Mô hình thêm 40 đầu vít M3 dạng envelope Ø6,5 × 3,2 mm, không phải kích thước đầu vít đã đo và không phải chi tiết cần in. 40 vòng tì đầu vít có mặt phẳng đủ, 10 lỗ tâm tiếp cận được. Kiểm tra đường dụng cụ theo hướng trục với servo kế tiếp chưa lắp và vỏ trang trí đã tháo; đặc biệt phải lắp horn và bắt các vít khớp yaw trước khi đưa servo roll vào gá. Thử vít thực (đường kính đầu, chiều cao, chiều dài ren và loại đầu vặn); không siết đến đáy lỗ horn. Nếu vít thực vượt envelope, cần kiểm tra lại. Mặt phẳng và quỹ đạo CAD không thay thế thử tải thực.

## Má dẫn hướng cổ chân (đã chỉnh theo ảnh kiểm tra)

Bỏ hai má trang trí trong của bàn chân, thay bằng 2 chi tiết `LAnkleRearGuide.stl` / `RAnkleRearGuide.stl`. Mặt trong má dày 3,6 mm đặt cách mặt sau case danh nghĩa 0,5 mm quanh trục, đường kính vùng dẫn hướng 15 mm, rãnh kiểu lỗ khóa, miệng hướng lên rộng 3,2 mm, hốc tròn tâm Ø6 mm và có gân gia cường. Không có horn phụ và không bắt vít vào servo. Đây là **má dẫn hướng/chặn lệch**, không phải gối đỡ quay thực, không làm mất tải uốn lên horn.

Mỗi má bắt 2 vít M3 x 10 từ dưới đế cứng, ê-cu M3 trên gá; lỗ Ø3,3, TPU có lỗ tiếp cận đầu vít Ø6,5. Đo đầu vít thật, tránh đầu vít nhô khỏi đế TPU. Tháo 2 vít rồi rút má về phía trong chân; sau đó bàn chân có thể trượt khỏi horn theo trục ra ngoài (đã tháo vít horn). Kiểm tra dây và khe thực trước khi cấp điện. Không ép má tiếp xúc vỏ servo.

Miệng 3,2 mm dành cho dây dẹt luồn theo cạnh mỏng; mô hình proxy 5 × 2 mm lọt vào miệng và xoay trong hốc tâm Ø6 mm. Chưa đo dây thật hoặc đầu giắc; tháo má khi luồn nếu cần, không ép dây.

38 góc mẫu của riêng hai má (mỗi bên -45° đến +45° bước 5°) và 16 điểm tháo lắp được kiểm tra trong CAD; xem `Draft_build.json` mục `ankle_rear_guide`. Không coi đây là giới hạn servo hoặc kiểm chứng tải thực tế.

## Bàn chân rút gọn và nhẹ hơn

Đế 48 × 82 mm được rút xuống 46 × 70 mm, góc vát 5 mm; tâm cổ chân và các lỗ horn, má dẫn hướng, đế TPU không đổi. Bỏ phần lớn má truyền lực đặc, giữ đĩa Ø25 mm quanh horn dày 5,5 mm và hai gân đầu tròn rộng 8 mm nối xuống đế. Giữ nguyên pocket Ø19,1 sâu 1,5 mm, PCD 13,4, bốn lỗ Ø3,3 và lỗ giữa Ø6. Giữ đế cứng dày 3,2 mm và TPU dày 3 mm để không thay chiều cao.

Thể tích đặc một đế cứng 19,097 → 13,311 cm³ (giảm 30,3%), TPU 11,506 → 9,214 cm³ (giảm 19,9%). Hai đế cứng + hai TPU giảm xấp xỉ 16,16 cm³ (26,4%); tổng thể tích CAD toàn bộ robot giảm khoảng 3,1%. Đây không phải khối lượng in từ slicer. Diện tích đế giảm nên phải kiểm tra cân bằng và tiếp xúc sàn, không giảm thêm tùy tiện. Cụm má dẫn hướng phía trong vẫn tháo rời như trước.

Đã kiểm tra mặt horn và các lỗ bằng probe hình học, 6 vị trí vít dọc đế mỗi chân còn đủ vòng vật liệu Ø6,5; 38 góc cổ chân mẫu và các đường lắp/tháo của hai đế. Chưa xác minh tải trên hai gân hoặc mỏi khi đứng một chân; phải in thử một cụm chân trước.

## In thử trước khi in toàn bộ

1. In `Print_Draft/FitTests/01_ServoCradle.stl`, `02_ServoCap.stl` và `03_HornFace.stl`. Không scale.
2. So khớp servo/horn thật; thử giữ dọc trục, chống xoắn, ren vít và dây dẹt. Đo cần chiều dày shim và chiều dài vít, không dùng vít quá dài.
3. Nếu đạt mới in một chân hoàn chỉnh: YawRoll, RollPitch, Thigh, Shin, Foot, AnkleRearGuide, 5 cap, Sole và ThighCover của cùng bên. Lắp bằng tay, thử toàn quỹ đạo không cấp điện.
4. Thử PETG khung, nozzle 0,4 mm, layer 0,2 mm, 4–5 wall, infill 30–40% làm điểm bắt đầu. Vật liệu, hướng in, tải, ma sát, độ bền mỏi cần xác minh; TPU cho Sole. Không tuyên bố đạt 400 g.

## Tái dựng Draft (FreeCAD Python 1.1)

Chạy BuildDraft.py → RefineDraft.py → FinishDraft.py → ImproveAnkleDraft.py → CompactFootDraft.py → NarrowAnkleSlot.py → KeyedServoMountDraft.py → HornSeatDraft.py → ShellApertureDraft.py, lần lượt; chỉ đầu ra Draft bị ghi. Sau đó khôi phục GUI metadata nếu cần bằng restore_view.py (hàm restore cho Draft.FCStd), chạy CheckDraft.py, CheckShellAperture.py, ExportDraft.py, RenderDraft.py, RenderAnkleDraft.py, RenderSlotDraft.py, ExtractKeyedServoPreview.py, RenderKeyedServoDraft.py. Khi thay đổi hình học phải chạy lại kiểm tra và đồng bộ STL.

Chỉ là nguyên mẫu CAD. Các tư thế mẫu không phải giới hạn vận hành được xác nhận, không phải mô phỏng điều khiển RL/động lực học hoặc đảm bảo robot đi được. Khối lượng robot không phải thể tích CAD; chưa có cân linh kiện/filament slicer. Chưa kiểm chứng mô-men servo, độ bền, trượt chân, tiếp xúc sàn, nguồn và nhiệt.
