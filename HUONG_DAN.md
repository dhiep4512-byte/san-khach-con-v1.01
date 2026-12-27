# PropHunter v4.19: hướng dẫn cài đặt và sử dụng

## Có gì mới ở v4.19
- **Tách riêng cột Khách chưa nhắn và mục Đã nhắn tin (`index.html`):**
  - Cột bên trái của tab **Săn khách & chốt sale** mặc định chỉ hiển thị khách **Chưa nhắn (`Mới bắt`)** cho gọn mắt, không còn bị trộn lẫn khách đã xử lý.
  - Khi bấm **✓ Đã nhắn tin** (ngay trong khung chi tiết), bấm **[D] Đã nhắn tin**, nhấn phím **`D`**, hoặc đổi trạng thái sang `Đã nhắn/gọi`, khách lập tức **ẩn khỏi cột bên trái**, tự chuyển sang mục **Đã nhắn tin** (cập nhật số đếm trực tiếp trên thanh tab), và tự động chọn luôn khách chưa nhắn tiếp theo để bạn chốt liên tục.
  - Thêm mục **Đã nhắn tin** ngay trên thanh tab trên cùng và bộ chuyển nhanh `Chưa nhắn / Đã nhắn tin` ở đầu cột trái (có thể lọc riêng theo `Đã nhắn/gọi`, `Đã hẹn xem nhà`, `Đã chốt`, `Không hợp`).
- **Bổ sung địa danh Hà Nội (`bridge_server.py`):** Thêm `Nguyễn Bá Khoản` (Cầu Giấy) và `Bệnh viện Da liễu` (Đống Đa).

## Có gì mới ở v4.18 (Bộ lọc thông minh 3 tầng — chuẩn hóa từ 51+ mẫu sale thực tế)
- **Tầng 1 — Gọt bỏ cụm mồi nhử / chữ ký sale trước khi xét ý định (`bridge_server.py` + `scanner.js`):**
  - Tự vô hiệu hóa các câu chữ ký/slogan quảng cáo như `Hỗ trợ tìm phòng...`, `Tư vấn tìm trọ miễn phí`, `Tìm phòng khó - Có 90Land`, `Không cần tìm đâu xa`, `Cần tìm khách thuê`, `Cho bạn nào đang cần phòng`, `Ai có nhu cầu thuê phòng`, `Pass lại phòng`, `Tìm bạn cùng phòng`, cùng các biến thể gõ thiếu/chèn chữ như `ho thuê`, `cho thê`, `cho nữ thuê`.
  - Tách riêng từ khóa `ib mình`, `xin giá`, `tư vấn căn` chỉ áp dụng cho **Bình luận** (không làm lọt bài rao ngắn kiểu `Quan tâm ib mình`, `Qtam ib mình`).
- **Tầng 2 — Chấm điểm đối trọng 2 chiều (`sale_score` vs `buyer_score`) + chặn cứng dịch vụ rác & ngoại tỉnh:**
  - Chấm điểm song song tín hiệu Sale/Chủ trọ (tự xưng `mình có phòng / còn trống X phòng / khai trương`, nhãn `L.H / Zalo / call/zl / SĐT (Zalo) / SĐT: Tên`, địa chỉ cụ thể, đầu mục mô tả, đơn giá điện nước, chuỗi hashtag giá, tên Page/thương hiệu) đối trọng với tín hiệu Khách hàng thật (ngôi thứ nhất đi tìm, tầm tài chính ước lượng, yêu cầu ở 1 mình / không ở ghép / câu hỏi).
  - Chặn thêm quảng cáo dịch vụ ngoài BĐS (`dọn nhà`, `chuyển nhà`, `vận chuyển rác`), bài chèn link rác (`-L--ea----r---n----`), bài ngoại tỉnh (TP.HCM / Đà Nẵng), và vẫn **giữ nguyên ngữ cảnh bài sale để Extension bắt trọn bình luận chốt nóng (`ib`, `xin giá`, `còn phòng k`) của khách thật bên dưới**.
- **Tầng 3 — Cải thiện công thức chấm điểm 1–10 & trích xuất chuẩn:**
  - Không còn cộng `+1 điểm` SĐT khi bài có dấu hiệu sale; thay vào đó ưu tiên cộng điểm cho bài có tín hiệu khách hàng thật rõ ràng.
  - Sửa đọc giá cho `4tr950`, `5 củ 5`, `2.500.000đ/tháng`; sửa trích xuất SĐT định dạng `09456.34.728`, `03.678.50.657`, `O36979OO45`; dọn sạch đuôi `Ẩn bớt` / `Xem thêm` và bổ sung thêm tuyến phố Hà Nội (`Lê Văn Lương`, `Tạ Quang Bửu`, `Văn Tiến Dũng`, `Yên Xá`, `Bằng Liệt`, `Ngọc Hồi`, `Đông Tác`, `Trần Quý Cáp`, `Trường Chinh`…).

## Có gì mới ở v4.17
- **Sửa triệt để lỗi tin cho thuê đặt địa chỉ ở đầu dòng lọt qua bộ lọc (`bridge_server.py` + `scanner.js`):**
  - Loại bỏ cụm `cho thuê` trước khi so khớp từ khóa ý định để cụm `CHO THUÊ PHÒNG` (như `225 Lĩnh Nam CHO THUÊ PHÒNG 2tr5 VSKK`) không còn khớp nhầm với từ khóa `thuê phòng` của khách tìm nhà.
  - Tự động nhận diện và chặn các bài có cụm rao `cho thuê phòng / nhà / trọ / căn / studio / ccmn`, `bán nhà / bán đất / bán chung cư` ở bất kỳ vị trí nào trong bài (không chỉ ở đầu dòng), nhưng vẫn giữ an toàn cho khách hỏi kiểu `ai có phòng cho thuê...` hay `tìm phòng cho thuê...`.
  - Sửa lỗi nhận diện `Liên hệ/Zalo: ...` (có dấu tiếng Việt) trong bộ phát hiện tin rao và bổ sung `Lĩnh Nam`, `Vĩnh Hưng` (Hoàng Mai) để bình luận của khách bên dưới bài rao vẫn thừa kế đúng quận & mức giá.

