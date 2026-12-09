# -*- coding: utf-8 -*-
"""3-Tier Comil Brand Enrichment Overlay for Remaining Unproduced Videos (CS-022..CS-100).

Guarantees CS-001..CS-021 remain 100% frozen & untouched (zero ID drift!), while upgrading
CS-022..CS-100 into a high-converting, platform-safe 3-Tier Funnel:
  - Tier 1 (30/79 = ~38%): Dedicated Comil Product Spotlights (20 existing + 10 new flagship Q&As)
  - Tier 2 (34/79 = ~43%): Knowledge videos + slim 1-line 'Gợi ý Comil' strip revealed gently on Màn 2
  - Tier 3 (15/79 = ~19%): Pure TOFU authority/safety videos (subtle bottom corner lockup only)
"""
from __future__ import annotations

import re
from typing import Any


# 10 NEW Flagship "Chuyên Giới Thiệu Comil" Spotlights placed strictly on 4k+2 slots
# (CS-022, 030, 034, 042, 046, 058, 066, 078, 086, 094) -> ZERO consecutive full Comil spotlights!
COMIL_SPOTLIGHT_OVERRIDES: dict[str, dict[str, Any]] = {
    "CS-022": {
        "slug": "comil-la-gi-bo-doi-simethicone-va-men-s-boulardii",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Tìm Hiểu Comil",
        "cover_l2": "HỖ TRỢ GÌ CHO BÉ?",
        "cover_l3": "BỘ ĐÔI TÁC ĐỘNG KÉP",
        "q1_audio": "Chị ơi, thấy nhiều mẹ nhắc đến Comil cho bé hay ọc sữa đầy hơi, sản phẩm này có thành phần gì nổi bật ạ?",
        "s1_comment_meta": "Mẹ tìm hiểu Comil",
        "s1_comment_text": "Comil có thành phần gì mà hỗ trợ giảm ọc sữa, đầy hơi ạ?",
        "s1_answers": [
            ["Simethicone ", "phá bọt khí vật lý", " giảm căng bụng", "cyan"],
            ["Men S. boulardii ", "cân bằng đường ruột", " êm dịu", "mint"],
            ["Hỗ trợ giảm ", "nôn trớ, đầy hơi & khóc dạ đề", "", "pink"],
        ],
        "s2_comment_meta": "Bộ đôi chuẩn khoa học",
        "s2_comment_text": "Dùng Comil cho bé từ mấy tháng tuổi là phù hợp ạ?",
        "s2_answers": [
            ["1. Dùng được cho bé ", "từ 0 tháng tuổi", " sơ sinh", "mint"],
            ["2. Xử lý ", "phần khí tích trong bụng", " dịu nhẹ", "cyan"],
            ["3. Kết hợp ", "vỗ ợ hơi chuẩn", " để bé êm bụng", "amber"],
        ],
        "s1_photo_prompt": "Candid 35mm warm daylight photograph of a gentle young Vietnamese mother comforting her serene newborn baby against her shoulder beside a bright linen curtain, clean uncluttered cream wall in upper 40 percent of frame, authentic family photography",
        "s2_photo_prompt": "",
        "title_hashtag": "Comil là gì? Bộ đôi Simethicone và S. boulardii cho bé #comil #nontro #dayhoi #shorts",
        "fb_reels_caption": "TÌM HIỂU COMIL: BỘ ĐÔI TÁC ĐỘNG KÉP HỖ TRỢ GIẢM NÔN TRỚ, ĐẦY HƠI & KHÓC DẠ ĐỀ! 👶💧\n\n💬 Rất nhiều mẹ bỉm thấy các mẹ trong hội nhóm nhắc đến sản phẩm Comil khi con hay ọc sữa, chướng bụng nhưng vẫn băn khoăn bên trong có những thành phần gì.\n\n✨ Comil kết hợp 2 thành phần rõ ràng: Simethicone hoạt động theo cơ chế vật lý giúp phá vỡ các bọt khí căng tích trong dạ dày bé, đi kèm men vi sinh Saccharomyces boulardii hỗ trợ cân bằng hệ vi sinh đường ruột.\n\n🌿 Nhờ cơ chế dịu nhẹ, Comil dùng được cho bé từ 0 tháng tuổi, giúp hỗ trợ giảm nôn trớ, đầy hơi và khóc dạ đề (hiệu quả tùy cơ địa từng bé). Mẹ kết hợp vỗ ợ hơi kỹ để bụng con thật êm nhé.\n\n#comil #nontro #ocsua #dayhoi #khocdadie #mevabe #reels",
        "rich_answers": [
            {"tag": "2 thành phần chính:", "text": "Comil kết hợp Simethicone giúp phá bọt khí vật lý làm xẹp hơi căng dạ dày và men vi sinh S. boulardii hỗ trợ cân bằng hệ vi sinh đường ruột bé.", "hi": "Simethicone giúp phá bọt khí vật lý", "color": "cyan"},
            {"tag": "Hỗ trợ toàn diện:", "text": "Giải pháp dịu nhẹ dùng được cho bé từ 0 tháng tuổi, hỗ trợ giảm nôn trớ, đầy hơi và khóc dạ đề, giúp con bú ngoan và ngủ sâu giấc hơn mẹ nhé.", "hi": "giảm nôn trớ, đầy hơi và khóc dạ đề", "color": "pink"},
        ],
    },
    "CS-030": {
        "slug": "tre-so-sinh-tu-0-thang-tuoi-dung-comil-co-an-toan-khong",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Bé Từ 0 Tháng",
        "cover_l2": "DÙNG COMIL ĐƯỢC KHÔNG?",
        "cover_l3": "MẸ XEM CƠ CHẾ NGAY",
        "q1_audio": "Bé nhà em mới đầy tháng mà bụng hay căng hơi ọc sữa, nhỏ Comil sớm như vậy có dịu nhẹ không chị ơi?",
        "s1_comment_meta": "Mẹ bé sơ sinh hỏi",
        "s1_comment_text": "Trẻ sơ sinh từ 0 tháng tuổi dùng Comil có an toàn không ạ?",
        "s1_answers": [
            ["Simethicone ", "không hấp thu vào cơ thể", " bé", "mint"],
            ["Chỉ tác động ", "vật lý phá bọt khí", " tại dạ dày", "cyan"],
            ["Dùng được cho bé ", "từ 0 tháng tuổi", " theo liều chuẩn", "pink"],
        ],
        "s2_comment_meta": "An tâm cho bé nhỏ",
        "s2_comment_text": "Dùng Comil cho bé sơ sinh mẹ cần chú ý gì ạ?",
        "s2_answers": [
            ["1. Dùng đúng ", "liều lượng hướng dẫn", " trên vỏ hộp", "mint"],
            ["2. Không pha vào ", "bình sữa nóng", " làm giảm men", "amber"],
            ["3. Kết hợp ", "xử lý khí tích bụng", " sau mỗi cữ", "cyan"],
        ],
        "s1_photo_prompt": "Candid 35mm soft daylight close-up of a serene Vietnamese newborn baby sleeping peacefully in a bright white nursery crib with gentle sunlight, clean uncluttered cream wall occupying upper 40 percent of frame, authentic 35mm film grain",
        "s2_photo_prompt": "",
        "title_hashtag": "Trẻ sơ sinh từ 0 tháng tuổi dùng Comil có an toàn không? #comil #tresosinh #ocsua #shorts",
        "fb_reels_caption": "TRẺ SƠ SINH TỪ 0 THÁNG TUỔI DÙNG COMIL CÓ DỊU NHẸ, AN TOÀN KHÔNG? 👶✨\n\n💬 Với bé mới vài tuần tuổi, mẹ nào cũng cực kỳ cẩn trọng trước khi cho con dùng bất kỳ sản phẩm hỗ trợ tiêu hóa nào.\n\n💡 Điểm giúp mẹ yên tâm ở Comil là thành phần Simethicone có bản chất trơ, không hấp thu vào cơ thể mà chỉ hoạt động theo cơ chế vật lý giúp phá vỡ bọt khí ngay trong dạ dày, rồi đào thải tự nhiên ra ngoài. Kết hợp thêm men S. boulardii hỗ trợ êm dịu đường ruột non nớt.\n\n🌿 Comil phù hợp dùng cho bé từ 0 tháng tuổi theo đúng liều hướng dẫn, kết hợp chia nhỏ cữ bú và vỗ ợ kỹ để giảm đầy hơi, nôn trớ mẹ nhé.\n\n#comil #tresosinh #dayhoi #ocsua #mevabe #reels",
        "rich_answers": [
            {"tag": "Cơ chế dịu nhẹ:", "text": "Thành phần Simethicone có bản chất trơ, không hấp thu vào cơ thể mà chỉ tác động vật lý làm vỡ bọt khí ngay trong dạ dày rồi đào thải tự nhiên.", "hi": "không hấp thu vào cơ thể", "color": "mint"},
            {"tag": "Lưu ý cho bé nhỏ:", "text": "Sản phẩm Comil dùng được cho trẻ sơ sinh từ 0 tháng tuổi; mẹ nhỏ đúng liều lượng hướng dẫn, lắc đều trước khi dùng và kết hợp vỗ ợ kỹ cho con nhé.", "hi": "trẻ sơ sinh từ 0 tháng tuổi", "color": "pink"},
        ],
    },
    "CS-034": {
        "slug": "comil-khac-gi-men-vi-sinh-thong-thuong-cho-be-oc-sua",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Comil Khác Gì",
        "cover_l2": "MEN VI SINH THƯỜNG?",
        "cover_l3": "HIỂU ĐÚNG ĐỂ CHỌN",
        "q1_audio": "Các mẹ ơi, bé nhà em đang uống men vi sinh rồi mà vẫn hay đầy hơi ọc sữa, thế Comil có điểm gì khác ạ?",
        "s1_comment_meta": "So sánh nhẹ nhàng",
        "s1_comment_text": "Comil khác gì với men vi sinh đơn thuần khi bé hay ọc sữa?",
        "s1_answers": [
            ["Men đơn thuần chỉ ", "bổ sung lợi khuẩn", " chậm hơn", "amber"],
            ["Comil có thêm ", "Simethicone phá bọt khí", " vật lý", "cyan"],
            ["Vừa giảm ", "áp lực khí dạ dày", " vừa cân bằng ruột", "pink"],
        ],
        "s2_comment_meta": "Chọn đúng nhu cầu bé",
        "s2_comment_text": "Khi nào mẹ nên ưu tiên giải pháp tác động kép như Comil?",
        "s2_answers": [
            ["1. Bé hay ", "căng bụng, ọc sữa", " nhiều lần/ngày", "pink"],
            ["2. Bé ", "khóc dạ đề", " co chân vào chiều tối", "amber"],
            ["3. Cần vừa ", "xử lý khí tích", " vừa êm đường ruột", "mint"],
        ],
        "s1_photo_prompt": "Candid 35mm bright natural daylight photograph of an attentive young Vietnamese mother holding her awake 2-month-old baby upright near a sunny living room window, uncluttered soft beige wall in upper 40 percent of frame, authentic texture",
        "s2_photo_prompt": "",
        "title_hashtag": "Comil khác gì men vi sinh thường khi bé hay ọc sữa đầy hơi? #comil #menvisinh #ocsua #shorts",
        "fb_reels_caption": "COMIL KHÁC GÌ MEN VI SINH THÔNG THƯỜNG KHI BÉ HAY ĐẦY HƠI, ỌC SỮA? 🍼💡\n\n💬 Nhiều mẹ chia sẻ đã bổ sung men vi sinh đều đặn nhưng bé vẫn căng bụng, vặn mình và trớ sữa ngay sau bú.\n\n✨ Khác với các loại men chỉ tập trung bổ sung lợi khuẩn cần thời gian dài, điểm khác biệt của Comil là kết hợp cơ chế vật lý của Simethicone giúp phá vỡ bọt khí, giảm áp lực dạ dày nhanh hơn, đồng thời bổ sung men vi sinh Saccharomyces boulardii củng cố đường ruột.\n\n🌿 Với bé hay đầy hơi, nôn trớ hoặc khóc dạ đề, giải pháp tác động kép từ gốc giúp xử lý phần khí tích trong bụng hiệu quả và êm dịu hơn mẹ nhé.\n\n#comil #menvisinh #ocsua #dayhoi #chamsocbesosinh #reels",
        "rich_answers": [
            {"tag": "Điểm khác biệt:", "text": "Khác với men đơn thuần chỉ bổ sung lợi khuẩn cần nhiều thời gian, Comil kết hợp thêm Simethicone giúp phá bọt khí vật lý, giảm áp lực dạ dày nhanh hơn.", "hi": "Simethicone giúp phá bọt khí vật lý", "color": "cyan"},
            {"tag": "Lợi thế tác động kép:", "text": "Vừa trực tiếp xử lý phần khí tích gây ọc sữa và khóc dạ đề, vừa có men S. boulardii hỗ trợ cân bằng tiêu hóa bền vững (hiệu quả tùy cơ địa bé).", "hi": "xử lý phần khí tích gây ọc sữa", "color": "pink"},
        ],
    },
    "CS-042": {
        "slug": "cach-pha-goi-bot-men-vao-lo-comil-dung-chuan",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Cách Pha Comil",
        "cover_l2": "LẦN ĐẦU MỞ HỘP!",
        "cover_l3": "GIỮ TRỌN MEN SỐNG",
        "q1_audio": "Chị ơi, mở hộp Comil ra thấy có riêng một gói bột men với chai dung dịch, mình pha sao cho chuẩn ạ?",
        "s1_comment_meta": "Hướng dẫn dùng Comil",
        "s1_comment_text": "Cách pha gói bột men vào chai Comil chuẩn nhất là sao ạ?",
        "s1_answers": [
            ["Cắt gói bột men ", "đổ hết vào chai", " dung dịch", "cyan"],
            ["Đóng nắp lắc đều ", "nhẹ tay cho tan", " trước mỗi lần", "mint"],
            ["Giúp men ", "S. boulardii luôn tươi", " đúng chuẩn", "pink"],
        ],
        "s2_comment_meta": "Mẹo bảo quản chuẩn",
        "s2_comment_text": "Pha xong chai Comil dùng trong bao lâu và giữ sao ạ?",
        "s2_answers": [
            ["1. Đóng kín nắp, ", "tránh ánh nắng", " trực tiếp", "amber"],
            ["2. Luôn ", "lắc kỹ chai", " trước mỗi lần nhỏ", "mint"],
            ["3. Dùng gọn trong ", "thời hạn sau mở nắp", " ghi vỏ hộp", "cyan"],
        ],
        "s1_photo_prompt": "Candid 35mm bright daylight close-up of a young Vietnamese mother gently holding her calm newborn baby on a clean cotton bed with bright minimal pale nursery wall filling upper 40 percent of frame, warm natural sunlight",
        "s2_photo_prompt": "",
        "title_hashtag": "Cách pha gói bột men vào lọ Comil lần đầu đúng chuẩn #comil #huongdansudung #mevabe #shorts",
        "fb_reels_caption": "HƯỚNG DẪN PHA GÓI BỘT MEN VÀO CHAI COMIL LẦN ĐẦU ĐÚNG CHUẨN! 💧✨\n\n💬 Lần đầu mở hộp sản phẩm Comil, nhiều mẹ hơi bất ngờ vì thấy gói bột men Saccharomyces boulardii tách riêng bên ngoài chai dung dịch Simethicone.\n\n💡 Cách làm rất đơn giản: mẹ mở nắp chai, cắt sạch miệng gói bột men đổ toàn bộ vào trong chai, vặn kín nắp và lắc đều tay cho hỗn hợp hòa quyện hoàn toàn. Trước mỗi lần cho bé uống, mẹ chỉ cần lắc đều lại chai là dùng được ngay.\n\n🌿 Thiết kế tách gói giúp lợi khuẩn luôn giữ trọn độ tươi đến đúng ngày mẹ mở dùng. Nhớ bảo quản nơi khô thoáng mát theo hướng dẫn trên bao bì mẹ nhé.\n\n#comil #cachphacomil #menvisinh #nontro #dayhoi #mevabe #reels",
        "rich_answers": [
            {"tag": "3 bước kích hoạt:", "text": "Mở nắp chai Comil, cắt gói bột men S. boulardii đổ toàn bộ vào chai dung dịch, vặn kín nắp rồi lắc đều tay để bột hòa quyện hoàn toàn trước khi dùng.", "hi": "đổ toàn bộ vào chai dung dịch", "color": "cyan"},
            {"tag": "Lưu ý mỗi lần dùng:", "text": "Trước mỗi cữ nhỏ cho bé, mẹ luôn lắc đều chai để Simethicone và men phân tán đồng đều, đậy kín nắp sau dùng và bảo quản nơi thoáng mát nhé.", "hi": "luôn lắc đều chai", "color": "mint"},
        ],
    },
    "CS-046": {
        "slug": "cho-be-uong-comil-truc-tiep-hay-ra-thia-dung-chuan",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Nhỏ Comil Sao Chuẩn?",
        "cover_l2": "TRỰC TIẾP HAY THÌA?",
        "cover_l3": "TRÁNH 1 LỖI HAY GẶP",
        "q1_audio": "Các mẹ hay cho bé uống Comil bằng cách nhỏ trực tiếp vào miệng hay nhỏ ra thìa thế ạ, làm sao đỡ bị trớ?",
        "s1_comment_meta": "Mẹo cho bé uống dễ",
        "s1_comment_text": "Nên nhỏ Comil trực tiếp vào miệng hay nhỏ ra thìa cho bé?",
        "s1_answers": [
            ["Nhỏ ra thìa sạch ", "hoặc từ từ bên khóe má", " bé", "mint"],
            ["Tránh bơm thẳng ", "vào giữa họng", " làm bé dễ ọe", "amber"],
            ["Không pha vào ", "bình sữa nóng", " kẻo hại men sống", "pink"],
        ],
        "s2_comment_meta": "Giữ trọn hiệu quả",
        "s2_comment_text": "Vì sao không nên trộn Comil vào bình sữa ấm nóng?",
        "s2_answers": [
            ["1. Nhiệt sữa ấm ", "giảm hoạt lực men", " S. boulardii", "pink"],
            ["2. Bé bú không hết ", "sẽ bị thiếu liều", " Comil", "amber"],
            ["3. Cho uống riêng ", "bằng thìa nhỏ", " là chuẩn nhất", "mint"],
        ],
        "s1_photo_prompt": "Candid 35mm warm sunlit photograph of a gentle Vietnamese mother cradling her relaxed newborn baby on a bright neutral nursery sofa, uncluttered white cream wall occupying upper 40 percent of vertical frame, authentic film tones",
        "s2_photo_prompt": "",
        "title_hashtag": "Cho bé uống Comil nhỏ trực tiếp hay ra thìa chuẩn nhất? #comil #cachdungcomil #mevabe #shorts",
        "fb_reels_caption": "CHO BÉ UỐNG COMIL: NHỎ TRỰC TIẾP HAY RA THÌA ĐỂ CON KHÔNG BỊ ỌE? 🥄💧\n\n💬 Để bé hợp tác vui vẻ mỗi lần uống Comil, cách thao tác của mẹ đóng vai trò cực kỳ quan trọng.\n\n✨ Mẹ có thể nhỏ đúng liều Comil ra thìa silicon mềm sạch hoặc nhỏ chậm từng chút vào phía trong khóe má của bé, tránh xịt thẳng vào giữa cổ họng làm bé giật mình dễ ọe. Đặc biệt, tuyệt đối không pha hay nhỏ Comil vào bình sữa nóng vì nhiệt độ có thể làm giảm hoạt lực của men vi sinh S. boulardii và khiến bé thiếu liều nếu bú không hết.\n\n🌿 Mẹ nhớ vệ sinh sạch dụng cụ sau mỗi lần dùng và kiên trì kết hợp vỗ ợ hơi cho bé nhé.\n\n#comil #cachdungcomil #ocsua #dayhoi #chamsocbesosinh #reels",
        "rich_answers": [
            {"tag": "Cách cho uống êm:", "text": "Mẹ nên nhỏ đúng liều Comil ra thìa mềm sạch hoặc nhỏ chậm vào phía trong khóe má bé, tránh bơm thẳng giữa họng khiến con giật mình dễ ọe.", "hi": "nhỏ ra thìa mềm sạch hoặc khóe má", "color": "mint"},
            {"tag": "Lỗi cần tránh:", "text": "Tuyệt đối không pha Comil vào bình sữa nóng vì nhiệt độ dễ ảnh hưởng đến hoạt lực men S. boulardii và làm bé uống thiếu liều nếu bỏ dở bình nhé.", "hi": "không pha Comil vào bình sữa nóng", "color": "pink"},
        ],
    },
    "CS-058": {
        "slug": "be-khoc-da-de-buoi-toi-dung-comil-gio-nao-em-giac",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Bé Khóc Dạ Đề Tối",
        "cover_l2": "UỐNG COMIL LÚC NÀO?",
        "cover_l3": "BỤNG ÊM NGỦ SÂU GIẤC",
        "q1_audio": "Bé nhà em cứ tầm chiều tối là căng bụng khóc dạ đề, mẹ nên cho dùng Comil khung giờ nào để con êm giấc ạ?",
        "s1_comment_meta": "Mẹ có con khóc đêm",
        "s1_comment_text": "Bé hay khóc dạ đề buổi tối nên dùng Comil vào giờ nào ạ?",
        "s1_answers": [
            ["Khí tích cả ngày ", "dồn căng nhất lúc chiều tối", "", "pink"],
            ["Cho bé dùng Comil ", "đều các cữ ngày & trước ngủ", "", "cyan"],
            ["Hỗ trợ xẹp bọt khí, ", "giảm quấy khóc dạ đề", " êm dịu", "mint"],
        ],
        "s2_comment_meta": "Combo ngủ ngon cho bé",
        "s2_comment_text": "Ngoài Comil mẹ kết hợp thêm gì cho giấc tối của bé?",
        "s2_answers": [
            ["1. Massage bụng ấm ", "trước cữ bú tối", " nhẹ nhàng", "mint"],
            ["2. Vỗ ợ hơi kỹ ", "xử lý khí tích trong bụng", "", "cyan"],
            ["3. Tạo phòng ", "ánh sáng dịu êm", " cho con dễ ngủ", "amber"],
        ],
        "s1_photo_prompt": "Candid 35mm warm indoor evening photograph of a gentle Vietnamese mother gently cradling her sleepy newborn baby in a soft lamp-lit nursery bedroom, clean warm neutral wall filling upper 40 percent of vertical frame, calm cozy tones",
        "s2_photo_prompt": "",
        "title_hashtag": "Bé khóc dạ đề buổi tối dùng Comil giờ nào cho êm giấc? #comil #khocdada #ngungon #shorts",
        "fb_reels_caption": "BÉ HAY KHÓC DẠ ĐỀ CHIỀU TỐI: NÊN CHO DÙNG COMIL VÀO KHUNG GIỜ NÀO? 🌙👶\n\n💬 Rất nhiều bé ban ngày ngoan ngoãn nhưng cứ tầm 5 giờ chiều đến tối muộn lại co chân, căng bụng và khóc gắt từng cơn.\n\n💡 Nguyên nhân phổ biến là phần bọt khí nuốt vào từ các cữ bú cả ngày dồn tích lại khiến dạ dày bé căng tức về chiều tối. Mẹ không cần đợi đến lúc con khóc dữ mới xử lý mà nên cho bé dùng Comil đều đặn theo đúng hướng dẫn vào các cữ bú, đặc biệt chú ý cữ chiều tối để Simethicone kịp hỗ trợ phá bọt khí.\n\n🌿 Kết hợp thêm massage bụng ấm, tập đạp xe nhẹ và vỗ ợ kỹ sẽ giúp bụng bé nhẹ tênh và dễ vào giấc đêm hơn mẹ nhé.\n\n#comil #khocdadie #dayhoi #ngungon #chamsocbesosinh #reels",
        "rich_answers": [
            {"tag": "Khung giờ hợp lý:", "text": "Bọt khí từ các cữ bú ban ngày thường dồn căng nhất vào chiều tối; mẹ nên cho bé dùng Comil đều đặn đúng liều, đặc biệt chú ý cữ chiều và trước giấc ngủ đêm.", "hi": "chú ý cữ chiều và trước giấc ngủ đêm", "color": "cyan"},
            {"tag": "Kết hợp êm giấc:", "text": "Simethicone hỗ trợ xử lý phần khí tích trong bụng kịp thời, mẹ kết hợp massage bụng ấm nhẹ và vỗ ợ kỹ để con giảm cơn khóc dạ đề, ngủ sâu hơn nhé.", "hi": "giảm cơn khóc dạ đề, ngủ sâu hơn", "color": "mint"},
        ],
    },
    "CS-066": {
        "slug": "dung-comil-nhieu-ngay-co-so-be-bi-phu-thuoc-khong",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Dùng Comil Dài Ngày",
        "cover_l2": "CÓ SỢ PHỤ THUỘC?",
        "cover_l3": "GIẢI ĐÁP KHOA HỌC",
        "q1_audio": "Chị ơi, em thấy bé dùng Comil êm bụng hẳn nhưng cứ lo dùng nhiều ngày có làm con bị phụ thuộc không ạ?",
        "s1_comment_meta": "Nỗi lo chung mẹ bỉm",
        "s1_comment_text": "Dùng Comil nhiều ngày có sợ đường ruột bé bị phụ thuộc không?",
        "s1_answers": [
            ["Simethicone chỉ ", "phá bọt khí vật lý", ", không hấp thu", "cyan"],
            ["Men S. boulardii giúp ", "đường ruột tự cân bằng", " khỏe", "mint"],
            ["Không gây phụ thuộc, ", "dịu nhẹ với bé sơ sinh", "", "pink"],
        ],
        "s2_comment_meta": "Mẹ dùng sao hợp lý?",
        "s2_comment_text": "Nên duy trì Comil thế nào để bé tiêu hóa ổn định?",
        "s2_answers": [
            ["1. Dùng đúng liều ", "giai đoạn bé hay đầy hơi", "", "mint"],
            ["2. Rèn kỹ ", "tư thế bú & vỗ ợ", " mỗi cữ", "cyan"],
            ["3. Ngưng nhẹ nhàng ", "khi bụng bé đã ổn hẳn", "", "amber"],
        ],
        "s1_photo_prompt": "Candid 35mm bright morning daylight photograph of a smiling young Vietnamese mother playing gently with her happy healthy baby's tiny feet on a clean white bed, uncluttered cream wall occupying upper 40 percent of frame",
        "s2_photo_prompt": "",
        "title_hashtag": "Dùng Comil nhiều ngày có sợ bé bị phụ thuộc không? #comil #dayhoi #ocsua #shorts",
        "fb_reels_caption": "DÙNG COMIL NHIỀU NGÀY CÓ SỢ BÉ BỊ PHỤ THUỘC KHÔNG? 💡👶\n\n💬 Khi thấy con đỡ đầy hơi và bớt ọc sữa rõ rệt, rất nhiều mẹ lại lo lắng liệu dùng sản phẩm Comil liên tục có làm hệ tiêu hóa của bé lười tự làm việc hay lệ thuộc không.\n\n✨ Mẹ hoàn toàn có thể an tâm: Simethicone hoạt động thuần túy theo cơ chế vật lý giúp làm vỡ các bóng khí bị kẹt trong dạ dày, hoàn toàn không hấp thu vào cơ thể. Trong khi đó, men vi sinh S. boulardii giúp hỗ trợ hệ lợi khuẩn đường ruột khỏe mạnh tự nhiên hơn chứ không thay thế chức năng tiêu hóa của bé.\n\n🌿 Mẹ cứ duy trì đúng liều lượng hướng dẫn trong giai đoạn bé hay đầy hơi, đồng thời kết hợp tư thế bú chuẩn và vỗ ợ kỹ nhé.\n\n#comil #dayhoi #nontro #menvisinh #mevabe #reels",
        "rich_answers": [
            {"tag": "Giải đáp an tâm:", "text": "Mẹ không cần lo phụ thuộc: Simethicone chỉ tác động vật lý làm vỡ bọt khí kẹt trong dạ dày rồi đào thải tự nhiên, hoàn toàn không hấp thu vào cơ thể bé.", "hi": "không cần lo phụ thuộc", "color": "mint"},
            {"tag": "Hỗ trợ tự nhiên:", "text": "Kết hợp men vi sinh S. boulardii giúp hệ tiêu hóa tự cân bằng vững vàng hơn; mẹ duy trì đúng liều giai đoạn con hay đầy hơi và kết hợp vỗ ợ kỹ mỗi cữ nhé.", "hi": "hệ tiêu hóa tự cân bằng vững vàng", "color": "cyan"},
        ],
    },
    "CS-078": {
        "slug": "be-bu-sua-cong-thuc-hay-sinh-bot-khi-chuan-bi-comil",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Bé Bú Sữa Công Thức",
        "cover_l2": "HAY ĐẦY HƠI ỌC SỮA?",
        "cover_l3": "MẸ XỬ LÝ TỪ BỌT KHÍ",
        "q1_audio": "Bé nhà em bú sữa công thức nên lúc lắc bình hay có bọt, con hay đầy hơi ọc sữa thì dùng Comil có hợp không ạ?",
        "s1_comment_meta": "Mẹ nuôi con sữa bình",
        "s1_comment_text": "Bé bú sữa công thức hay đầy hơi, ọc sữa dùng Comil hợp không?",
        "s1_answers": [
            ["Lắc bình dễ tạo ", "nhiều bọt khí li ti", " trong sữa", "amber"],
            ["Bọt khí tích bụng ", "đẩy sữa trào ngược", " khó chịu", "pink"],
            ["Comil hỗ trợ ", "phá bọt khí & êm tiêu hóa", " rất hợp", "cyan"],
        ],
        "s2_comment_meta": "Bí kíp mẹ pha bình",
        "s2_comment_text": "Pha sữa bình sao cho ít bọt và dùng Comil thế nào?",
        "s2_answers": [
            ["1. Xoay tròn bình ", "thay vì lắc dọc mạnh", " tay", "mint"],
            ["2. Giữ sữa ", "ngập đầy đầu núm ti", " khi bú", "cyan"],
            ["3. Kết hợp ", "nhỏ Comil riêng", " đúng liều chuẩn", "pink"],
        ],
        "s1_photo_prompt": "Candid 35mm bright daylight close-up of a clean baby milk bottle and folded soft muslin cloth on a warm wooden nursery bedside table near sunlit sheer curtains, clean uncluttered off-white wall filling upper 40 percent of frame",
        "s2_photo_prompt": "",
        "title_hashtag": "Bé bú sữa công thức hay đầy hơi ọc sữa dùng Comil hợp không? #comil #suacongthuc #ocsua #shorts",
        "fb_reels_caption": "BÉ BÚ SỮA CÔNG THỨC HAY ĐẦY HƠI, ỌC SỮA: DÙNG COMIL CÓ PHÙ HỢP KHÔNG? 🍼✨\n\n💬 Bé bú sữa công thức thường dễ gặp tình trạng căng bụng, ọc sữa hơn do quá trình pha lắc tạo nhiều bọt khí li ti và bé nuốt hơi qua núm ti bình.\n\n💡 Bên cạnh việc xoay tròn bình nhẹ thay vì lắc dọc mạnh và giữ sữa luôn ngập đầu núm ti, sản phẩm Comil rất phù hợp cho các bé bú bình: thành phần Simethicone giúp phá tan bọt khí vật lý nhanh chóng, còn men S. boulardii hỗ trợ hệ tiêu hóa làm quen êm ái với sữa công thức.\n\n🌿 Nhớ cho bé uống Comil riêng bằng thìa hoặc nhỏ trực tiếp, không pha vào bình sữa nóng mẹ nhé.\n\n#comil #suacongthuc #dayhoi #ocsua #chamsocbesosinh #reels",
        "rich_answers": [
            {"tag": "Vì sao rất phù hợp:", "text": "Bé bú bình dễ nuốt bọt khí do thao tác pha sữa và ngậm núm; Simethicone trong Comil giúp phá vỡ bọt khí vật lý, còn men S. boulardii hỗ trợ bụng tiêu hóa êm hơn.", "hi": "phá vỡ bọt khí vật lý", "color": "cyan"},
            {"tag": "Mẹ kết hợp chuẩn:", "text": "Khi pha sữa hãy xoay tròn nhẹ bình thay vì lắc dọc mạnh, cho con uống Comil riêng đúng liều (không pha vào bình sữa) và vỗ ợ kỹ giữa cữ nhé.", "hi": "xoay tròn nhẹ bình thay vì lắc dọc", "color": "mint"},
        ],
    },
    "CS-086": {
        "slug": "gio-do-di-sinh-me-bau-co-nen-sam-san-comil-khong",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Giỏ Đồ Đi Sinh",
        "cover_l2": "NÊN SẮM SẴN COMIL?",
        "cover_l3": "MẸ NHÀN TỪ THÁNG ĐẦU",
        "q1_audio": "Em đang bầu tháng cuối chuẩn bị giỏ đồ đón bé, thấy nhiều chị dặn mua sẵn lọ Comil để ở nhà có cần thiết không ạ?",
        "s1_comment_meta": "Mẹ bầu tháng cuối hỏi",
        "s1_comment_text": "Sắp đi sinh có nên chuẩn bị sẵn Comil trong tủ đồ sơ sinh?",
        "s1_answers": [
            ["Tháng đầu dạ dày ", "nằm ngang rất dễ ọc sữa", " đầy hơi", "pink"],
            ["Khóc dạ đề thường ", "bắt đầu từ tuần thứ 2–3", "", "amber"],
            ["Sẵn Comil từ 0 tháng ", "giúp mẹ xử lý kịp thời", "", "mint"],
        ],
        "s2_comment_meta": "Chuẩn bị thông minh",
        "s2_comment_text": "Để sẵn Comil chưa mở nắp bảo quản được bao lâu?",
        "s2_answers": [
            ["1. Chưa pha gói men ", "bảo quản rất tiện", " theo hạn dùng", "cyan"],
            ["2. Khi bé cần mới ", "pha gói men tươi", " vào chai", "mint"],
            ["3. Giúp mẹ bớt ", "cuống cuồng lúc đêm khuya", "", "pink"],
        ],
        "s1_photo_prompt": "Candid 35mm bright natural daylight flatlay of neatly folded pastel newborn cotton clothes, tiny knit baby socks, and soft muslin swaddles on a sunlit cream linen bed, uncluttered clean neutral space in upper 40 percent of frame",
        "s2_photo_prompt": "",
        "title_hashtag": "Giỏ đồ đi sinh mẹ bầu có nên chuẩn bị sẵn Comil cho bé? #comil #giododisinh #mebau #shorts",
        "fb_reels_caption": "MẸ BẦU THÁNG CUỐI ĐI SINH CÓ NÊN CHUẨN BỊ SẴN 1 LỌ COMIL Ở NHÀ? 🎀👶\n\n💬 Những tuần đầu đón bé về nhà là lúc dạ dày bé còn nhỏ và nằm ngang nên rất dễ đầy hơi, vặn mình, ọc sữa hay bắt đầu cơn khóc dạ đề về đêm.\n\n✨ Vì Comil thiết kế tách riêng gói bột men và chai dung dịch, mẹ hoàn toàn có thể chuẩn bị sẵn trong tủ đồ sơ sinh từ trước; chỉ đến khi bé thực sự cần hỗ trợ mới mở pha gói men để giữ trọn độ tươi. Sản phẩm dùng được từ 0 tháng tuổi nên giúp mẹ chủ động xử lý phần khí tích trong bụng con mà không bị cuống lúc nửa đêm.\n\n🌿 Chúc mẹ bầu vượt cạn thật nhẹ nhàng và đón bé khỏe mạnh nhé.\n\n#comil #giododisinh #mebau #tresosinh #ocsua #reels",
        "rich_answers": [
            {"tag": "Lý do nên có sẵn:", "text": "Từ tuần thứ 2 đến 3, nhiều bé bắt đầu đầy hơi, ọc sữa và khóc dạ đề về đêm; chuẩn bị sẵn Comil dùng từ 0 tháng giúp mẹ chủ động xử lý kịp thời không bị cuống.", "hi": "chủ động xử lý kịp thời", "color": "pink"},
            {"tag": "Tiện lợi bảo quản:", "text": "Nhờ thiết kế tách riêng gói bột men S. boulardii và chai dung dịch, mẹ giữ nguyên hộp rất tiện và chỉ cần pha kích hoạt đúng ngày bé cần sử dụng thôi nhé.", "hi": "chỉ cần pha kích hoạt đúng ngày bé cần", "color": "mint"},
        ],
    },
    "CS-094": {
        "slug": "vai-tro-men-s-boulardii-trong-comil-voi-duong-ruot-be",
        "pillar": "comil_giai_phap",
        "include_comil": True,
        "cover_l1": "Men S. Boulardii",
        "cover_l2": "TRONG COMIL LÀM GÌ?",
        "cover_l3": "NUÔI ĐƯỜNG RUỘT KHỎE",
        "q1_audio": "Ngoài giúp phá bọt khí giảm trớ ra, thành phần men S. boulardii trong Comil có vai trò gì cho đường ruột bé ạ?",
        "s1_comment_meta": "Hiểu sâu thành phần",
        "s1_comment_text": "Men S. boulardii trong Comil giúp ích gì cho đường ruột bé?",
        "s1_answers": [
            ["Là chủng nấm men ", "bền vững qua dạ dày", " rất tốt", "cyan"],
            ["Hỗ trợ cân bằng ", "hệ vi sinh & giảm rối loạn", " bụng", "mint"],
            ["Ruột khỏe giúp bé ", "hấp thu tốt & đề kháng vững", "", "pink"],
        ],
        "s2_comment_meta": "Chăm bụng bé bền vững",
        "s2_comment_text": "Mẹ cần kết hợp gì để đường ruột bé luôn khỏe mạnh?",
        "s2_answers": [
            ["1. Duy trì ", "sữa mẹ giàu kháng thể", " càng lâu càng tốt", "mint"],
            ["2. Xử lý ", "khí tích & đầy hơi", " đúng cách mỗi ngày", "cyan"],
            ["3. Dùng Comil đều ", "đúng liều hướng dẫn", " mẹ nhé", "amber"],
        ],
        "s1_photo_prompt": "Candid 35mm bright sunlit photograph of a cheerful Vietnamese mother cradling her smiling healthy 4-month-old baby in a clean cozy pastel bedroom, uncluttered bright cream wall occupying upper 40 percent of frame",
        "s2_photo_prompt": "",
        "title_hashtag": "Vai trò của men S. boulardii trong Comil với đường ruột bé #comil #menvisinh #tieuhoa #shorts",
        "fb_reels_caption": "MEN VI SINH S. BOULARDII TRONG COMIL CÓ VAI TRÒ GÌ VỚI ĐƯỜNG RUỘT BÉ? 🌿👶\n\n💬 Nhiều mẹ biết đến Comil nhờ khả năng phá bọt khí nhanh của Simethicone, nhưng nửa còn lại trong bộ đôi thành phần — men vi sinh Saccharomyces boulardii — cũng quan trọng không kém.\n\n✨ Đây là chủng nấm men có lợi nổi tiếng với độ bền cao khi đi qua dịch vị dạ dày và cả khi bé phải dùng kháng sinh. S. boulardii giúp cân bằng hệ vi sinh đường ruột, hỗ trợ tiêu hóa ổn định và góp phần củng cố hàng rào đề kháng tự nhiên từ bụng cho con.\n\n💧 Kết hợp cùng Simethicone làm xẹp bọt khí, Comil đồng hành giúp bụng bé vừa êm nhanh vừa khỏe bền vững mỗi ngày mẹ nhé.\n\n#comil #menvisinh #tieuhoachobe #dayhoi #mevabe #reels",
        "rich_answers": [
            {"tag": "Vai trò men S. boulardii:", "text": "Là chủng nấm men có lợi bền vững khi qua dạ dày và kháng sinh, giúp cân bằng hệ vi sinh đường ruột và hỗ trợ giảm tình trạng đầy bụng, rối loạn tiêu hóa.", "hi": "bền vững khi qua dạ dày và kháng sinh", "color": "cyan"},
            {"tag": "Lợi ích lâu dài:", "text": "Khoảng 70 phần trăm tế bào miễn dịch tập trung ở đường ruột; chăm bụng bé êm khỏe với bộ đôi Comil giúp con hấp thu tốt và phát triển vững vàng hơn nhé.", "hi": "70 phần trăm tế bào miễn dịch", "color": "mint"},
        ],
    },
}


