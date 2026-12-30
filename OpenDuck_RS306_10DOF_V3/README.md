# OpenDuck RS306 — V3 COMPACT

Bản nháp cơ khí 10 DOF, rút ngắn từ V2 Light. Bản gốc Open Duck Mini, V1 và V2 được giữ riêng, không sửa. Cơ khí cho 10 Futaba RS306MD, 10 horn nhôm, pin 2S, ESP32-S3 và MPU6050.

## Kích thước và thay đổi
| Thông số | V2 Light | V3 Compact |
|---|---:|---:|
| Cao không thanh anten (mm) | 321.12 | 275.12 |
| Cao kể cả thanh anten (mm) | 358.79 | 312.79 |
| Rộng × sâu (mm) | 216 × 210.72 | 216 × 210.72 |
| Hở giữa đầu và đỉnh vỏ thân (mm) | 53.29 | 23.29 |
| Khoảng tâm hông pitch–gối (mm) | 56 | 48 |
| Khoảng tâm gối–cổ chân (mm) | 56 | 48 |
| Thể tích hình học chi tiết in (cm³) | 538.618 | 532.116 |
| Khớp | 10 | 10 |

- Giảm 46 mm (14.3%) chiều cao tính từ sàn tới đầu: thân và tất cả thiết bị bên trong hạ 16 mm; cổ và đầu hạ thêm 30 mm; tâm knee hạ 8 mm; ankle giữ ở 22 mm. Tâm yaw / roll / hip pitch / knee / ankle ở z=154 / 120 / 118 / 70 / 22 mm.
- Giữ dáng đầu, thân, mắt, bàn chân vàng, ốp đùi trắng, 2 anten thụ động 85 mm. Vỏ đầu và thân vẫn theo STL nguồn Open Duck Mini V2, thu đều 80% và đã khoét nhẹ trong V2; không thu servo/pin theo tỷ lệ. Ốp đùi được rút theo chân, ngàm dời xuống và khoét cạnh để tránh horn/kẹp đầu servo gối. Sải tâm chân 156 mm, bàn chân 48 × 82 mm, TPU 3 mm.
- 33 STL in chính: 532.116 cm³ tổng thể tích CAD, giảm 1.21% so V2 và 15.16% so V1 (627.175 cm³). Không phải thể tích filament do slicer, không phải tổng khối lượng. Nếu in PETG đặc với 1.27 g/cm³ thì xấp xỉ 676 g nhựa; in có infill tùy thực tế. Không khẳng định đạt mốc 400 g. Khối lượng robot và tâm khối lượng chưa được cân/đo xác nhận.
- Kích thước servo/horn giữ nguyên: envelope 35.8 × 19.6 × 25 mm; horn OD 18.6 mm, PCD 13.4 mm, hốc Ø19.1 sâu 1.5 mm; lỗ M3 Ø3.3, lỗ tâm Ø6. Gá đuôi servo 26 × 20.6 mm (0.5 mm clearance mỗi bên danh nghĩa). Không in spline, không giả định có 10 trục đỡ phụ. Đai giữ thân servo, kiểm tra lực giữ và dây thật.
- 2S envelope 37 × 21 × 70 mm đặt đứng khoang sau, z=118–188 mm; ESP32-S3 51 × 23 × 8 mm giả định, MPU6050 GY-521 20.26 × 15.56 mm, khoảng tâm 2 lỗ 15.24 mm. Đo pin/module/giắc và bộ cấp nguồn, bus; chưa có kích thước nguồn/bus cụ thể.
- Cổ cố định, anten thanh nhẹ thụ động không cần servo hoặc in STL.

## Kiểm tra và giới hạn
- Kiểm tra BRep, mesh, STEP và các chi tiết STL riêng; xem export_verification.json. Neutral không phát hiện giao thể tích >0.1 mm³ giữa khung, servo, horn, linh kiện và ốp; không phát hiện đường giao với các mesh vỏ.
- 60 mẫu chuyển động đơn trục (±5°, ±10°, ±20°, 9 trục còn lại ở neutral), kiểm tra va chạm core và giao tuyến mesh. Xem motion_samples.json. Chỉ kiểm tra hình học tại mẫu, không phải giới hạn vận hành hoặc chứng nhận đi bộ.
- Chưa kiểm tra tải, dung sai in, lắp thực, dây điện, độ bền mỏi, độ cứng ngàm, va chạm liên tục/kết hợp, chạm sàn, góc rộng hơn hoặc mô-men. Chưa có firmware/RL. Không dùng policy gốc trực tiếp.
- Vỏ nhẹ và cổ giữ đúng cách lắp V2, cần thử thực tế trước khi in cả bộ. Không cấp nguồn trước khi kiểm tra cơ khí, dây/nguồn và giới hạn.

## In thử
1. In FitTests/01_TailCup.stl, 02_HornFace.stl, 03_Body_16mmPattern.stl để so khớp với phần cứng thật.
2. In thử một đùi, ốp đùi và lắp bằng tay. Kiểm tra khe horn, đai, dây và ngàm. Dùng vít đúng chiều dài.
3. Thử nozzle 0.4 mm, layer 0.2 mm, khung PETG 4–5 walls 30–40% infill; vỏ PLA/PETG 2–3 walls 10–15% infill, đế TPU. Kiểm tra preview slicer và trọng lượng thực. Thông số này là gợi ý thử, không chứng nhận chịu lực. Không scale lại các STL.
4. In đầy đủ khi đã xác nhận lắp, tải, clearance. STL/Core 19 chi tiết; STL/BodyLite 7 chi tiết; STL/OriginalShell 7 chi tiết. FitTests riêng 3 chi tiết, không in nguồn Reference.

## Tệp
- OpenDuck_RS306_10DOF_V3.FCStd: full assembly; ẩn Shell và LegCovers để xem cơ cấu. Vỏ là mesh, khung cơ khí BRep.
- Open_V3.FCMacro: mở và khôi phục màu, fit view GUI.
- Core_RS306_10DOF.step: core và linh kiện, không có mesh vỏ/ốp hoặc anten.
- OpenDuck_RS306_10DOF_V3.glb: toàn bộ lắp ráp có màu.
- Preview.png và Comparison.png: render hình học CAD; Comparison có cùng tỷ lệ vật lý hai phiên bản.
- Build.FCMacro, LightenShell.py, Reference: tái tạo thiết kế. Build sử dụng STL light tạo ở kích thước nguồn và scale .8. Chạy Build trước khi dùng export_glb.py/render_preview.py. compare_preview.py cần V2 cùng cấp thư mục đã có mesh_preview.json.
- validation.json, shell_lightening.json, shell_crossings.json, motion_samples.json, export_verification.json: kết quả kiểm tra.
- Nguồn Open Duck Mini V2: Reference/ODM/NOTICE.txt và Reference/OpenDuck_LICENSE.txt (Apache-2.0).
