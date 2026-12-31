# SpiderMech RS306 8 DOF — Draft đang chỉnh

**ĐANG DUYỆT CAD — chưa cập nhật Print_Draft hoặc Print_Draft.zip theo yêu cầu người dùng.** Bộ in và Draft_verification.json còn ở phiên bản trước khi chỉnh thanh sát nắp; chỉ dùng Draft hiện tại để xem/duyệt.

Chỉ sửa `Draft.FCStd`, không sửa bản V8 chính hoặc các thư mục `Print_Draft_Current`, `Print_Draft_Current 2` đã gửi in. Bộ `Print_Draft/` và `Print_Draft.zip` là bộ hiện tại lấy từ đúng cấu hình 20 chi tiết của Current 2, có cập nhật 8 chi tiết truyền động (4 Coxa, 4 Tibia) và 4 nắp Coxa.

## Hốc lắp horn theo ảnh chuẩn

- Horn danh nghĩa Ø20 mm, 4 ren M3, 14 mm giữa hai tâm chéo đối diện = PCD Ø14; người dùng đo OD thực Ø19,6. Các kích thước hub, bích, spline chưa xác nhận.
- 4 Coxa và 4 Tibia: hốc Ø21 mm sâu 2,0 mm, khe bán kính danh nghĩa 0,50 mm (theo OD thực 0,70 mm). Đĩa ngoài Ø26 mm, vành danh nghĩa 2,50 mm. Miệng trượt ngang coxa rộng 21 mm, sâu 2 mm. Tăng vành 0,5 mm về phía servo, giữ nguyên mặt tì horn, giữ trục, horn và vít. Lần giảm dày Coxa tiếp theo theo yêu cầu người dùng đưa đáy Coxa về 1,5 mm; đáy Tibia vẫn 5 mm.
- Bốn vị trí lỗ M3 danh nghĩa Ø3,3 được chuyển đúng PCD Ø14, bằng cách lấp hình lỗ cũ và cắt lỗ ở tâm mới. Giữ slot radial ±0,35 mm của thiết kế nhện, lỗ tâm Ø6 và trục khớp. Mô hình flange kim loại dùng thư viện chuẩn; hub/lỗ tâm tham chiếu cũ giữ nguyên.
- Bộ Print_Draft/FitTests/DriveHorn_Face.stl đã chỉnh đúng hốc và PCD. Mẫu này chỉ kiểm tra độ khít hốc và lỗ; không đại diện cho độ dày đáy Coxa 1,5 mm. Thử một chân lắp thật trước khi in cả bộ. Không scale; thử tải vùng vành sau mở rộng.
- Draft_horn_build.json mục horn_pcd14 và horn_depth_2mm; Draft_verification.json ghi kết quả đo/kết quả kiểm tra đúng file CAD. Chỉ kiểm tra CAD, không xác nhận tải, mỏi, dung sai in, hiệu quả đi bộ.

## Kích thước chân hiện tại

- 4 Tibia: thân **3,6 mm** (từ 6,5 mm ban đầu, rồi 3,5 mm); giữ mặt phẳng giữa thân, hình biên và tâm các lỗ. Vùng đĩa horn 7 mm, đáy hốc 5 mm; đoạn thuôn 10,5 mm từ R14,5 đến R25. Thể tích mỗi cẳng 7,733 → 5,799 cm³ (giảm 25,0%).
- 4 Coxa: vùng thân má chủ động 3,6 mm; đĩa horn tổng 3,5 mm, đáy hốc còn 1,5 mm; má sau 2,8 mm. Giữ mặt tì horn local +16, miệng +14, mặt trong má sau local −11,5; không thay tâm lỗ, dây hoặc trục. Giữ chuyển tiếp thuôn tại gốc nối thay vì giảm dày đột ngột toàn bộ gốc.
- Đầu tròn gá sau thu từ Ø15 xuống Ø12 mm; thân thuôn về đầu, giữ khe đi dây và mặt trong/khe hở với servo.
- 4 CoxaNoseCap: kéo dài hai đầu mỗi bên 2 mm, dài tổng 30 mm thay 26 mm; mép nhựa từ lỗ M2 đến đầu tăng 0,3 → 2,3 mm. Bo góc R1; giữ dày 3,2 mm, Ø2,2 lỗ xuyên, tâm và bước lỗ 23,2 mm, mặt tì đầu vít. Bao mặt tì Ø4,2 được kiểm tra trên CAD. 4 HipServoCap không thay.
- Lưu ý: đáy đĩa Coxa 1,5 mm là vùng chịu lực mỏng theo kích thước tổng 3,5 mm do người dùng chỉ định. Không xác nhận độ bền/lực siết; đo chiều dài vít M3 thực, không để chạm đáy horn. In thử một cụm Coxa/Tibia và nắp, kiểm tra lực uốn/xoắn và mỏi trước khi in toàn bộ.

