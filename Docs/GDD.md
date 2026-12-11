# GDD

Oct 27, 2026 · @hnim3107

## 1. Tổng quan

Game lái xe máy góc nhìn thứ nhất, người chơi phải đến đích đúng giờ giữa cơn mưa thất thường kiểu Việt Nam, mà không để mình quá ướt hoặc quá quê.

**Pitch một câu:** Trời đang nắng bỗng đổ mưa, bạn đang ở làn ngoài cùng, còn 40 giây nữa là trễ giờ: tấp vào lề mặc áo mưa hay cắn răng chạy tiếp?

| Mục | Nội dung |
| --- | --- |
| Tên game | It rained this afternoon (tên tạm trước đây: Mưa Ơi Đừng Rơi) |
| Thể loại | Casual arcade, lái xe, quản lý rủi ro |
| Góc nhìn | Thứ nhất, trên yên xe máy, có gương chiếu hậu |
| Nền tảng | Trình duyệt PC (Unity WebGL); mobile web là mục tiêu phụ |
| Engine | Unity, URP |
| Đối tượng | Người Việt 16–35 tuổi, quen cảnh đi xe máy dưới mưa |
| Thời lượng | 7 màn, mỗi màn 1,5–2,5 phút; tổng 20–30 phút kể cả chơi lại |
| Ngôn ngữ | Tiếng Việt |

**Điểm độc đáo:** hai chỉ số kéo ngược chiều nhau. Mặc áo mưa chống ướt nhưng gây quê khi trời tạnh; cởi áo thì hết quê nhưng sẽ ướt nếu mưa lại. Đặt trong cảnh kẹt xe và luật "chỉ mặc áo được khi sát lề", mỗi lần đổi trời là một quyết định có cái giá.

## 2. Trụ cột thiết kế

Mọi tính năng mới phải phục vụ ít nhất một trong bốn trụ cột dưới đây; không phục vụ trụ nào thì cắt.

1. **Quyết định có cái giá.** Chạy nhanh, mặc áo, cởi áo đều tốn một thứ: thời gian, độ ướt hoặc độ quê. Không có lựa chọn miễn phí.
2. **Đọc được, nhưng không đoán trước được.** Trời luôn có dấu hiệu (mây đen, sấm), nhưng dấu hiệu có thể sai. Người chơi thua vì quyết định của mình, không vì xúc xắc vô lý.
3. **Chất Việt Nam dễ nhận ra.** Mưa rào đến rồi tạnh trong chớp mắt, xe máy tạt đầu, cảnh cả đám tấp vào lề mặc áo mưa. Người chơi phải bật cười vì "đúng quá".
4. **Vào là chơi, thua là chơi lại.** Điều khiển 5 phím, màn ngắn dưới 3 phút, khởi động lại trong 1 phím bấm.

**Trải nghiệm mong muốn:** căng thẳng khi mây kéo đến, nhẹ nhõm khi kịp mặc áo, tức cười khi vừa mặc xong thì trời tạnh.

## 3. Core loop và luật chơi

Vòng lặp trong màn kéo dài 10–25 giây mỗi chu kỳ thời tiết: đọc trời, chọn làn, phản ứng khi trời đổi, rồi quay lại tăng tốc.

1. **Chạy.** Vặn ga, lách xe, chọn làn theo tốc độ muốn đạt.
2. **Đọc trời.** Trời tối sầm và có sấm là dấu hiệu sắp mưa.
3. **Quyết định.** Tấp vào lề chuẩn bị, hoặc đánh cược chạy tiếp.
4. **Đổi áo.** Dừng sát lề, giữ phím để mặc hoặc cởi áo mưa.
5. **Quay lại đường.** Lấy lại tốc độ, nhìn gương trước khi ra làn ngoài.

Vòng lặp ngoài màn: chơi màn → nhận 1–3 sao → mở màn mới hoặc chơi lại lấy đủ sao.