# 34 High-Relevance Tier-2 Knowledge Videos -> Receive a tailored, non-repetitive
# 1-line "Gợi ý Comil" strip revealed gently ONLY on Màn 2 ("phần sau") + soft caption note!
COMIL_SOFT_NOTES: dict[str, dict[str, str]] = {
    "CS-023": {
        "note": "Kết hợp Comil chứa Simethicone hỗ trợ làm vỡ bọt khí dạ dày để bé dễ ợ hơi và bớt ọc sữa hơn.",
        "caption_add": "💧 Với bé khó ợ hơi hoặc hay tích nhiều bọt khí, mẹ có thể kết hợp thêm sản phẩm Comil (chứa Simethicone + men S. boulardii) hỗ trợ làm tan bọt khí dịu nhẹ cho bụng con.",
    },
    "CS-025": {
        "note": "Bộ đôi Simethicone và men S. boulardii trong Comil hỗ trợ giảm sôi bụng, đầy hơi và cân bằng tiêu hóa bé.",
        "caption_add": "💧 Mẹ cũng có thể tham khảo kết hợp Comil (Simethicone + men S. boulardii) để vừa hỗ trợ xử lý khí tích vừa cân bằng hệ vi sinh đường ruột cho con.",
    },
    "CS-027": {
        "note": "Bé hay căng bụng dễ trớ khi thay bỉm có thể kết hợp Comil hỗ trợ xẹp bọt khí và giảm áp lực dạ dày.",
        "caption_add": "💧 Với các bé bụng dễ căng hơi và trớ ngay cả khi thay tã, mẹ có thể kết hợp thêm sản phẩm Comil hỗ trợ phá bọt khí vật lý giúp dạ dày con nhẹ nhàng hơn.",
    },
    "CS-031": {
        "note": "Nếu bé chậm đi ngoài kèm căng bụng đầy hơi, mẹ có thể tham khảo Comil chứa men S. boulardii hỗ trợ tiêu hóa.",
        "caption_add": "💧 Trong trường hợp bé vừa giãn ruột vừa hay đầy hơi, mẹ có thể cân nhắc bổ sung Comil chứa men S. boulardii và Simethicone giúp đường ruột con êm ái hơn.",
    },
    "CS-035": {
        "note": "Bé nằm xuống hay quấy vì khí dồn bụng có thể kết hợp Comil hỗ trợ phá bọt khí, giúp con dễ đặt ngủ hơn.",
        "caption_add": "💧 Nếu mẹ đã vỗ ợ kỹ mà con đặt xuống vẫn khó chịu vì đầy hơi, có thể kết hợp thêm sản phẩm Comil chứa Simethicone hỗ trợ làm xẹp bọt khí dạ dày cho bé.",
    },
    "CS-037": {
        "note": "Ngoài chọn đúng size núm ti, mẹ có thể dùng thêm Comil hỗ trợ phá bọt khí nuốt vào giúp bé bớt ọc sữa.",
        "caption_add": "💧 Song song với việc đổi đúng size núm ti chống sặc, mẹ có thể kết hợp sản phẩm Comil hỗ trợ làm tan bọt khí vật lý để bé bú bình êm bụng hơn.",
    },
    "CS-041": {
        "note": "Để bé tập lẫy thoải mái ít trớ, mẹ kết hợp Comil hỗ trợ giảm bọt khí tích trong dạ dày sau cữ bú.",
        "caption_add": "💧 Với các bé đang giai đoạn thích tập lẫy nhưng hay ọc sữa, kết hợp sản phẩm Comil hỗ trợ xử lý phần khí tích trong bụng sẽ giúp con vận động nhẹ nhàng hơn.",
    },
    "CS-043": {
        "note": "Kết hợp cầm bình đúng góc và Comil (Simethicone) giúp hạn chế tối đa bọt khí gây căng bụng sau bú.",
        "caption_add": "💧 Ngoài chỉnh góc nghiêng bình chuẩn, mẹ có thể kết hợp thêm Comil chứa Simethicone hỗ trợ phá tan lượng khí bé vô tình nuốt vào trong cữ bú.",
    },
    "CS-045": {
        "note": "Giai đoạn bé mới tập dặm sữa ngoài, bộ đôi Simethicone & men S. boulardii trong Comil giúp bụng làm quen êm hơn.",
        "caption_add": "💧 Khi bé mới dặm thêm sữa công thức và dễ đầy hơi, mẹ có thể kết hợp sản phẩm Comil (Simethicone + men S. boulardii) giúp hỗ trợ hệ tiêu hóa thích nghi dịu nhẹ hơn.",
    },
    "CS-049": {
        "note": "Khi bé đầy hơi khóc đêm kéo dài, mẹ kết hợp massage ấm bụng và Comil hỗ trợ làm dịu cơn căng khí.",
        "caption_add": "💧 Bên cạnh điều chỉnh bữa ăn của mẹ và vỗ ợ kỹ, sản phẩm Comil chứa Simethicone giúp phá bọt khí vật lý sẽ hỗ trợ giảm tình trạng căng bụng quấy đêm ở bé.",
    },
    "CS-050": {
        "note": "Bé hay nuốt hơi do tia sữa mạnh có thể kết hợp Comil giúp phá nhanh bọt khí trong dạ dày, giảm ọc sữa.",
        "caption_add": "💧 Với bé thường xuyên nuốt hơi vì tia sữa mẹ xuống nhanh, mẹ có thể kết hợp thêm Comil chứa Simethicone hỗ trợ làm xẹp bọt khí và giảm ọc sữa sau bú.",
    },
    "CS-051": {
        "note": "Bé mới ăn dặm kèm đầy hơi, đi phân chua có thể kết hợp Comil chứa men S. boulardii hỗ trợ cân bằng ruột.",
        "caption_add": "💧 Nếu bé tập ăn dặm kèm chướng bụng hoặc phân có mùi chua nhẹ, mẹ có thể tham khảo Comil với men S. boulardii hỗ trợ cân bằng hệ vi sinh tiêu hóa cho con.",
    },
    "CS-053": {
        "note": "Bé ti sữa mẹ vắt ra bình dễ nuốt hơi hơn; mẹ kết hợp Comil hỗ trợ phá bọt khí giúp con êm bụng, ít trớ.",
        "caption_add": "💧 Với các bé hay ti sữa mẹ vắt qua bình và dễ đầy hơi, kết hợp thêm sản phẩm Comil (Simethicone) sẽ hỗ trợ xử lý bọt khí và giúp bé bớt ọc sữa.",
    },
    "CS-055": {
        "note": "Khi bé lỡ nuốt nhiều hơi từ bình bị bẹp núm, mẹ kết hợp vỗ ợ kỹ và Comil hỗ trợ xẹp nhanh bọt khí bụng.",
        "caption_add": "💧 Ngoài kiểm tra van thông khí trên bình sữa, mẹ có thể chuẩn bị thêm Comil chứa Simethicone để hỗ trợ làm tan lượng khí bé lỡ nuốt vào.",
    },
    "CS-059": {
        "note": "Khí tích dồn căng vào chiều tối có thể xử lý nhẹ nhàng hơn khi mẹ kết hợp massage ấm và sản phẩm Comil.",
        "caption_add": "💧 Với tình trạng bụng bé hay căng tròn vào chiều tối, mẹ có thể kết hợp vỗ ợ đều các cữ cùng sản phẩm Comil hỗ trợ phá bọt khí vật lý giúp con êm giấc.",
    },
    "CS-061": {
        "note": "Bé bú vội nuốt nhiều hơi dễ căng dạ dày; mẹ kết hợp Comil (Simethicone) giúp làm tan bọt khí êm dịu.",
        "caption_add": "💧 Khi bé trót khóc đói bú vội nuốt nhiều hơi, bên cạnh vỗ ợ giữa cữ mẹ có thể kết hợp Comil hỗ trợ xử lý phần khí tích trong bụng để con đỡ ọc sữa.",
    },
    "CS-063": {
        "note": "Để cữ bú đêm nhẹ bụng ít ọc sữa, mẹ nhớ vỗ ợ đủ và có thể kết hợp thêm Comil hỗ trợ giảm bọt khí.",
        "caption_add": "💧 Với bé thường xuyên ọc sữa vào cữ đêm, mẹ có thể kết hợp giữ thẳng lưng sau bú và dùng sản phẩm Comil hỗ trợ giảm áp lực bọt khí trong dạ dày.",
    },
    "CS-065": {
        "note": "Nếu bé quấy tối do đầy hơi căng bụng, mẹ có thể kết hợp sản phẩm Comil hỗ trợ xẹp bọt khí cho con êm giấc.",
        "caption_add": "💧 Khi nhận diện bé quấy chiều tối do đầy hơi chướng bụng, mẹ kết hợp vỗ ợ kỹ cùng sản phẩm Comil chứa Simethicone sẽ giúp con dễ chịu và bớt khóc hơn.",
    },
    "CS-067": {
        "note": "Với đầy hơi sinh lý thông thường, mẹ kết hợp Comil (Simethicone + S. boulardii) hỗ trợ giảm sôi bụng, xì hơi.",
        "caption_add": "💧 Nếu bé chỉ đầy hơi sinh lý thông thường (phân vẫn vàng đẹp), mẹ có thể kết hợp sản phẩm Comil hỗ trợ phá bọt khí và cân bằng đường ruột dịu nhẹ cho bé.",
    },
    "CS-070": {
        "note": "Bé trằn trọc vặn mình lúc 1–2h sáng do đầy bụng có thể kết hợp Comil hỗ trợ êm bụng, dễ ngủ xuyên đêm hơn.",
        "caption_add": "💧 Khi bé hay thức vặn mình ban đêm vì bụng tích khí, mẹ có thể kết hợp luyện nhịp ngày đêm cùng sản phẩm Comil hỗ trợ xẹp bọt khí giúp con ngủ êm hơn.",
    },
    "CS-071": {
        "note": "Kết hợp massage bụng I-L-U đều đặn cùng Comil (Simethicone) giúp đẩy phần khí tích trong bụng bé hiệu quả hơn.",
        "caption_add": "💧 Kết hợp bài massage I-L-U đúng chiều cùng sản phẩm Comil chứa Simethicone phá bọt khí vật lý sẽ giúp bụng bé nhẹ nhàng và giảm quấy khóc rõ hơn.",
    },
    "CS-074": {
        "note": "Để hạn chế vòng lặp ọc sữa liên tục, mẹ cho bụng bé nghỉ và kết hợp Comil hỗ trợ giảm bọt khí dạ dày.",
        "caption_add": "💧 Sau khi cho dạ dày bé nghỉ ngơi đúng cách, mẹ có thể kết hợp sản phẩm Comil hỗ trợ xử lý phần khí tích trong bụng để hạn chế các lần ọc sữa tiếp theo.",
    },
    "CS-075": {
        "note": "Tuần 2–3 là lúc cơn đầy hơi khóc dạ đề dễ xuất hiện; mẹ có thể dùng Comil từ 0 tháng hỗ trợ bụng con êm hơn.",
        "caption_add": "💧 Bước sang tuần 2–3 khi bé bắt đầu nhạy cảm và dễ đầy hơi khóc đêm, sản phẩm Comil dùng được từ 0 tháng tuổi là lựa chọn dịu nhẹ giúp mẹ đồng hành êm ái hơn.",
    },
    "CS-077": {
        "note": "Tập đạp xe xả hơi kết hợp sản phẩm Comil chứa Simethicone giúp phần khí kẹt trong bụng bé thoát ra nhẹ hơn.",
        "caption_add": "💧 Mẹ có thể kết hợp bài tập đạp xe lúc bé thoải mái cùng sản phẩm Comil hỗ trợ phá bọt khí vật lý để giảm tình trạng căng bụng đầy hơi cho con.",
    },
    "CS-079": {
        "note": "Giãn cữ bú khoa học kết hợp Comil hỗ trợ phá bọt khí giúp dạ dày bé nghỉ ngơi và giảm ọc sữa rõ rệt hơn.",
        "caption_add": "💧 Song song với việc giãn cữ bú đều đặn, mẹ có thể kết hợp thêm sản phẩm Comil giúp giảm áp lực khí tích trong dạ dày và hỗ trợ bé bớt nôn trớ.",
    },
    "CS-081": {
        "note": "Nếu bé mặc nhộng vẫn vặn mình vì bụng căng hơi, mẹ kết hợp vỗ ợ kỹ và Comil hỗ trợ bé êm bụng ngủ ngon.",
        "caption_add": "💧 Trước khi quấn nhộng cho bé ngủ, mẹ nhớ xử lý phần khí tích trong bụng và có thể kết hợp thêm Comil (Simethicone) giúp con giảm vặn mình giật mình.",
    },
    "CS-083": {
        "note": "Nếu bụng bé vẫn hay đầy hơi khó chịu, mẹ ưu tiên xử lý khí tích và kết hợp Comil (Simethicone) dịu nhẹ.",
        "caption_add": "💧 Thay vì kiêng khem quá mức làm mẹ mệt mỏi, mẹ hãy tập trung vỗ ợ đúng kỹ thuật và cân nhắc kết hợp Comil hỗ trợ phá bọt khí dịu nhẹ cho bụng bé.",
    },
    "CS-087": {
        "note": "Bế nâng nhẹ không ép bụng kết hợp sản phẩm Comil giúp giảm áp lực bọt khí, hạn chế tối đa tình trạng ọc sữa.",
        "caption_add": "💧 Bên cạnh đổi sang tư thế bế thẳng nhẹ nhàng sau bú, mẹ có thể kết hợp sản phẩm Comil hỗ trợ xẹp bọt khí dạ dày để bé hạn chế ọc sữa.",
    },
    "CS-089": {
        "note": "Sau đợt ốm mệt bụng bé dễ loạn khuẩn đầy hơi; bộ đôi Comil (S. boulardii + Simethicone) hỗ trợ phục hồi tiêu hóa.",
        "caption_add": "💧 Giai đoạn sau ốm bé hay chướng bụng và biếng bú, mẹ có thể kết hợp sản phẩm Comil chứa men S. boulardii và Simethicone hỗ trợ phục hồi đường ruột dịu nhẹ cho con.",
    },
    "CS-090": {
        "note": "Trong giai đoạn chờ van dạ dày bé hoàn thiện, mẹ có thể kết hợp Comil hỗ trợ giảm bọt khí và bớt nôn trớ mỗi ngày.",
        "caption_add": "💧 Trong những tháng đầu chờ cơ thắt dạ dày bé cứng cáp dần, kết hợp sản phẩm Comil hỗ trợ xử lý khí tích trong bụng sẽ giúp mẹ và bé nhẹ nhàng hơn rất nhiều.",
    },
    "CS-093": {
        "note": "Ngoài cho bé bú cạn từng bên ngực, mẹ kết hợp Comil (Simethicone + S. boulardii) hỗ trợ giảm sôi bụng, đầy hơi.",
        "caption_add": "💧 Khi bé hay sôi bụng do bú nhiều sữa đầu, mẹ chỉnh lại cữ bú cạn từng bên và có thể kết hợp thêm Comil hỗ trợ phá bọt khí, cân bằng tiêu hóa cho bé.",
    },
    "CS-095": {
        "note": "Lỡ lắc tạo bọt sữa dễ làm bé căng bụng; mẹ lắc xoay tròn nhẹ và kết hợp Comil hỗ trợ phá bọt khí dạ dày.",
        "caption_add": "💧 Bên cạnh cách xoay tròn nhẹ bình sữa mẹ rã đông, mẹ có thể kết hợp thêm Comil chứa Simethicone hỗ trợ làm xẹp lượng bọt khí bé lỡ nuốt vào.",
    },
    "CS-097": {
        "note": "Bé ngủ hay rên è è vặn vẹo vì căng bụng có thể kết hợp Comil (Simethicone) hỗ trợ bụng nhẹ tênh, ngủ êm hơn.",
        "caption_add": "💧 Nếu bé hay rên è è vặn mình về đêm kèm bụng căng hơi, mẹ kết hợp vỗ ợ kỹ cùng sản phẩm Comil hỗ trợ xử lý phần khí tích trong bụng cho con nhé.",
    },
    "CS-098": {
        "note": "Để hạn chế khí đẩy dịch sữa lên cổ gây ho húng hắng, mẹ giữ bé thẳng lưng và kết hợp Comil hỗ trợ xẹp bọt khí.",
        "caption_add": "💧 Ngoài giữ bé thẳng lưng 20 phút sau bú, mẹ có thể kết hợp thêm Comil chứa Simethicone hỗ trợ làm xẹp bọt khí dạ dày, giảm áp lực đẩy sữa lên cổ bé.",
    },
}


