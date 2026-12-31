# RS306MD 10 DOF — Draft đang chỉnh

Đây là **bản làm việc duy nhất** trong thư mục V3. File V3 chính và các bộ in V1–V3 cũ không bị sửa. Mọi chỉnh sửa sau này cập nhật Draft, không tạo thư mục V4, V5.

## Mở và kiểm tra

- `Draft.FCStd`: lắp ráp FreeCAD, đủ 10 servo, 10 horn kim loại, 10 nắp gá, vít/ê-cu hiển thị chuẩn thư viện; 40 đầu vít M3 horn tham chiếu. Không còn anten.
- `Open_Draft.FCMacro`: mở, khôi phục hiển thị và Fit All.
- `Draft.png`: ảnh render từ CAD. `Draft_Ankle.png`: cận cảnh má dẫn hướng cổ chân và cách tháo; `Draft_AnkleSlot.png`: rãnh luồn dây dẹt mới; `Draft_ServoKey.png`: rãnh định vị và cách lắp servo từ bên; `Draft_HornSeat.png`: so sánh mặt horn trước/sau chỉnh.
- `Draft.glb`: model để xem 3D; `Draft_Core.step`: phần BRep cơ khí, không bao gồm mesh vỏ.
- `Print_Draft/`: STL riêng theo tên chi tiết; chưa phải bộ in đã xác nhận thực tế.
- `Draft_build.json`: danh mục, thể tích đặc và các thay đổi.
- `Draft_verification.json`: phép thử CAD, hash của file đã kiểm tra.

## Bỏ anten và cập nhật hình vít thật (tham chiếu thư viện)

Bỏ đúng 2 anten thụ động và 2 gá anten rời. Vá hai ô chữ nhật mặt bên vỏ đầu theo mặt phẳng CAD cục bộ, không bịt các lỗ loa, mắt hoặc lỗ chức năng khác. Vỏ đầu vẫn kín, một khối. Probe mẫu thành mới khoảng 2,065 mm và mặt ngoài lõm khoảng 0,008 mm so với mặt phẳng cũ. Bỏ hai gá khỏi bộ STL; tổng giảm thêm khoảng 2,55 cm³ nhựa CAD sau tính phần vá.

Hiển thị 20 vít M2×8 (nắp gá), 40 đầu vít M3 (horn; chiều dài chưa xác nhận), 4 vít M3×10 và 4 ê-cu M3 (má dẫn hướng cổ chân) từ model Components chuẩn. Đầu trụ có lục giác chìm, bo mép/khía tham chiếu; ren xoắn thực hiện bằng mesh. 68 hình bao va chạm cũ/đã cập nhật được ẩn trong GUI, vẫn dùng để kiểm tra cơ khí. Proxy M2 dùng Ø4,2 × 2,2 mm; M3 chân dùng đầu trụ danh nghĩa Ø5,5 × 3 mm, đáy đầu vít đúng cao độ mặt dưới TPU danh nghĩa. Kiểm tra đầu vít thật để tránh nhô xuống sàn; đầu thấp chỉ khi đúng loại người dùng có. 40 đầu M3 horn chỉ hiển thị đầu vít chuẩn không suy diễn chiều dài. Dùng Open_Draft.FCMacro để hiển thị đúng; mở lại Draft nếu đang xem tài liệu cũ. Không xuất vít/ê-cu thành STL. GLB dùng lưới giản lược, FreeCAD giữ đầy đủ hình học chi tiết; STEP giữ các hình bao BRep nhẹ.

## Bàn chân bo tròn và má truyền lực liền