### Điều kiện thắng và thua

Người chơi thắng khi chạy hết quãng đường của màn trước khi hết giờ, với cả hai chỉ số vẫn dưới ngưỡng. Thua ngay lập tức khi một trong ba điều kiện xảy ra:

| Điều kiện thua | Thông báo |
| --- | --- |
| Độ ướt ≥ ngưỡng ướt của màn | "Ướt như chuột lột!" |
| Độ quê ≥ ngưỡng quê của màn | "Quê độ!" |
| Hết thời gian | "Trễ giờ! Sếp đang gọi điện..." |

### Hai chỉ số

Cả hai chỉ số chạy từ 0 đến 100, chỉ tăng, không tự giảm trong màn.

- **Độ ướt** tăng khi dính mưa. Tốc độ tăng phụ thuộc cường độ mưa và tốc độ xe. Mặc áo mưa chặn 92%.
- **Độ quê** tăng khi mặc áo mưa mà trời tạnh (nhanh) hoặc chỉ lất phất (chậm). Mưa vừa trở lên thì mặc áo không hề quê.

| Thời tiết | Ướt/giây khi không mặc áo | Ướt/giây khi mặc áo | Quê/giây khi mặc áo |
| --- | --- | --- | --- |
| Trời tạnh | 0 | 0 | 3,0 |
| Mưa lất phất | 1,5 | 0,12 | 0,4 |
| Mưa vừa | 4,0 | 0,32 | 0 |
| Mưa rào | 9,0 | 0,72 | 0 |

Các số ướt là mức cơ bản khi đứng yên; mỗi 1 m/s tốc độ cộng thêm 4% (ở 16 m/s, mưa rào làm ướt khoảng 14,8/giây). Đây là giá trị khởi điểm để cân bằng, không phải số chốt.

&#91;embedded content: quyết định khi trời đổi · 4 kết cục khi sắp mưa, 1 bẫy khi tạnh\]

Không nhánh nào miễn phí: tấp lề trả bằng thời gian hoặc độ quê, chạy tiếp đánh cược bằng độ ướt.

## 4. Điều khiển và góc nhìn

Người chơi điều khiển bằng 5 phím trên bàn phím; đổi làn là thao tác rời rạc (mỗi lần bấm sang đúng một làn), không phải bẻ lái tự do.

| Hành động | Phím chính | Phím phụ | Ghi chú |
| --- | --- | --- | --- |
| Ga | W | ↑ | Giữ để tăng tốc đến tốc độ tối đa của làn |
| Phanh | S | ↓, Space | Giảm tốc nhanh, dùng để dừng sát lề |
| Sang làn ngoài | A | ← | Xa lề hơn, nhanh hơn |
| Vào làn trong | D | → | Gần lề hơn, chậm hơn |
| Mặc / cởi áo mưa | Giữ E | — | Chỉ khi ở làn sát lề và đã dừng hẳn |
| Chơi lại / màn tiếp | R / Enter | — | Ở màn hình kết quả |

**Góc nhìn thứ nhất** đặt camera ở độ cao mắt người ngồi xe máy (khoảng 1,3 m). Người chơi thấy tay lái, đồng hồ tốc độ và hai tay đang cầm ga. Camera nghiêng nhẹ (tối đa 8°) khi đổi làn và mở rộng FOV từ 60° lên 72° khi chạy nhanh để tạo cảm giác tốc độ.

**Gương chiếu hậu** là công cụ chơi, không phải trang trí. Một số xe chạy nhanh hơn tốc độ tối đa của người chơi và đến từ phía sau. Ra làn ngoài mà không nhìn gương sẽ bị đâm từ sau. Gương hiển thị hình lật ngang như gương thật, gắn trên tay lái ở mép trên màn hình.

**Mobile web (giai đoạn sau):** nút ga và phanh ở góc phải, vuốt trái/phải để đổi làn, nút áo mưa hiện ra khi đủ điều kiện.