## Có gì mới ở v4.16
- **Bộ nhận diện thông minh chặn tin môi giới / chủ trọ rao phòng giả dạng "chia sẻ" (`bridge_server.py` + `scanner.js`):**
  - Chặn ngay các cụm đặc trưng của tin seeding/cho thuê: `danh sách phòng`, `cho bạn đang tìm`, `cho ai đang tìm`, `inbox page`, `quản lý nhà trọ`, `hoàn toàn miễn phí`, `không nhận người nước ngoài`, `không xe điện`, `phù hợp sinh viên và người đi làm`, `tìm phòng thông minh`…
  - Tự nhận diện cấu trúc tin rao phòng dựa trên tổ hợp dấu hiệu: ghi **địa chỉ số nhà / ngõ / ngách cụ thể** (`Số 32 ngách 91 ngõ 185...`), viết lách **Zalo kiểu `Z.a.l.o` / `z.alo`**, gắn **từ 2 hashtag trở lên** (`#shome #remo #phongtroDongDa`), dùng đầu mục mô tả tòa nhà (`Địa chỉ:`, `Nội thất:`, `Lưu ý:`, `Vị trí thuận tiện:`), hoặc quy định `tối đa X người / xe`.
  - Các bài bị nhận diện là tin rao phòng trên Facebook vẫn được giữ ngữ cảnh để Extension **bắt trọn bình luận chốt nóng (`ib`, `xin giá`, `còn phòng k`) của khách thật bên dưới bài đó**.
  - Tự cắt bỏ chữ thừa `Ẩn bớt` / `See less` ở cuối bài viết sau khi bấm mở rộng.

## Có gì mới ở v4.15
- **Mở Bài gốc & Trang cá nhân ở tab riêng hoàn toàn tách biệt khỏi luồng quét (`index.html` + `scanner.js` + `background.js`):**
  - Khi bấm **Bài gốc ↗**, **Trang cá nhân ↗** (hoặc nút trên Telegram), hệ thống mở tab mới kèm cờ `#ph_view=1` và tự khóa chế độ **Tab xem bài** (huy hiệu chấm xanh dương góc dưới bên trái).
  - Tab xem bài sẽ **không tự cuộn, không tự tải lại, không tự đóng popup và không bị chuyển hướng ngược về đầu nhóm**, đảm bảo không xung đột với các tab đang quét nền.
- **Bắt chuẩn đường dẫn bài viết gốc trên Facebook (`scanner.js` + `index.html`):**
  - Tự kích hoạt lấy link thật trên mốc thời gian bài viết, hỗ trợ đủ các định dạng `/posts/`, `/permalink/`, `pfbid`, `multi_permalinks`, `story_fbid` và làm sạch tham số theo dõi `__cft__`.
  - Nếu bài cũ chưa có link bài lẻ, Dashboard hiển thị thêm nút **Tìm bài trong nhóm ↗** (mở thẳng trang tìm tên tác giả trong nhóm ở chế độ xem riêng).
- **Chặn tin quảng cáo kéo nhóm / quét QR (`bridge_server.py` + `scanner.js`):** Tự loại bỏ các tin quảng cáo kiểu `Quét QR để tham gia ngay`, `Tham gia nhóm để nhận phòng mới mỗi ngày`, `Không thu phí người thuê`.

## Có gì mới ở v4.14
- **Sửa triệt để lỗi "Chấm xanh nhưng Đọc: 0" trên nhóm Facebook (`scanner.js`):**
  - Sửa lỗi hàm `isCommentArticle()` nhận nhầm toàn bộ bài đăng chính thành bình luận khi bài có bình luận xem trước (`comment_id=`) và không có thuộc tính `data-ad-preview="message"` — nguyên nhân khiến `fbOwnText()` loại sạch văn bản bài viết và trả về `Đọc: 0`.
  - Bổ sung cơ chế nhận diện dự phòng theo thanh nút **Thích / Bình luận** trong `div[role="main"]`, duyệt qua nhiều lớp bọc của `div[role="feed"]` và đọc văn bản dự phòng sạch (kể cả bài chữ trên nền màu dùng `background-color` / `background-image`).
  - Hiển thị thông số chẩn đoán ngay trên huy hiệu (`khối/rỗng/feed/art/btn`) nếu trang không đọc được bài nào để nhận biết ngay lỗi giao diện Facebook.

## Có gì mới ở v4.13
- **Tự nạp lại script vào mọi tab Facebook/Threads đang mở (`background.js` + `manifest.json`):** Bổ sung quyền `scripting` để ngay khi bạn bấm **Reload** Extension hoặc bật trình duyệt, Extension tự kích hoạt quét trên tất cả tab đã mở sẵn mà không cần F5 thủ công từng tab.
- **Sửa lỗi huy hiệu trạng thái bị ẩn chữ trên Facebook (`scanner.js`):** Loại bỏ hoàn toàn `innerHTML` (bị Facebook Trusted Types chặn) sang tạo phần tử DOM bằng `textContent`, giúp huy hiệu `PropHunter v4.13 · Đọc: X · Gửi: Y` luôn hiển thị rõ góc dưới bên trái mỗi tab.
- **Chống treo vòng quét & rụng bài viết chính (`scanner.js` + `background.js`):** Thêm giới hạn thời gian 6–8 giây cho mọi kết nối tới Bridge để vòng quét không bao giờ bị kẹt cứng; bổ sung cuộn dự phòng cho khung `role="main"`; ngăn bình luận/thẻ con làm rụng bài đăng chính khi gom bài; in nhật ký `[Quét] +X bài` trực tiếp trong cửa sổ Python để theo dõi thời gian thực.

## Có gì mới ở v4.12
- **Sửa triệt để lỗi tab nền bị đóng băng không quét trên Microsoft Edge:**
  - Bộ file `RUN_1MAY.bat`, `RUN_HUB_MAY1.bat`, `RUN_MAY2.bat` và nút mở Edge trên Dashboard tự thêm cờ chống ngủ tab nền (`--disable-background-timer-throttling`, `--disable-features=msEdgeSleepingTabs`).
  - `background.js` dùng `chrome.alarms` gửi nhịp đánh thức các tab Facebook/Threads/Instagram mỗi 30 giây ngay cả khi bạn đang ở tab Dashboard.
  - `scanner.js` chuyển sang cuộn tức thì (`window.scrollBy(0, ...)`) thay vì `behavior: "smooth"` để không bị dừng cuộn khi tab nằm ở nền.