## Gia cường hai vùng được chỉ trên ảnh

- 8 ngàm nhỏ ở phía nắp Coxa (2 ngàm mỗi chân): đầu ngàm từ 0,8 lên 2,5 mm bằng cách bổ sung nhựa ra phía ngoài; giữ nguyên mặt trong dẫn vào servo, vị trí ngàm và kích thước vùng lắp. Không đổi nắp hoặc vít.
- Chân nối từ má horn sang gá servo gối: bù kín khoảng trống 1,5 mm giữa mặt trên gá và mặt dưới má horn, tăng vùng liên kết theo hướng bán kính từ x20,5 tới x26 (5,5 mm); chuyển tiếp vát vào má trên. Không thay mặt tì horn, tâm lỗ hoặc lòng gá.
- Thêm khoảng 0,102 cm³ nhựa mỗi Coxa (0,409 cm³ cả bốn). Hai vùng gia cường không phát sinh giao thoa trong tư thế trung tính và 48 mẫu đường trượt servo gối (chỉ kiểm phần nhựa bổ sung so với case/vít case).
- Vùng ngàm dày hơn có thể ít đàn hồi hơn; kiểm tra khả năng lắp bằng tay, độ khít, hướng lớp in/support trên slicer và in thử một Coxa. Không bảo đảm hết lỗi in hoặc độ bền thực.

## Thanh gờ sát dưới nắp (lần chỉnh CAD chưa xuất in)

- Thanh mép nhỏ riêng biệt, không phải đầu ngàm lần trước: radial x32,4..33,0 trước chỉnh (0,6 mm), nay x32,4..35,4 (3,0 mm), bồi ra phía gá và nối liền với ngàm. Mặt đặt nắp x32,4, lỗ M2, độ hở servo giữ nguyên. Có tăng nhô ngoài 0,02 mm để tránh mặt đồng phẳng trùng nhau gây lỗi boolean CAD.
- 4 Coxa đã sửa, 8 thanh đo đủ 3 mm trên CAD; không thay Tibia/nắp. 6 tư thế kiểm phần vật liệu mới không va chạm, 28 mẫu tháo nắp và 48 mẫu trượt case servo; tessellation CAD kín. Chưa in thử/kiểm tải.
- Draft_CoxaCapLip.png và Draft_pending_verification.json là ảnh/kiểm tra **CAD mới nhất**. Chưa xuất STL hay ZIP theo yêu cầu. Chỉ khi chốt mới đồng bộ 4 Coxa vào Print_Draft và đóng ZIP.

## Kiểm tra và bộ in (phiên bản đã đóng trước đó)

- Draft_Coxa_Reinforcement.png, Draft_LegRefinement.png, Draft_Tibia_36.png: ảnh so sánh hình CAD trước/sau. Draft_verification.json chứa số đo 4 Coxa, 4 Tibia, 4 nắp, 8 hốc; 6 tư thế mẫu, 44 mẫu trượt lắp Coxa, 28 mẫu tháo nắp, 48 mẫu trượt servo gối kiểm phần thêm; 21 STL kín/liên tục. Chỉ xác nhận các phép kiểm hình học và không va chạm trong các mẫu đã kiểm, không xác nhận tải thực.
- Lần gia cường cuối chỉ thay 4 STL Coxa so với Draft ngay trước đó. Các Tibia, nắp, khung và mẫu thử dùng lại. Nếu đang dùng bản trước toàn bộ đợt chỉnh độ dày, cần cập nhật cả 4 Tibia và 4 CoxaNoseCap.

Các thư mục Current, Current 2 đã gửi in và bản V8 chính không thay. Draft.FCStd, Draft.png, Draft.glb, Draft_Core.step, Print_Draft.zip là bộ hiện tại. Các bước tái dựng đã thực hiện: Components/ApplyHornReferenceDraft.py spider, Components/DeepenHornPocketDraft.py spider, ThinTibiaDraft.py, RefineCoxaDraft.py, FinalizeLegThicknessDraft.py <backup-trước-giảm-Tibia>, ReinforceCoxaTabsDraft.py, PrepareHornDraftView.py <backup>, CheckHornDraft.py <backup-trước-gia-cường-Coxa>, RenderHornDraft.py, RenderCoxaReinforcementDraft.py <backup-trước-gia-cường-Coxa>, RenderLegRefinementDraft.py <backup-trước-sửa-Coxa>, RenderThinTibiaDraft.py <backup-trước-giảm-Tibia>. Các backup dùng để tái dựng/kiểm tra là CAD của bước tương ứng.