## 5. Hệ thống

### 5.1 Làn đường và tốc độ

Giao thông đi bên phải, nên lề đường nằm bên phải người chơi. Làn càng xa lề càng nhanh, đó là nguồn gốc của rủi ro.

| Làn | Vị trí | Tốc độ tối đa | Mặc áo mưa? |
| --- | --- | --- | --- |
| 0 | Sát lề | 7 m/s (\~25 km/h) | Được, khi dừng hẳn |
| 1 | Giữa | 11 m/s (\~40 km/h) | Không |
| 2 | Ngoài cùng | 16 m/s (\~58 km/h) | Không |

Khi chuyển vào làn chậm hơn, xe bị ép giảm về tốc độ tối đa của làn đó (6 m/s²). Từ làn ngoài cùng vào lề, dừng và mặc xong áo mưa mất khoảng 6–7 giây; đây là con số quan trọng nhất để cân bằng với thời gian báo trước của mưa.

### 5.2 Thời tiết

Thời tiết là máy trạng thái chạy theo bộ đếm ngẫu nhiên, với bốn mức: Tạnh, Lất phất, Mưa vừa, Mưa rào.

- **Mưa đến có báo trước.** Trước khi mưa vài giây (theo màn, 2–5 giây), trời tối sầm; nếu sắp mưa vừa hoặc rào thì có tiếng sấm.
- **Mưa tạnh không báo trước.** Hạt mưa dừng ngay, nhưng mây tan chậm nên trời vẫn âm u một lúc. Đây là bẫy quê có chủ đích.
- **Báo động giả.** Trời tối sầm nhưng không mưa (xác suất theo màn, 10–35%).
- **Đổi cường độ.** Đang mưa có thể chuyển sang mức khác thay vì tạnh, ví dụ lất phất bỗng thành rào.
- **Mưa lất phất là vùng xám.** Không mặc thì ướt chậm, mặc thì hơi quê; người chơi tự cân nhắc.

Mỗi màn cấu hình: khoảng thời gian tạnh, khoảng thời gian mưa, thời gian báo trước, xác suất mưa rào, xác suất đổi cường độ, xác suất báo động giả.

### 5.3 Áo mưa

Mặc hoặc cởi áo mưa là hành động giữ phím, có thanh tiến trình, và chỉ bắt đầu được khi xe ở làn sát lề với tốc độ dưới 0,5 m/s.

- Mặc mất 4 giây, cởi mất 2 giây.
- Buông phím giữa chừng thì tiến trình về 0.
- Trong lúc thay áo, xe bị khóa, đồng hồ vẫn chạy và mưa vẫn làm ướt.

### 5.4 Giao thông

Xe cộ xuất hiện ngẫu nhiên theo mật độ của màn, gồm ba nguồn:

- **Xe phía trước** chạy 30–80% tốc độ tối đa của làn, là chướng ngại vật phải lách.
- **Xe phía sau** chạy 105–125% tốc độ tối đa của làn, sẽ vượt lên; chỉ thấy được qua gương.
- **Xe tạt đầu** là xe bất kỳ tự đổi làn ngẫu nhiên (15% mỗi 2–5 giây).

Các loại xe: xe máy (dài 2 m), taxi/ô tô con (4,5 m), xe buýt (10 m). Xe buýt chiếm làn lâu và che tầm nhìn.

### 5.5 Va chạm

Đụng xe khác không làm thua ngay, mà phạt bằng thời gian: tốc độ còn 15%, mất điều khiển 1 giây, màn hình nháy đỏ. Sau va chạm có 1 giây miễn va chạm để tránh bị đâm liên tiếp.

### 5.6 Chấm sao

- ★ Về đích.
- ★ Còn dư ít nhất 20% thời gian.
- ★ Cả độ ướt và độ quê đều dưới một nửa ngưỡng của màn.