Hai bàn chân: nối liền phần giữa hai gân và đĩa horn bằng một má dày 5,5 mm (tăng khoảng 0,553 cm³/chiếc ở vùng web), bo chân gân R0,9 theo hướng thêm vật liệu; bo outline R11, vát nhỏ 0,6 mm ở mép trên đế cứng, giữ nguyên 46 × 70 mm và chiều cao. Đế TPU cập nhật đúng outline, giữ phẳng mặt sàn, giữ các lỗ. Giữ nguyên hốc horn tại thời điểm chỉnh chân (sau đó cập nhật Ø21 × 1,5, PCD Ø14), PCD 13,4, lỗ Ø3,3, lỗ tâm, các mặt tì vít và má dẫn hướng rời. Đế sau sửa còn 98,25% diện tích tiếp xúc CAD trước sửa; không rút nhỏ footprint. Tổng thể tích cặp đế cứng + TPU tăng ròng khoảng 0,40 cm³ (~0,5 g đặc PLA/PETG) vì ưu tiên tiết diện chịu lực. Tăng tiết diện không đồng nghĩa đã chứng minh độ bền; cần thử tải, mỏi và cân bằng thực tế. Draft_Foot.png là render CAD trước/sau.

## Hốc horn theo ảnh chuẩn: Ø21, PCD Ø14

Ảnh kích thước người dùng cung cấp: horn danh nghĩa Ø20 mm, bốn ren M3, khoảng cách tâm hai lỗ chéo đối diện 14 mm = PCD Ø14. OD thật người dùng đo Ø19,6 mm. Hốc in theo yêu cầu cuối Ø21,0 × sâu 2,0 mm, khe hở bán kính 0,50 mm theo OD danh nghĩa hoặc 0,70 mm theo OD thực đo. Không đổi trục khớp, lỗ tâm Ø6, đĩa Ø25, mặt tì horn và đầu vít. Vành nhựa danh nghĩa 2 mm, đáy 4 mm. Để tăng sâu từ 1,5 lên 2,0 mm, kéo dài đúng hình vành hốc 0,5 mm về servo (miệng local 14,0; đáy giữ local 16,0), không khoét thêm đáy, không dịch horn hoặc tâm trục; kiểm tra va chạm trước khi in. Thay chính xác 40 lỗ xuyên Ø3,3 từ PCD Ø13,4 thành Ø14: lấp lỗ cũ rồi cắt lỗ mới, không kéo dài lỗ để che sai lệch. Các tâm đầu vít và mô hình horn chuẩn đã cập nhật tương ứng. Không tự đổi độ dày/hub/spline vốn chưa có số đo.

Cả 10 chi tiết L/R (YawRoll, RollPitch, Thigh, Shin, Foot) và mẫu Print_Draft/FitTests/03_HornFace.stl đã cập nhật. Xem Draft_horn_pocket_verification.json, Draft_HornPocket.png, Draft_build.json mục horn_pcd14 (lịch sử PCD) và horn_depth_2mm (hiện tại). Kiểm tra mẫu thật theo máy in, vật liệu, horn, vít và thử tải; không scale chi tiết. Tất cả bộ in cũ giữ nguyên; Print_Draft hiện tại là bản làm việc.

## Cổ gắn trực tiếp vào đáy đầu

Thay thanh ngang 114 mm bằng mặt bích 44 × 41 mm, giữ nguyên chân cổ và cao độ đầu. FixedNeck mới cao 55 mm; bỏ HeadClampUpper và hai HeadClampSpacer. Tích hợp bốn tay/gân thuôn vào lỗ trung tâm của tấm đáy đầu ODM_head_bot_sheet; vùng đặt vít 3,2 mm, gân bổ sung 2,2 mm, tấm bích cổ dày 3,3 mm. Lưới tâm vít 32 × 29 mm, bốn lỗ xuyên Ø3,3 mm, hốc ê-cu AF5,8 × sâu 2,7 mm. Bắt 4 vít M3×10 từ dưới lên, ê-cu M3 trong đầu, dùng model Components; tổng chiều dày danh nghĩa đến hết ê-cu 8,9 mm. Kiểm tra chiều dài và kiểu đầu vít thật trước khi in.

Lắp vỏ thân trên trước, đưa cổ xuống qua ô mở, bắt chân cổ từ trên bằng dụng cụ thân Ø3 mm; lắp ê-cu vào tấm đáy đầu rồi bắt cụm đầu từ dưới. Khi tháo vỏ thân trên phải tháo cổ trước. Đường dây ở vị trí mẫu còn thông với bao hình 12 × 8 mm; chưa đo giắc thật. Giữ nguyên mặt ngoài, lỗ ghép vỏ, chiều cao và vị trí đầu.