- **Bắt chuẩn bài viết chữ trên nền ảnh màu (như bài tìm phòng nền màu trên Facebook Group):** Nâng cấp `collectFbPostRoots()` và `fbOwnText()` nhận diện trực tiếp khối chữ đè trên nền ảnh màu (`background-image`) và `span[dir="auto"]`.
- **Hoạt động ngay khi chuyển trang trong Facebook (SPA) & hiển thị huy hiệu trực quan:** Extension tự theo dõi khi bạn chuyển từ Trang chủ Facebook vào Nhóm/Tìm kiếm mà không cần F5, kèm huy hiệu nhỏ góc dưới bên trái mỗi tab (`PropHunter v4.12 · Đọc: X · Gửi: Y`) để kiểm tra tình trạng quét ngay lập tức.

## Có gì mới ở v4.11
- **Không bỏ sót bình luận dưới bài rao phòng của chủ trọ/môi giới (`scanner.js`):** Tách riêng hàm nhận diện bài rao bán/cho thuê (`looksLikeListing`) để tránh nhận nhầm bài rao có chữ `tài chính` / `ib mình` thành bài khách tìm; nhờ đó bình luận `ib`, `xin giá`, `còn phòng k` bên dưới bài rao được quét đầy đủ.
- **Sửa lỗi nhận nhầm Khách Thuê thành Khách Mua (`bridge_server.py`):** Bỏ 2 từ khóa trung tính `tài chính` và `ngân sách` khỏi nhóm từ khóa Mua; tận dụng thêm đơn vị `/tháng` và khoảng giá (≤ 50 triệu → Thuê, ≥ 500 triệu → Mua) để tách chuẩn sang tab `KhachThue` / `KhachMua` và ghép kho chính xác.
- **Không chôn nhu cầu mới của khách quay lại (`bridge_server.py`):** Chỉ gộp bài đăng lại vào hồ sơ đang mở trong vòng 14 ngày (tự điền bổ sung SĐT/khu vực/tài chính còn thiếu); nếu hồ sơ cũ đã ở trạng thái `Không hợp` hoặc `Đã chốt` thì tạo hồ sơ mới ở `Mới bắt` và báo Telegram bình thường.
- **Nhận diện quận từ tên Trường Đại học, Bến xe & cụm văn phòng Hà Nội (`bridge_server.py`):** Bổ sung hàng loạt địa danh lớn (`ĐH Quốc Gia`, `Sư Phạm`, `ĐH Thương Mại`, `Ngoại Thương`, `FTU`, `ĐH Luật`, `Thủy Lợi`, `Bách Khoa`, `Kinh Tế Quốc Dân`, `NEU`, `ĐH Xây Dựng`, `ĐH Hà Nội`, `Bưu Chính`, `PTIT`, `ĐH Công Nghiệp`, `Mỏ Địa Chất`, `HV Tài Chính`, `Keangnam`, `Bến xe Mỹ Đình`, `Giáp Bát`, `Nước Ngầm`, `Aeon Hà Đông/Long Biên`…).
- **Thêm bộ lọc Bài đăng / Bình luận trên Dashboard (`index.html`) & mở rộng Facebook Search (`manifest.json`):** Cho phép lọc riêng *Chỉ bài đăng* hoặc *Chỉ bình luận* ngay cột trái, và tự chạy extension trên cả `facebook.com/search/top/*`, `search/latest/*`, `search/posts/*`.

## Có gì mới ở v4.10
- **Bắt bình luận ngắn chốt nóng dưới bài rao phòng/nhà (`scanner.js` + `bridge_server.py`):** Cho phép bắt các bình luận ngắn từ 2 ký tự như `ib`, `xin giá`, `còn k`, `còn phòng không`, `quan tâm`, `xin ảnh`, `xin địa chỉ`, `giá sao`, `xem phòng`… dưới các bài đăng cho thuê/bán (đồng thời tự loại bỏ phản hồi của chính chủ bài đăng kiểu `đã ib`, `check tin nhắn` và bình luận dưới bài rủ ở ghép).
- **Tự thừa kế khu vực, tầm giá và nhu cầu từ bài đăng gốc cho bình luận:** Khi khách chỉ bình luận ngắn như `xin giá ạ`, Extension đính kèm ngữ cảnh bài gốc (`parent_content`) để Bridge tự suy ra quận, tầm giá, nhu cầu mua/thuê và hiển thị luôn trích đoạn bài gốc trên Dashboard / Telegram / Google Sheets.
- **Chờ đọc ngay sau khi bấm "Xem thêm" & quét luôn bài trong khung popup:** Sau khi bấm `Xem thêm` trên bài dài, Extension chờ 1,5–2 giây rồi đọc luôn nội dung trước khi cuộn trang (không còn bị trôi mất bài dài); nếu bài mở trong hộp thoại `dialog`, Extension cũng quét xong rồi mới đóng popup.
- **Quay vòng nhanh đầu nhóm (5–8 phút / 25–30 bài mới nhất):** Tập trung quét liên tục 25–30 bài mới nhất đầu nhóm Facebook và tự tải lại trang theo chế độ *Bài viết mới nhất* mỗi 5–8 phút để tiếp cận khách trong vài phút đầu.