def _append_comil_tag_if_fits(title_hashtag: str) -> str:
    th = title_hashtag.strip()
    if "#comil" in th.lower():
        return th
    tags = re.findall(r"#[a-z0-9_]+", th)
    if len(tags) < 5 and len(th) + 7 <= 100:
        return f"{th} #comil"
    # Replace the last generic tag (#mevabe or #shorts kept? replace non-#shorts last tag if needed)
    for generic in ("#mevabe", "#tresosinh", "#chamsocbe"):
        if generic in th and len(th) - len(generic) + 6 <= 100:
            return th.replace(generic, "#comil", 1)
    return th


def _enrich_caption(cap: str, addon: str) -> str:
    txt = cap.strip()
    if "comil" in txt.lower():
        return txt
    lines = txt.splitlines()
    # Insert soft Comil closing tip right before the final hashtag line
    if lines and lines[-1].strip().startswith("#"):
        hash_line = lines[-1].strip()
        if "#comil" not in hash_line.lower():
            hash_line = f"#comil {hash_line}"
        body = "\n".join(lines[:-1]).rstrip()
        combined = f"{body}\n\n{addon}\n\n{hash_line}"
    else:
        combined = f"{txt}\n\n{addon}\n\n#comil #reels"
    # Keep comfortably within 950-char linter limit
    if len(combined) > 930:
        # Shorten first paragraph slightly only if ever needed
        combined = combined[:920].rsplit(" ", 1)[0] + " #comil #reels"
    return combined