So với cụm cổ + tấm đáy đầu ngay trước lần chỉnh: giảm 2,811 cm³ nhựa đặc CAD (khoảng 3,5 g nếu tính nhựa đặc; chưa tính khối lượng 4 bộ vít/ê-cu bổ sung). Giảm ba chi tiết in riêng. Tổng Draft 40 chi tiết lắp ráp, khoảng 488,017 cm³ đặc CAD. Diện tích mặt tì mẫu ở bốn vị trí khoảng 431,42 mm². Kiểm tra trên file mở lại: cổ một BRep hợp lệ, đáy đầu mesh kín/liên tục, bốn bộ vít vừa hình học và không xuyên vùng hốc ê-cu, dụng cụ chân cổ thông theo mẫu. Đây không phải xác nhận chịu tải, độ bền mỏi hay dung sai in. Thử gá, vít, hướng in và dây thực trước khi in toàn robot. Xem Draft_Neck.png và Draft_neck_verification.json.

## Tối ưu 8 chi tiết vỏ trang trí

Tạo 28 hốc nông từ mặt trong trên 8 chi tiết, theo vùng mặt phẳng đã đo trên chính Draft trước sửa. Đường viền hốc bo thuôn (R3 danh nghĩa, giảm nếu vùng nhỏ), giữ nguyên kích thước bao, mặt ngoài vùng khoét, vùng lỗ vít, gờ ghép, 4 trụ vỏ dưới, ngàm ốp đùi và dải kẹp cổ trên đáy đầu. Vỏ trước chia làm hai hốc, giữ một gân ngang nguyên bề dày 5 mm; không khoét lỗ xuyên. Không chuyển vị trí linh kiện hoặc đổi hệ cơ khí. Không áp bề dày đồng loạt: mặt trong hốc mới để lại 1,8 mm (đầu, đáy đầu, vỏ giữa, ốp đùi) hoặc 2,0 mm (vỏ trước/sau) + 0,025 mm bù hình học. Những vùng vỏ nguyên bản đã mỏng trước đó vẫn không đổi. Bề dày trên là thiết kế CAD, không phải bề dày in đo thực.

| Chi tiết | Trước (cm³) | Sau (cm³) | Giảm (cm³) |
|---|---:|---:|---:|
| ODM_head | 81.502 | 79.161 | 2.341 |
| ODM_head_bot_sheet | 33.746 | 30.941 | 2.805 |
| ODM_body_front | 39.825 | 34.251 | 5.574 |
| ODM_body_back | 27.295 | 26.639 | 0.656 |
| ODM_body_middle_bottom | 35.193 | 34.370 | 0.823 |
| ODM_body_middle_top | 34.189 | 33.384 | 0.805 |
| LThighCover | 16.664 | 16.116 | 0.548 |
| RThighCover | 16.488 | 15.941 | 0.547 |

Tổng giảm **14.099 cm³**, từ 507,077 xuống 492.978 cm³ toàn bộ các chi tiết in CAD (giảm 2,78%, riêng nhóm 8 chi tiết giảm 4,95%). Ước tính vật liệu đặc PLA/PETG giảm khoảng 17–18 g; khối lượng in thực tế phụ thuộc slicer. Đây là lần tối ưu bảo thủ vì phần vỏ vốn đã được khoét rỗng trước đó. Không khoét vùng chịu lực hoặc thay bằng lưới thủng để đổi dáng ngoài.

Draft_LightenedShells.png là ảnh mặt trong trước/sau từ mesh CAD; màu xanh chỉ đánh dấu mặt đáy hốc mới. Draft_lightening_checks.json ghi kiểm tra điểm mẫu bước 0,5 mm ở các hốc; không phải xác nhận độ dày tối thiểu của toàn bộ vỏ. In thử PETG/PLA với nozzle 0,4 mm, layer 0,2 mm, 4 đường thành làm điểm bắt đầu; kiểm tra riêng độ cứng tấm mỏng, độ kín, ren, ngàm và đường đi dây. Các thông số kích thước bo ESP32-S3, cổng USB và đầu nối pin vẫn cần đo thật trước khi chốt gá/vỏ.

## Ô mở khớp hông trên vỏ dưới