## Có gì mới ở v4.9
- **Sửa triệt để lỗi bỏ sót bài đăng chính trên Facebook Group (`scanner.js`):** Bắt đủ cả bài đăng không gắn `role="article"` (giao diện Facebook mới, bài nền màu, bài viết trong `div[role="feed"]` và `aria-posinset`), đồng thời lấy được tên thành viên dùng biệt danh nhóm (như `KindRaccoon3913`).
- **Chống bắt nhầm bình luận rủ ở ghép / chào phòng:** Tự động bỏ qua bình luận nằm dưới bài đăng của khách đi tìm phòng/nhà; bổ sung bộ lọc chặn tin `ở ghép`, `tìm bạn ở ghép`, `pass phòng`, `nhượng phòng` (nhưng vẫn giữ an toàn cho khách viết `"không ở ghép"`).
- **Không lọc sót khách viết ngắn hoặc viết tắt:** Giảm độ dài tối thiểu từ 22 xuống 12 ký tự (bắt được bài kiểu `"Tìm trọ Mỹ Đình 3tr"`), mở rộng từ khóa thuê phòng (`tìm trọ`, `thuê trọ`, `1n1k`, `2n1k`, `studio`, `ccmn`...) và hạ điểm lưu mặc định xuống `4`.
- **Đọc chuẩn giá viết tắt & thêm địa danh Hà Nội:** Nhận diện tốt `2tr5`, `3tr5`, `4tr5`, `3tr rưỡi`, `3tr5 - 4tr5`, `<3tr/tháng`; bổ sung thêm nhiều tuyến phố/khu trọ Hà Nội (Chùa Láng, Đường Láng, Huỳnh Thúc Kháng, Trúc Khê, Nguyễn Chí Thanh, La Thành, Quan Hoa, Nguyễn Khang, Trung Kính, Mai Dịch, Đỗ Đức Dục, Phú Diễn, Tân Xuân, Triều Khúc...).

## Có gì mới ở v4.8
- **Tab "Link nhóm FB" trên Dashboard:** Dán danh sách link nhóm Facebook (cho Máy 1 và Máy 2), bấm **Lưu danh sách link** để lưu vĩnh viễn và tự động thêm sắp xếp *Bài viết mới nhất* (`?sorting_setting=CHRONOLOGICAL`).
- **Nút "Mở ngay các link Máy 1 bằng Edge"** trực tiếp trên Dashboard.
- **Bộ file chạy 1 chạm tự mở Edge với tài khoản phụ riêng:**
  - `RUN_1MAY.bat`: Chạy 1 máy (Bridge + mở Edge hồ sơ riêng + mở sẵn toàn bộ link nhóm đã lưu).
  - `RUN_HUB_MAY1.bat`: Chạy Máy 1 (Hub + mở Edge tài khoản phụ 1 + mở sẵn link nhóm Máy 1).
  - `RUN_MAY2.bat`: Chạy Máy 2 (tự kéo danh sách link Máy 2 từ Hub + mở Edge tài khoản phụ 2).

## Có gì mới ở v4.7
- **Nút Đẩy Google Sheets theo lần bấm:** Bấm nút **Đẩy Google Sheets** trên thanh tiêu đề Dashboard (hoặc trong tab Cài đặt) để đẩy toàn bộ khách mới chưa đẩy lên bảng tính Google Sheets.
- **Tự gắn mốc thời gian từng lần đẩy:** Cột đầu tiên (`Lần đẩy`) tự động ghi đúng `ngày/tháng/năm - giờ:phút` (`dd/mm/yyyy - HH:MM`) của lần bấm đẩy đó để dễ lọc theo đợt.
- **Chống trùng & giữ số 0 đầu SĐT:** Tự bỏ qua các khách đã có ID trên Sheet và giữ nguyên định dạng văn bản cho số điện thoại.
- **Kèm sẵn file `google_apps_script.txt`:** Chỉ cần copy dán vào Apps Script của file Google Sheets, triển khai Web App (Anyone) rồi dán link vào tab Cài đặt của PropHunter.

## Có gì mới ở v4.6
- **Nút Tạm dừng / Tiếp tục quét ngay trên Dashboard:** Bấm một lần để tạm dừng hoặc chạy lại đồng loạt toàn bộ tab mạng xã hội (kể cả khi dùng 2 máy đổ về 1 Hub).
- **Không mất dữ liệu khi tạm dừng:** Toàn bộ khách, ghi chú, kho hàng vẫn lưu an toàn trong `prophunter.db`.
- **Tự tắt cảnh báo Telegram giả:** Khi hệ thống đang ở trạng thái tạm dừng, Bridge và Hub sẽ không gửi cảnh báo mất kết nối Extension/máy trạm.

## Có gì mới ở v4.5
- **Không sót bài dài:** Extension tự bấm "Xem thêm" và chờ tải đủ nội dung rồi mới quét (tránh cắt mất SĐT/tài chính ở cuối bài).
- **Quét thêm Facebook Search:** Hỗ trợ quét trang tìm kiếm `facebook.com/search/posts/*` (lọc theo Bài viết gần đây).
- **Chống tràn RAM khi treo 20/7:** Tự tải lại tab sớm khi số bài quét trên trang đạt 150 bài.
- **Nhận diện khu vực & tài chính thông minh hơn:** Bổ sung hơn 45 địa danh/phường/khu đô thị Hà Nội (Smart City, Tây Mỗ, Văn Quán, Xa La, Royal City, Times City...) và bắt tiếng lóng tài chính (`3t5`, `4 củ`, `dưới 5t`).
- **Báo căn khớp ngay trên Telegram:** Cảnh báo khách nét đính kèm luôn Top 2 căn "Còn hàng" khớp nhất trong kho.
- **Bộ lọc nhanh "Có SĐT"** ngay trên Dashboard.
- **Cảnh báo mất kết nối Extension (Heartbeat)** và chạy nền ổn định hơn với `waitress`.
- **Chế độ Trung tâm (Hub) cho nhiều máy (`hub_server.py` + `start_hub.bat`):** Gộp dữ liệu từ 2 hoặc nhiều máy về 1 kho duy nhất, có xác thực `API_KEY` và giám sát từng máy trạm tại `/api/workers`.

### Cách chạy chế độ 2 máy đổ dữ liệu về 1 Hub
1. Trên **máy Trung tâm**: chạy `start_hub.bat` (thay vì `start_prophunter.bat`) và mở cổng 5050 trên Windows Firewall bằng lệnh (chạy cmd quyền Administrator):
   ```cmd
   netsh advfirewall firewall add rule name="PropHunter Hub 5050" dir=in action=allow protocol=TCP localport=5050 profile=private
   ```
2. Ghi lại địa chỉ IP hiển thị trên cửa sổ Hub (ví dụ `http://192.168.1.10:5050`).
3. Trên **Máy 1 & Máy 2**: mở `fb_scout_extension/background.js`, sửa `HUB_URL` sang IP của máy Trung tâm và đặt `WORKER_ID` lần lượt là `"May_1"`, `"May_2"`. Sau đó nạp lại (Reload) extension.
4. Kiểm tra trạng thái các máy tại `http://127.0.0.1:5050/api/workers`.