Sao cao nhất mỗi màn được lưu lại. Thắng một màn thì mở màn kế tiếp.

## 6. Thiết kế level

Bảy màn, mỗi màn thắt chặt một áp lực khác nhau thay vì chỉ tăng mọi thông số cùng lúc. Màn 1 dạy luật, màn 2–6 mỗi màn ép một điểm yếu, màn 7 gộp tất cả.

| Màn | Bối cảnh | Quãng đường (m) | Thời gian (s) | Ngưỡng ướt | Ngưỡng quê | Báo trước (s) | Mật độ xe (xe/s) | Áp lực chính |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Sáng thứ Hai đi chợ | 800 | 120 | 70 | 60 | 5 | 0,8 | Học luật: một cơn mưa dài, dễ đoán |
| 2 | Đi phỏng vấn | 1000 | 110 | 40 | 50 | 4 | 1,0 | Không được ướt: phải mặc áo sớm |
| 3 | Đi hẹn hò | 1000 | 100 | 60 | 25 | 4 | 1,0 | Không được quê: nhiều mưa lất phất |
| 4 | Ngày đầu đi làm | 1200 | 120 | 60 | 50 | 4 | 2,0 | Kẹt xe dày, nhiều xe vượt từ sau |
| 5 | Cơn rào bất chợt | 1300 | 110 | 50 | 50 | 2 | 1,4 | Mưa rào thường xuyên, báo trước ngắn |
| 6 | Đón người yêu | 1500 | 130 | 45 | 35 | 3 | 1,5 | Báo động giả nhiều (35%) |
| 7 | Bão về | 1800 | 150 | 55 | 60 | 2 | 1,8 | Gộp tất cả, đổi cường độ liên tục |

Quy tắc cân bằng: thời gian giới hạn đặt sao cho người chơi phải chạy làn ngoài cùng khoảng 50–60% quãng đường mới kịp. Chạy toàn làn giữa (11 m/s) phải luôn trễ giờ ở màn 3 trở đi, để không có chiến thuật an toàn tuyệt đối.

Tên màn và câu mở đầu theo cốt truyện v2 ([`story_plan.md`](story_plan.md) §2a, 2026-11-13). Mỗi màn có một câu mở đầu ngắn để giao bối cảnh, ví dụ màn 3: "Hẹn 7 giờ ở quán cà phê. Trùm áo mưa kín mít lúc trời tạnh là hết cơ hội."

## 7. UI/HUD và luồng màn hình

HUD ít chữ, để mắt người chơi ở trên đường; thông tin quan trọng nhất là hai thanh chỉ số và thời gian.

| Vị trí | Thành phần | Ghi chú |
| --- | --- | --- |
| Trên giữa | Gương chiếu hậu | Gắn vào tay lái trong cảnh 3D hoặc là UI cố định |
| Trên trái | Tên màn, thời gian còn lại | Thời gian chuyển đỏ khi dưới 15 giây |
| Trên phải | Thời tiết hiện tại, biểu tượng cảnh báo bão | Biểu tượng nhấp nháy khi trời tối sầm |
| Dưới trái | Thanh độ ướt, thanh độ quê | Mỗi thanh có vạch đỏ đánh dấu ngưỡng của màn |
| Dưới giữa | Dòng gợi ý ngữ cảnh | Ví dụ "Mưa rồi! Tấp vào lề (D)" |
| Dưới phải | Tốc độ (km/h), quãng đường còn lại | Có thể đặt trên đồng hồ xe trong cảnh 3D |
| Giữa màn hình | Thanh tiến trình mặc áo, đếm ngược 3-2-1 | Chỉ hiện khi cần |
| Biểu tượng | Áo mưa đang mặc | Cạnh thanh độ quê, để người chơi nhớ mình đang mặc |

**Luồng màn hình:**