Bỏ các lá nhựa nhô xuống còn dư từ loạt cắt hộp né servo trước đây. Cả hai ô hông có biên thuôn, bo cung R2 danh nghĩa ở contour cắt YZ và XY; giữ lại rãnh riêng phía L cần cho vùng vít, bo góc thay cho khe vuông. Tại +45° yaw phải, thêm hõm cầu R2,2 sâu danh nghĩa 1 mm tại mặt dốc đáy để né ốp đùi R, không mở thêm lỗ lớn. Chỉ trừ vật liệu tại |X| ≥ 34,49 mm và trong khoảng Y=-26,01..78,11 mm; giữ nguyên vùng tâm thân + bốn trụ lắp, gờ ghép mặt trước/sau, vỏ trên và toàn bộ cụm cơ khí. Không thêm vật liệu vào vùng chuyển động.

Thể tích đặc vỏ dưới giảm khoảng 1,42 cm³ (~3,9% riêng chi tiết). BRep một khối, STL kín, không đổi kích thước bao. Xem hình CAD trước/sau ở `Draft_Shell.png`; chỉ cần in lại `Print_Draft/ODM_body_middle_bottom.stl` nếu các chi tiết khác đã in theo Draft liền trước. Kiểm tra `Draft_verification.json` và `Draft_shell_motion.json` (19 tư thế chung và quét từng trục yaw ±45° / roll ±20° bước 5° với vỏ dưới). Chưa phải giới hạn vận hành hoặc xác nhận sức bền, dung sai in hay đường dây động thực tế.

## Gá servo

Dùng gá tách nắp bên, mỗi nắp 2 vít M2 × 8 (20 vít cho 10 nắp); lỗ xuyên Ø2,2 mm, lỗ mồi Ø1,65 mm. Không dùng vít xuyên vào servo. Hốc horn hiện tại Ø21 mm sâu 2,0 mm; PCD Ø14 theo ảnh chuẩn. 

Cả 10 gá đã có **hốc âm tận dụng gờ nhựa trước/sau servo**. Mặt thân danh nghĩa 22 mm, phần gờ tham chiếu cao 1,5 mm; mặt định vị chừa 0,4 mm tới thân phẳng, hốc sâu danh nghĩa 1,65 mm. Hai mặt ôm gờ; vai chặn phía sau khóa theo chiều dọc servo, khe dọc danh nghĩa khoảng 0,45 mm. Gờ trước gần horn không kéo dài vai vào vùng quay horn. Kích thước biên gờ của CAD tham chiếu có phần suy ra từ dòng servo tương tự; cần đo chiều cao, chiều dài, vị trí gờ thật (người dùng ước 1–1,5 mm).

**Cách lắp mới: tháo nắp, trượt servo vào từ bên hông, bắt lại nắp. Không cố đẩy servo dọc trục qua vai chặn.** Tháo horn/cụm con nếu cần để lắp riêng servo. Probe CAD xác nhận đường trượt ngang khi tháo nắp và chặn hình học khi cố kéo dọc; không phải thử lực. Không ép nhựa vỏ servo, không dùng vít xuyên vào servo. Trước cấp điện cần thử coupon với servo thật, kiểm tra độ chắc, độ bền gờ nhựa, ren/độ rơ/dây; nếu cần chỉnh hốc theo kích thước đo. 

Đã mở lối dây tại các chỗ chắn theo proxy dẹt 5 × 2 mm từ phía sau servo, có bù khe. Chưa đo kích thước dây/đầu giắc thực hoặc mô phỏng bó dây khi chuyển động. Tháo vỏ để lắp, kiểm tra từng servo trước khi lắp cụm con và chừa vòng dây động.

## Mặt bắt horn và thanh ngang hông