---


Công cụ gồm 3 phần chạy cùng nhau:

1. **Extension** (trong trình duyệt): quét bài đăng và bình luận trên Facebook, Threads, Instagram.
2. **Bridge** (`bridge_server.py`): nhận bài, lọc, chấm điểm, lưu vào cơ sở dữ liệu SQLite, gửi Telegram.
3. **Dashboard** (`http://127.0.0.1:5050`): nơi bạn xem khách, nhắn tin, ghi chú, quản lý kho hàng.


## 0. Nâng cấp lên v4.4 (nếu bạn đang dùng v4.2 hoặc v4.3)

1. Chạy `stop_prophunter.bat` để tắt Bridge.
2. **Giữ nguyên** file `prophunter.db` và thư mục `backups` (đó là toàn bộ khách và cài đặt của bạn).
3. Chép đè 4 file: `bridge_server.py`, `index.html`, `start_prophunter.bat`, `stop_prophunter.bat`.
4. Extension **không đổi**, không cần nạp lại.
5. Chạy `start_prophunter.bat`. Bridge tự thêm các cột mới vào cơ sở dữ liệu cũ, không mất dữ liệu.
6. Mở Cài đặt, kiểm tra hai khối **Tốc độ phản hồi** và **Bộ lọc tự học** (có từ v4.3), và mở tab mới **Nhu cầu thị trường** (có từ v4.4).

> Khách đã được liên hệ từ trước v4.3 không có mốc thời gian liên hệ nên sẽ không tính vào thống kê phản hồi. Riêng tab Nhu cầu thị trường dùng toàn bộ khách đã lưu, kể cả khách cũ, nên có số liệu ngay.

---

## 1. Cài đặt (làm một lần, khoảng 5 phút)

### Bước 1: Chuẩn bị Python
- Mở cmd gõ `python --version`. Nếu hiện số phiên bản (3.9 trở lên) thì bỏ qua bước này.
- Nếu chưa có: tải Python tại python.org/downloads, khi cài **nhớ tick “Add python.exe to PATH”**.

### Bước 2: Đặt thư mục
- Nếu còn thư mục `D:\PropHunter` của bản v4.1: đổi tên thành `D:\PropHunter_v41_cu` (dữ liệu cũ nằm trong `leads_queue.json`, v4.2 không đọc file này).
- Giải nén file zip, được thư mục `PropHunter`. Chép vào `D:\` để có:

```
D:\PropHunter\
    bridge_server.py
    index.html
    start_prophunter.bat
    stop_prophunter.bat
    HUONG_DAN.md
    fb_scout_extension\
        manifest.json
        background.js
        scanner.js
```

### Bước 3: Chạy lần đầu
- Nhấp đúp `start_prophunter.bat`. Lần đầu nó tự cài Flask (cần mạng), rồi mở trình duyệt tại `http://127.0.0.1:5050`.
- **Kiểm tra thành công:** góc trên trang hiện nhãn xanh **Bridge: Online**.
- v4.2 chỉ cần Flask, **không còn cần flask-cors**. Nếu bạn muốn cài tay: `pip install flask`.

> Luôn mở dashboard bằng địa chỉ `http://127.0.0.1:5050` (bat đã làm sẵn). Đừng mở file `index.html` trực tiếp từ ổ đĩa, vì bản này đã khóa chặt để chỉ trang do Bridge phục vụ mới được dùng.

### Bước 4: Nạp extension
1. Mở Chrome hoặc Edge, vào `chrome://extensions` (Edge: `edge://extensions`).
2. Bật **Developer mode** (góc trên bên phải).
3. Nếu còn extension PropHunter v4.1, bấm **Remove**.
4. Bấm **Load unpacked**, chọn thư mục `D:\PropHunter\fb_scout_extension`.
- **Kiểm tra thành công:** thẻ “PropHunter Scout v4.2” hiện ra, không có nút đỏ **Errors**.

> Mỗi lần bạn sửa file extension, bấm biểu tượng tải lại (vòng tròn) trên thẻ, rồi F5 các tab Facebook/Threads đang mở.

### Bước 5: Bật quét
Dùng **tài khoản phụ** (xem phần Lưu ý rủi ro ở cuối), mở sẵn các tab:
- **Facebook:** 3 đến 5 nhóm BĐS mục tiêu, sắp xếp **Bài viết mới / Hoạt động gần đây**.
- **Threads:** trang tìm kiếm (ví dụ “tìm nhà hà nội”, “thuê phòng”), chọn tab **Gần đây**.
- **Instagram:** hiệu quả thấp nhất. Instagram chỉ hiện chữ bài đăng khi mở từng bài hoặc feed, trang hashtag dạng lưới thường không có nội dung để đọc. Nên ưu tiên Facebook và Threads.

Extension tự cuộn và tự quét với nhịp ngẫu nhiên 12 đến 25 giây, tải lại trang mỗi 25 đến 40 phút. Khách hợp lệ sẽ hiện trên dashboard trong vài giây.

### Bước 6: Bật âm thanh (một lần mỗi lần mở trang)
Bấm nút **Bật âm thanh & thông báo** ở đầu dashboard. Trình duyệt bắt buộc phải có một cú bấm thì mới cho phát tiếng và đọc giọng nói. Bấm **Cho phép** khi trình duyệt hỏi quyền thông báo.

### Bước 7: Telegram (tùy chọn nhưng nên có)
1. Trên Telegram, chat với **@BotFather**, gõ `/newbot`, làm theo hướng dẫn, nhận **Bot Token**.
2. Chat với bot vừa tạo, bấm **Start**, gửi một tin bất kỳ.
3. Lấy **Chat ID** bằng cách chat với **@userinfobot** (nó trả về số ID của bạn).
4. Vào dashboard, tab **Cài đặt**, dán Token và Chat ID, bấm **Lưu cài đặt**, rồi **Gửi thử Telegram**.
5. Từ giờ, khách từ 8 điểm trở lên sẽ về điện thoại kèm nút **Trang cá nhân / Zalo / Bài gốc**, và hai nút **✅ Đã liên hệ / 🗑 Rác** bấm được ngay trên Telegram. Khi bấm, dashboard cập nhật theo trong vài giây.