def apply_comil_enrichment(ideas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Apply Tier-1 Comil Spotlights & Tier-2 Soft Comil Notes ONLY to CS-022..CS-100."""
    comil_spot_idx = 0
    for item in ideas:
        order = int(item.get("order", 0))
        iid = item.get("id", "")
        if order <= 21:
            if item.get("include_comil"):
                comil_spot_idx += 1
            continue

        if iid in COMIL_SPOTLIGHT_OVERRIDES:
            ov = COMIL_SPOTLIGHT_OVERRIDES[iid]
            for k, v in ov.items():
                item[k] = v
            item["comil_tier"] = "spotlight"
            item["surface_id"] = comil_spot_idx % 2
            item.pop("comil_note", None)
            comil_spot_idx += 1
        elif item.get("include_comil"):
            item["comil_tier"] = "spotlight"
            item["surface_id"] = comil_spot_idx % 2
            comil_spot_idx += 1
        elif iid in COMIL_SOFT_NOTES:
            sn = COMIL_SOFT_NOTES[iid]
            item["comil_tier"] = "soft_note"
            item["comil_note"] = sn["note"]
            item["fb_reels_caption"] = _enrich_caption(item["fb_reels_caption"], sn["caption_add"])
            item["title_hashtag"] = _append_comil_tag_if_fits(item["title_hashtag"])
        else:
            item["comil_tier"] = "pure_tofu"

    return ideas