Đã bỏ phần thanh nối nhô lên mặt bắt vít (khoảng 0,9–1,0 mm) ở 8/10 mặt horn, không đổi tâm trục, hốc horn tại thời điểm sửa (Ø19,1, sau đó tăng Ø20,5), sâu 1,5 mm, PCD 13,4 hay lỗ vít Ø3,3. Hai đĩa bàn chân đã phẳng nên giữ nguyên. Thanh RollPitch hai bên chuyển tiếp dốc dài 6 mm từ mặt đĩa vào thân thanh; tăng bề rộng cổ thanh quanh đĩa trong vùng không cản khớp. So với Draft trước sửa, 15 mặt cắt thử trên mỗi thanh không giảm diện tích đặc; không đồng nghĩa đã chứng minh độ cứng/độ bền. Tổng thể tích đặc giảm khoảng 0,53 cm³.

Mô hình thêm 40 đầu vít M3 dạng envelope Ø6,5 × 3,2 mm, không phải kích thước đầu vít đã đo và không phải chi tiết cần in. 40 vòng tì đầu vít có mặt phẳng đủ, 10 lỗ tâm tiếp cận được. Kiểm tra đường dụng cụ theo hướng trục với servo kế tiếp chưa lắp và vỏ trang trí đã tháo; đặc biệt phải lắp horn và bắt các vít khớp yaw trước khi đưa servo roll vào gá. Thử vít thực (đường kính đầu, chiều cao, chiều dài ren và loại đầu vặn); không siết đến đáy lỗ horn. Nếu vít thực vượt envelope, cần kiểm tra lại. Mặt phẳng và quỹ đạo CAD không thay thế thử tải thực.

## Má dẫn hướng cổ chân (đã chỉnh theo ảnh kiểm tra)

Bỏ hai má trang trí trong của bàn chân, thay bằng 2 chi tiết `LAnkleRearGuide.stl` / `RAnkleRearGuide.stl`. Mặt trong má dày 3,6 mm đặt cách mặt sau case danh nghĩa 0,5 mm quanh trục, đường kính vùng dẫn hướng 15 mm, rãnh kiểu lỗ khóa, miệng hướng lên rộng 3,2 mm, hốc tròn tâm Ø6 mm và có gân gia cường. Không có horn phụ và không bắt vít vào servo. Đây là **má dẫn hướng/chặn lệch**, không phải gối đỡ quay thực, không làm mất tải uốn lên horn.

Mỗi má bắt 2 vít M3 x 10 từ dưới đế cứng, ê-cu M3 trên gá; lỗ Ø3,3, TPU có lỗ tiếp cận đầu vít Ø6,5. Đo đầu vít thật, tránh đầu vít nhô khỏi đế TPU. Tháo 2 vít rồi rút má về phía trong chân; sau đó bàn chân có thể trượt khỏi horn theo trục ra ngoài (đã tháo vít horn). Kiểm tra dây và khe thực trước khi cấp điện. Không ép má tiếp xúc vỏ servo.

Miệng 3,2 mm dành cho dây dẹt luồn theo cạnh mỏng; mô hình proxy 5 × 2 mm lọt vào miệng và xoay trong hốc tâm Ø6 mm. Chưa đo dây thật hoặc đầu giắc; tháo má khi luồn nếu cần, không ép dây.

38 góc mẫu của riêng hai má (mỗi bên -45° đến +45° bước 5°) và 16 điểm tháo lắp được kiểm tra trong CAD; xem `Draft_build.json` mục `ankle_rear_guide`. Không coi đây là giới hạn servo hoặc kiểm chứng tải thực tế.

## Bàn chân rút gọn và nhẹ hơn

Đế 48 × 82 mm được rút xuống 46 × 70 mm, góc vát 5 mm; tâm cổ chân và các lỗ horn, má dẫn hướng, đế TPU không đổi. Bỏ phần lớn má truyền lực đặc, giữ đĩa Ø25 mm quanh horn dày 5,5 mm và hai gân đầu tròn rộng 8 mm nối xuống đế. Giữ nguyên pocket tại thời điểm rút gọn (Ø19,1, sau đó tăng Ø20,5), sâu 1,5 mm, PCD 13,4, bốn lỗ Ø3,3 và lỗ giữa Ø6. Giữ đế cứng dày 3,2 mm và TPU dày 3 mm để không thay chiều cao.