1. Màn hình tiêu đề: Chơi, Chọn màn, Cài đặt.
2. Chọn màn: 7 ô, hiện số sao đã đạt, màn chưa mở bị khóa.
3. Giới thiệu màn: tên màn, rồi Minh tự nói 2–4 câu trong khung thoại (đi đâu, vì sao hôm nay quan trọng; Enter qua từng câu), rồi ba mục tiêu (quãng đường, thời gian, hai ngưỡng). Câu thoại ở `Docs/story_plan.md` §2b.
4. Đếm ngược 3-2-1 rồi chơi.
5. Kết quả: thắng (sao, thời gian còn lại, hai chỉ số) hoặc thua (lý do hài hước), nút Chơi lại và Màn tiếp.

Phím Esc dừng game và mở menu tạm dừng: Tiếp tục, Chơi lại, Về chọn màn.

**Màn 1 làm tutorial** qua gợi ý ngữ cảnh, không có màn hình hướng dẫn riêng: gợi ý ga, đổi làn, rồi đến khi mưa thì gợi ý tấp lề và giữ E.

## 8. Art, âm thanh và bối cảnh

Phong cách low-poly màu phẳng, vừa nhẹ cho WebGL vừa để màu trời thay đổi thấy rõ từ nắng sang âm u.

### Bối cảnh: phố Sài Gòn mùa mưa

Game lấy bối cảnh Sài Gòn mùa mưa (tháng 5 đến tháng 11), khi những cơn rào chiều đến nhanh và tạnh nhanh, khớp với cơ chế thời tiết của game.

- Nhà ống sát nhau kiểu các quận trung tâm (Quận 1, Quận 3, Bình Thạnh), biển hiệu tiếng Việt, dây điện chằng chịt, mái hiên bạt.
- Vỉa hè có quán cà phê cóc, xe đẩy, người trú mưa dưới hiên khi mưa.
- Khi mưa, NPC ở lề cũng dừng lại mặc áo mưa: cảnh đặc trưng và cũng là chướng ngại vật ở làn sát lề.
- Mỗi màn đổi thời điểm trong ngày: sáng, trưa, chiều, hoàng hôn, đêm (màn 6–7).

Chi tiết riêng của Sài Gòn: mái hiên chật kín người trú mưa, đường ngập nhẹ sau cơn rào làm nước bắn lên khi xe qua, tài xế xe ôm công nghệ mặc áo mưa đồng phục.

### Thời tiết trên màn hình

- Hạt mưa dạng sọc dài, mật độ theo cường độ.
- Giọt nước trên kính mũ bảo hiểm (lớp phủ UI), đậm dần khi mưa to.
- Sương mù và ánh sáng tối đi khi trời sắp mưa; mặt đường bóng ướt khi đang mưa.
- Áo mưa nhìn thấy được trên tay người chơi (tay áo nhựa màu xanh hoặc vàng).

### Âm thanh

| Âm thanh | Khi nào |
| --- | --- |
| Mưa (vòng lặp) | Âm lượng theo cường độ mưa |
| Sấm | Khi cảnh báo sắp mưa vừa hoặc rào |
| Tiếng xe máy, còi xe | Nền giao thông, dày theo mật độ xe |
| Tiếng áo mưa sột soạt | Trong lúc mặc hoặc cởi |
| Va chạm | Khi đụng xe |
| Câu nói ngắn | Khi thua, ví dụ tiếng chuông điện thoại của sếp |

Nhạc nền nhẹ, nhịp vừa; nhạc tắt dần khi mưa to để tiếng mưa chiếm chỗ.

## 9. Kỹ thuật

Unity với URP, build WebGL. Code lõi gồm 9 script C#; mọi thông số màn nằm trong ScriptableObject để cân bằng mà không sửa code.

&#91;embedded content: kiến trúc script · 9 thành phần\]

Mũi tên chỉ hướng dữ liệu: PlayerStatus nhận cường độ mưa và tốc độ, vị trí xe; HUD đọc tất cả để hiển thị, còn GameManager gọi HUD khi bắt đầu và kết thúc màn.