### Bước 8: Tự chạy cùng Windows (tùy chọn)
Nhấn `Win + R`, gõ `shell:startup`, Enter, rồi dán một **Shortcut** của `start_prophunter.bat` vào thư mục đó.

### Tắt hệ thống
Nhấp đúp `stop_prophunter.bat` (hoặc đóng cửa sổ Python thu nhỏ trên thanh taskbar).

---

## 2. Dùng hằng ngày

**Cột trái:** danh sách khách. Lọc theo trạng thái, mua/thuê, nền tảng, điểm, hoặc gõ tìm tên/SĐT/nội dung. Thẻ viền vàng là khách đến hạn chăm lại.

**Cột giữa:** chi tiết khách đang chọn.
- Nút **Gọi** và **Zalo** xuất hiện khi khách để lại SĐT.
- **Căn khớp nhất** lấy từ kho hàng, chỉ gợi ý khi đúng khu vực và giá không lệch quá 30% ngân sách.
- **Kịch bản gợi ý** có 3 mẫu bình luận và 3 mẫu tin nhắn xoay vòng, bấm **Đổi mẫu** để lấy mẫu khác (tránh gửi cùng một câu cho nhiều người).
- **Ghi chú & lịch sử** ghi lại mọi lần liên hệ.

**Cột phải:** phím tắt, danh sách đến hạn chăm lại, nhật ký phiên.

| Phím | Việc |
|---|---|
| R | Đọc tóm tắt khách |
| C | Copy tin nhắn Zalo/Inbox |
| U | Copy link tài khoản + SĐT |
| Z | Mở Zalo của khách |
| D | Đánh dấu đã liên hệ, nhắc lại sau 24 giờ |
| L | Rác: loại và chặn tác giả (học ngược) |

(Phím tắt không hoạt động khi bạn đang gõ trong ô nhập.)

**Kho hàng:** thêm căn bán hoặc cho thuê. Khi lưu một căn mới, hệ thống báo ngay **những khách cũ đang khớp** để bạn chăm lại. Nút **Khách khớp** trên mỗi căn cho xem danh sách đó bất cứ lúc nào.

**Báo cáo:** số liệu 7 ngày (đã quét, qua sơ lọc, khách mới), phễu liên hệ → hẹn xem → chốt, nhóm nào ra nhiều khách thật, tốc độ phản hồi, khung giờ khách xuất hiện.

**Nhu cầu thị trường:** khách đang tìm gì (khu vực, tầm giá, số tầng), xu hướng tuần này so với tuần trước, và chỗ nào kho hàng của bạn còn thiếu. Xem mục 3c.

---

## 3. Có gì mới so với v4.1

**Sửa lỗi và an toàn**
- Dữ liệu lưu bằng **SQLite**, không còn hỏng file JSON khi nhiều bài đến cùng lúc, và **không còn mất khách** khi tải trang (khách nằm ở server, không phụ thuộc trình duyệt).
- Giao diện **chống XSS**: nội dung cào từ người lạ luôn được escape, link chỉ nhận `http/https`.
- Bridge **không còn mở CORS**: chỉ trang do Bridge phục vụ và extension mới gọi được. Các trang web khác bạn đang mở không đọc được dữ liệu hay Telegram Token. Token cũng không bao giờ được trả lại ra giao diện.
- Thống kê “đã quét” giờ đếm đúng số bài extension thực sự đã đọc.
- Nhắc follow-up tự cập nhật mỗi phút, có thông báo trình duyệt và tin Telegram khi đến hạn.
- Tự **sao lưu mỗi ngày** vào thư mục `backups` (giữ 14 bản), có nút **Sao lưu ngay**.

**Lọc khách chính xác hơn**
- Lọc **không dấu** (“can tim mua nha” cũng bắt được).
- Phân biệt **mua và thuê**.
- Đọc đúng **khoảng giá**: “6.5 - 7 tỷ”, “6 tỷ rưỡi”, “6ty5”, “800 triệu - 1 tỷ”, “5-7 triệu”.
- Cảnh báo **nghi môi giới** (cụm “cho khách”, “khách của mình”…) và trừ điểm.
- Trừ điểm bài cũ, cộng điểm bài mới đăng; bỏ bài cũ hơn 7 ngày.
- **Gộp khách trùng:** cùng một người (cùng link tài khoản hoặc SĐT) đăng ở nhóm khác thì ghi chú vào hồ sơ cũ, không tạo thêm khách mới.
- Tách đúng **bình luận** khỏi bài (v4.1 hay trộn nội dung bài và bình luận), lấy được link người dùng trong nhóm Facebook (dạng `/groups/.../user/...` mà v4.1 bỏ sót).

**Tính năng mới**
- Nút **Gọi** và **Zalo**, ghi chú theo khách, chọn thời gian nhắc lại.
- Ghép căn theo **khu vực + giá + số tầng**; ghép ngược từ căn mới sang khách cũ.
- Sửa **từ khóa lọc, quận, mẫu tin nhắn** ngay trên web (tab Cài đặt), không cần sửa code.
- Telegram có nút bấm, nhắc lịch chăm lại, báo cáo cuối ngày (mặc định 21h).
- **Xuất CSV** (mở được bằng Excel, đúng tiếng Việt).
- Danh sách tác giả đã chặn, có nút **Bỏ chặn**.


## 3b. Tính năng mới ở v4.3