Trước đợt bo tròn và làm má liền: thể tích đặc một đế cứng 19,097 → 13,311 cm³ (giảm 30,3%), TPU 11,506 → 9,214 cm³ (giảm 19,9%). Hai đế cứng + hai TPU giảm xấp xỉ 16,16 cm³ (26,4%); tổng thể tích CAD toàn bộ robot giảm khoảng 3,1%. Đây không phải khối lượng in từ slicer. Diện tích đế giảm nên phải kiểm tra cân bằng và tiếp xúc sàn, không giảm thêm tùy tiện. Cụm má dẫn hướng phía trong vẫn tháo rời như trước.

Đã kiểm tra mặt horn và các lỗ bằng probe hình học, 6 vị trí vít dọc đế mỗi chân còn đủ vòng vật liệu Ø6,5; 38 góc cổ chân mẫu và các đường lắp/tháo của hai đế. Chưa xác minh tải trên hai gân hoặc mỏi khi đứng một chân; phải in thử một cụm chân trước.

## In thử trước khi in toàn bộ

1. In `Print_Draft/FitTests/01_ServoCradle.stl`, `02_ServoCap.stl` và `03_HornFace.stl`. Không scale.
2. So khớp servo/horn thật; thử giữ dọc trục, chống xoắn, ren vít và dây dẹt. Đo cần chiều dày shim và chiều dài vít, không dùng vít quá dài.
3. Nếu đạt mới in một chân hoàn chỉnh: YawRoll, RollPitch, Thigh, Shin, Foot, AnkleRearGuide, 5 cap, Sole và ThighCover của cùng bên. Lắp bằng tay, thử toàn quỹ đạo không cấp điện.
4. Thử PETG khung, nozzle 0,4 mm, layer 0,2 mm, 4–5 wall, infill 30–40% làm điểm bắt đầu. Vật liệu, hướng in, tải, ma sát, độ bền mỏi cần xác minh; TPU cho Sole. Không tuyên bố đạt 400 g.

## Tái dựng Draft (FreeCAD Python 1.1)

Chạy BuildDraft.py → RefineDraft.py → FinishDraft.py → ImproveAnkleDraft.py → CompactFootDraft.py → NarrowAnkleSlot.py → KeyedServoMountDraft.py → HornSeatDraft.py → ShellApertureDraft.py → OptimiseShellDraft.py → RemoveAntennaeAndSyncFasteners.py → ReduceFastenerPreview.py → SmoothFootDraft.py → DirectNeckDraft.py → ReduceFastenerPreview.py → ResizeHornPocketDraft.py → Components/ApplyHornReferenceDraft.py duck → Components/DeepenHornPocketDraft.py duck, lần lượt; chỉ đầu ra Draft bị ghi. Sau đó khôi phục GUI metadata bằng PrepareDraftView.py (ẩn các hình bao vít), chạy CheckHornPocketDraft.py và CheckDirectNeckDraft.py trước CheckDraft.py, sau đó CheckShellAperture.py, ExportDraft.py, RenderDraft.py, RenderAnkleDraft.py, RenderSlotDraft.py, ExtractKeyedServoPreview.py, RenderKeyedServoDraft.py. Trước DirectNeckDraft.py lưu cả Draft.FCStd, Draft_mesh.json và bộ in cũ vào thư mục tạm ngoài workspace để đối chiếu; dùng RenderDirectNeckDraft.py với bản mesh trước chỉnh. Trước OptimiseShellDraft.py lưu Draft_mesh.json và Draft.FCStd ra thư mục backup tạm ngoài workspace. Sau khi chạy, dùng CheckOptimisedShellDraft.py <thư mục backup> và RenderOptimisedShellDraft.py <đường dẫn Draft_mesh.json trước sửa>. Xuất lại Draft_Core.step vì hai ốp đùi là BRep. Khi thay đổi hình học phải chạy lại kiểm tra và đồng bộ STL.

Chỉ là nguyên mẫu CAD. Các tư thế mẫu không phải giới hạn vận hành được xác nhận, không phải mô phỏng điều khiển RL/động lực học hoặc đảm bảo robot đi được. Khối lượng robot không phải thể tích CAD; chưa có cân linh kiện/filament slicer. Chưa kiểm chứng mô-men servo, độ bền, trượt chân, tiếp xúc sàn, nguồn và nhiệt.