### Ràng buộc WebGL

| Ràng buộc | Cách xử lý |
| --- | --- |
| Hiệu năng trình duyệt | URP, object pool cho xe; không đặt giới hạn cứng (số tam giác, hạt mưa, shadow): đo FPS trên bản Web rồi tối ưu chỗ thật sự tụt (2026-11-22) |
| Gương chiếu hậu tốn thêm một camera | RenderTexture 320×160, culling mask bỏ bớt layer trang trí |
| Font tiếng Việt | Font asset TextMeshPro tạo riêng với dải Unicode có dấu (Be Vietnam Pro hoặc Roboto) |
| Dung lượng tải | Mục tiêu dưới 30 MB; nén Brotli hoặc Gzip kèm Decompression Fallback |
| Lưu tiến độ | PlayerPrefs (trên WebGL lưu vào IndexedDB) |
| Không có đa luồng | Không dùng Thread; mọi logic chạy trong Update và coroutine |
| Âm thanh bị chặn trước khi tương tác | Bắt đầu phát âm thanh sau cú click đầu tiên ở màn hình tiêu đề |

**Mục tiêu hiệu năng:** 60 FPS trên laptop tầm trung với GPU tích hợp, không dưới 30 FPS khi mưa rào và kẹt xe dày nhất (màn 4).

## 10. Phạm vi, lộ trình và rủi ro

Bản đầu tiên là bảy màn trên một đoạn phố dùng lại, chơi bằng bàn phím trên trình duyệt PC. Thời lượng mỗi giai đoạn dưới đây là ước lượng cho một người làm bán thời gian.

&#91;embedded content: lộ trình · 5 giai đoạn, 2 cổng kiểm tra\]

Hai cổng quyết định có đi tiếp hay không: sau prototype, người chơi thử phải muốn chơi lại; sau vertical slice, bản web phải đạt ít nhất 30 FPS.

### Trong và ngoài phạm vi

| Trong phạm vi bản đầu | Để sau |
| --- | --- |
| 7 màn, 3 làn, 3 loại xe | Chế độ chơi vô tận, bảng xếp hạng |
| Điều khiển bàn phím | Điều khiển cảm ứng cho mobile web |
| Một đoạn phố dùng lại, đổi giờ trong ngày | Thêm thành phố khác (Hà Nội, Đà Nẵng) |
| Lưu sao và màn đã mở | Trang phục, màu áo mưa (chọn xe và màu xe đã làm, xem development_plan.md §0) |

### Rủi ro

| Rủi ro | Ảnh hưởng | Cách giảm |
| --- | --- | --- |
| Thời tiết ngẫu nhiên khiến thua cảm thấy bất công | Người chơi bỏ game | Báo trước tối thiểu 2 giây; màn 1–2 dùng seed cố định để chơi thử như nhau |
| Chơi an toàn ở làn giữa vẫn thắng | Không có căng thẳng | Cân thời gian giới hạn theo quy tắc ở mục 6 |
| Gương và mưa làm tụt FPS | Giật trên máy yếu | Tùy chọn chất lượng thấp: tắt giọt nước trên kính, giảm hạt mưa |
| Thiếu dấu tiếng Việt trong UI | Chữ hiện ô vuông | Tạo font asset ngay từ tuần đầu |

### Câu hỏi mở

- [x] Chốt tên game chính thức: It rained this afternoon (đã chốt).
- [x] Bối cảnh cụ thể là Sài Gòn (đã chốt).
- [x] Độ ướt chỉ tăng, không khô dần khi trời tạnh (đã chốt).
- [x] Không cho dừng trú mưa dưới gầm cầu: map không có gầm cầu (đã chốt).
- [x] Phát hành trên trang riêng, không dùng itch.io hay Facebook Instant Games (đã chốt).