### Đo tốc độ phản hồi
- Mỗi lần khách chuyển sang **Đã nhắn/gọi** (hoặc xa hơn) lần đầu, hệ thống ghi lại mốc thời gian. Từ đó tính được bạn liên hệ chậm hay nhanh bao nhiêu.
- Khách từ **8 điểm** chưa được liên hệ sau **15 phút** sẽ hiện nhãn đỏ "Quá hạn", nổi lên đầu danh sách, hiện số đếm ở đầu trang, và gửi một tin nhắc qua Telegram (kèm nút **Đã liên hệ**). Mỗi khách chỉ nhắc một lần, và không nhắc dồn các khách đã tồn quá 12 giờ.
- Chỉnh số phút và mức điểm ở **Cài đặt → Tốc độ phản hồi** (đặt 0 phút để tắt).
- Tab **Báo cáo** có khối "Tốc độ phản hồi": trung vị thời gian phản hồi (tính từ lúc hệ thống báo và từ lúc khách đăng nếu đọc được giờ đăng), tỷ lệ liên hệ trong 15 và 60 phút, thời gian phản hồi theo từng ngày, và bảng **tỷ lệ hẹn xem theo độ nhanh liên hệ**. Bảng cuối là phần đáng xem nhất: sau vài tuần bạn sẽ biết liên hệ trong 15 phút có thật sự ra nhiều lịch xem hơn liên hệ sau 3 giờ không, từ đó đặt mục tiêu thời gian cho đúng.
- File CSV xuất ra có thêm cột "Liên hệ sau (phút)".

### Bộ lọc tự học
- Mỗi lần bạn bấm **Đã nhắn/gọi, Đã hẹn xem, Đã chốt** thì đó là một ví dụ "khách đáng liên hệ" (hẹn xem và chốt có trọng số cao hơn). **Rác** và **Không hợp** là ví dụ "không đáng".
- Khi có **ít nhất 15 ví dụ mỗi loại**, hệ thống tự huấn luyện một mô hình nhỏ (Naive Bayes, chạy ngay trong Python, không gửi dữ liệu đi đâu) và tự thử độ chính xác bằng kiểm tra chéo. **Chỉ khi độ chính xác ước tính từ 65% trở lên** mô hình mới được áp dụng; nếu thấp hơn, nó giữ im lặng và cho bạn biết lý do.
- Khi áp dụng, mô hình cộng tối đa **+2 điểm** cho bài giống khách bạn từng chọn liên hệ, và trừ tối đa **-3 điểm** cho bài giống bài bạn từng loại. Mức trừ nặng hơn mức cộng một cách có chủ ý, vì mục tiêu chính là giảm rác. Điểm do mô hình thêm/bớt hiện rõ ở phần chi tiết từng khách.
- Mô hình mô tả những dấu hiệu nó đã học được (ví dụ "cho khách", "hợp tác"), để bạn kiểm tra xem nó học có hợp lý không. Nó tự học lại mỗi khi có thêm khoảng 10 ví dụ mới, hoặc bấm **Huấn luyện lại ngay**.
- **Bài bị mô hình loại sẽ không biến mất.** Chúng nằm trong danh sách "Bài bị tự loại gần đây" ở Cài đặt (tối đa 60 bài), có nút **Khôi phục** nếu bị loại nhầm. Bài khôi phục vào danh sách khách và sẽ được học từ thao tác của bạn trên nó.
- Tắt hẳn bằng ô "Tự cộng/trừ điểm…" trong Cài đặt nếu bạn không muốn dùng.

**Cách dùng cho hiệu quả:**
- Hãy **bấm trạng thái thật** cho mọi khách bạn xử lý, đặc biệt là **Rác** cho bài vô ích. Càng ít bỏ sót, mô hình học càng chuẩn.
- Giai đoạn đầu (dưới 15 ví dụ mỗi loại) hệ thống chưa tự học được, bộ lọc từ khóa vẫn là chính.
- Mô hình chỉ học được cái bạn đã thấy. Bài bị loại nhầm hiếm khi có nhãn, nên thỉnh thoảng (khoảng mỗi tuần) hãy lướt qua danh sách "bị tự loại" để bắt nhầm và khôi phục.
- Mô hình học theo cả **tên nhóm** nên nhóm nào bạn hay bấm Rác sẽ bị trừ điểm mạnh hơn. Đây là ý muốn, nhưng nếu một nhóm vừa đổi chất lượng, hãy cho mô hình thêm thời gian để học lại.

---

## 3c. Tab Nhu cầu thị trường (mới ở v4.4)

Tổng hợp nhu cầu của **tất cả khách đã lưu** (trừ khách bị đánh dấu Rác). Chọn khoảng **7, 30, 90 hoặc 180 ngày** ở đầu trang; mọi bảng đổi theo.

- **Tổng quan:** số khách, tỷ lệ mua/thuê, ngân sách trung vị và khoảng phổ biến (nửa số khách nằm trong khoảng này) cho mua và thuê riêng, và biểu đồ khách mới theo ngày (kỳ 7 ngày) hoặc theo tuần (các kỳ còn lại).
- **Đang tăng / đang giảm so với tuần trước:** các khu vực, tầm giá, số tầng thay đổi nhiều nhất giữa **7 ngày gần nhất** và **7 ngày liền trước đó**.
- **Bốn bảng xu hướng:** khu vực, tầm giá mua (mặc định dưới 3 / 3–5 / 5–7 / 7–10 / trên 10 tỷ), tầm giá thuê (mặc định dưới 5 / 5–10 / 10–20 / trên 20 triệu mỗi tháng), số tầng. Các mốc giá tự chỉnh được ở **Cài đặt → Khoảng giá**. Mỗi dòng có tổng trong kỳ, tuần này, tuần trước, mức thay đổi, nhãn xu hướng và biểu đồ nhỏ theo thời gian. Với kỳ 180 ngày bạn sẽ thấy diễn biến 26 tuần của từng khu vực.
- **Bản đồ nhiệt khu vực × tầm giá** (chuyển qua lại giữa Mua và Thuê): ô càng đậm càng nhiều khách.
- **Đối chiếu với kho hàng:** nhóm nhu cầu có từ 2 khách đang chăm sóc trở lên mà kho **chưa có hàng** hoặc **thiếu hàng** (số khách từ 3 lần số căn trở lên). Mặc định bảng chỉ hiện nhóm **chưa có căn “Còn hàng” khớp** để bạn biết nên đi tìm hàng loại nào; bỏ chọn ô lọc phía trên bảng để xem cả nhóm thiếu hàng và đủ hàng. Nhấn tên khách để mở hồ sơ và liên hệ ngay. Phía dưới liệt kê các căn trong kho chưa có khách quan tâm trong kỳ.

**Chỉnh khoảng giá:** vào **Cài đặt → Khoảng giá**, nhập các mốc cách nhau bằng dấu cách hoặc dấu phẩy, tăng dần (mua tính bằng tỷ, thuê tính bằng triệu/tháng; số lẻ dùng dấu chấm, ví dụ `2.5`). Ví dụ nhập `2, 4, 6` cho mua sẽ cho các khoảng: dưới 2 tỷ, 2–4 tỷ, 4–6 tỷ, trên 6 tỷ. Bấm **Lưu cài đặt**. Khách cũ được xếp lại theo mốc mới, không mất dữ liệu.

**Cách đọc nhãn xu hướng:** chỉ ghi *Tăng*, *Giảm* hoặc *Mới nổi* khi có ít nhất 3 khách ở một trong hai tuần và chênh ít nhất 2 khách (tăng hoặc giảm từ 25% trở lên). Ít hơn thì ghi *Ít dữ liệu* hoặc *Ổn định*, để tránh kết luận từ vài khách lẻ.

**Lưu ý khi đọc số liệu:**
- Chỉ khoảng một phần khách nêu rõ khu vực hoặc ngân sách. Trang luôn ghi số khách có nêu để bạn không đọc nhầm tỷ lệ.
- Khách nêu nhiều khu vực được tính vào từng khu vực, nên tổng các khu vực có thể lớn hơn số khách.
- Khách chưa rõ mua hay thuê mà có ngân sách từ 300 triệu trở lên được xếp vào mua, dưới đó xếp vào thuê.
- Hệ thống cần ít nhất **14 ngày** dữ liệu thì phép so sánh tuần này với tuần trước mới đáng tin; trang sẽ cảnh báo khi dữ liệu còn mỏng. Kỳ 90 và 180 ngày chỉ đầy đủ sau chừng đó thời gian sử dụng.
- Số liệu phản ánh **khách trong các nhóm bạn đang quét**, chưa phải toàn thị trường. Thêm hoặc bớt nhóm quét sẽ làm số liệu dao động.
- Để chống nhiễu, hãy **bấm Rác** cho bài không phải khách thật; bài đã Rác không được tính.

---

## 4. Chỉnh để ra nhiều khách thật hơn

- **Quá nhiều rác?** Vào Cài đặt, tăng “Điểm tối thiểu để lưu” lên 6, và thêm từ khóa rác vào danh sách loại trừ. Mỗi lần bấm **L (Rác)** là một tác giả bị chặn vĩnh viễn.
- **Bị sót khách?** Giảm điểm tối thiểu xuống 4, hoặc thêm cách nói của dân địa phương vào “Từ khóa ý định”.
- **Nhiều môi giới giả làm khách?** Thêm cụm họ hay dùng vào “Cụm từ nghi môi giới”.
- **Sau 1 đến 2 tuần**, xem tab Báo cáo: nhóm nào nhiều khách mà không ai hẹn xem thì bỏ, thay bằng nhóm khác.
- Khi nhập kho hàng, điền đủ **quận, giá, số tầng**, vì việc ghép căn dựa vào ba thông tin này.

---

## 5. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Nhãn **Bridge: Offline** | Chạy lại `start_prophunter.bat`. Kiểm tra cửa sổ Python thu nhỏ có báo lỗi không. |
| `start_prophunter.bat` báo chưa cài Python | Cài Python và tick “Add python.exe to PATH”, mở lại cmd. |
| Cổng 5050 đang bị chiếm | Đóng bản cũ bằng `stop_prophunter.bat` rồi chạy lại. Hoặc đổi `PORT` ở đầu `bridge_server.py` **và** `host_permissions` / `BRIDGE_BATCH` trong extension. |
| Không có khách nào hiện | Mở một tab nhóm Facebook, F5, chờ 30 giây. Bấm F12, tab Console xem lỗi đỏ của extension. Bài phải chứa ý định mua/thuê thì mới qua sơ lọc. |
| Facebook đổi giao diện nên không lấy được tên/link | Báo lại để chỉnh selector trong `scanner.js`. Facebook đổi cấu trúc trang khá thường xuyên. |
| Không nghe tiếng | Bấm **Bật âm thanh & thông báo**; kiểm tra chế độ “Tập trung sâu” đang TẮT; Windows cần có giọng đọc tiếng Việt (Cài đặt → Thời gian & ngôn ngữ → Giọng nói). |
| Telegram không nhận | Đã bấm **Start** với bot chưa? Dùng **Gửi thử Telegram** để xem lỗi. Máy cần có mạng. |
| Mô hình tự học báo "chưa áp dụng" | Bình thường lúc đầu. Cần 15 khách đáng liên hệ và 15 khách rác/không hợp, và độ chính xác ước tính từ 65%. Cứ xử lý khách và bấm trạng thái đều đặn. |
| Thấy khách tốt bị loại nhầm | Vào Cài đặt → Bộ lọc tự học → **Khôi phục**. Nếu hay xảy ra, tắt ô "Tự cộng/trừ điểm…" và báo lại để chỉnh. |
| Muốn xóa sạch làm lại | Tắt Bridge, xóa file `prophunter.db` (và `prophunter.db-wal`, `-shm` nếu có). |

---

## 6. Lưu ý rủi ro (nên đọc)

- **Tài khoản bị khóa:** Facebook và Instagram cấm tự động hóa, và hành vi tự cuộn, tự bấm “Xem thêm”, tự tải lại có thể bị phát hiện. Bản này đã làm chậm và ngẫu nhiên hóa nhịp quét, giới hạn số lần bấm, nhưng **không thể loại bỏ rủi ro**. Chỉ dùng tài khoản phụ, không dùng tài khoản chính hay tài khoản quảng cáo, đừng mở quá nhiều nhóm cùng lúc.
- **Gửi tin hàng loạt:** đừng gửi cùng một mẫu cho nhiều người liên tiếp; dùng nút **Đổi mẫu**, và nhắn thủ công từng người.
- **Dữ liệu cá nhân:** SĐT và link trang cá nhân là dữ liệu cá nhân. Chỉ dùng để liên hệ tư vấn đúng nhu cầu người đó đã đăng, không chia sẻ lại hay bán lại (Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân).
- **Giữ kín** file `prophunter.db` và thư mục `backups` (chứa dữ liệu khách và Telegram Token).
