"""Deepened Vietnamese Story Bible, Dialogues, Tragic Flashbacks, and Endings
for THE LAST MAGE (aligned with build.txt and cottruyet.txt)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class DialogueLine:
    speaker: str
    portrait: Optional[str]  # key in PixelArtBank.portraits or None for narrator
    text: str


@dataclass(frozen=True)
class ChapterData:
    number: int
    title_en: str
    title_vi: str
    boss_id: str
    boss_name: str
    boss_title_vi: str
    theme_vi: str
    reward_spell: Optional[str]  # spell id or None for final fragment
    reward_title_vi: str
    mystery_clue_vi: str
    pre_battle: List[DialogueLine]
    phase2_bark: str
    flashback_title: str
    flashback_lines: List[DialogueLine]


PROLOGUE_LINES: List[DialogueLine] = [
    DialogueLine(
        "Người Kể Chuyện",
        None,
        "Xưa kia, vương quốc Aethelgard hưng thịnh dưới ánh sáng của Trái Tim Vĩnh Cửu — cội nguồn của mọi phép thuật và sự bình yên.",
    ),
    DialogueLine(
        "Người Kể Chuyện",
        None,
        "Năm vị Hộ Vệ tối cao cùng thề bảo vệ Trái Tim. Nhưng vị vua cuối cùng, Nox, vì nỗi mất mát không thể nguôi ngoai đã chạm vào sức mạnh cấm để tạo ra một thế giới không ai phải chết.",
    ),
    DialogueLine(
        "Người Kể Chuyện",
        None,
        "Trong trận chiến định mệnh trên Đỉnh Ngai Vàng, Trái Tim vỡ tan thành năm mảnh. Vương quốc sụp đổ trong một đêm, còn năm vị Hộ Vệ sa ngã thành những kẻ cai trị bị trói buộc bởi nỗi đau của chính mình.",
    ),
    DialogueLine(
        "Aether",
        "aether",
        "...Bao nhiêu thế kỷ đã trôi qua? Ký ức của ta chỉ còn là mảnh vỡ trắng xóa, nhưng lồng ngực ta vẫn đập chung nhịp với năm mảnh Trái Tim ấy.",
    ),
    DialogueLine(
        "Aether",
        "aether",
        "Ta là vị pháp sư cuối cùng còn sống sót. Nếu muốn biết mình thực sự là ai — và giải thoát thế giới này — ta phải đối mặt với năm vị Hộ Vệ và thu hồi Trái Tim Vĩnh Cửu.",
    ),
]


CHAPTERS: Dict[int, ChapterData] = {
    1: ChapterData(
        number=1,
        title_en="THE FALLEN KINGDOM",
        title_vi="Vương Quốc Sụp Đổ",
        boss_id="arthas",
        boss_name="ARTHAS",
        boss_title_vi="Kỵ Sĩ Sa Ngã",
        theme_vi="Sự Hy Sinh",
        reward_spell="fireball",
        reward_title_vi="Cầu Lửa (Fireball) — Cử chỉ: Nắm Đấm",
        mystery_clue_vi="Manh mối #1: Một vị pháp sư mắt xanh từng khóc cùng Arthas trước mộ gia đình ông vào đêm Trái Tim vỡ...",
        pre_battle=[
            DialogueLine(
                "Aether",
                "aether",
                "Kinh đô Aethelgard xưa kia giờ chỉ còn tro tàn và những lá cờ rách nát... Giữa hoang tàn này, ai vẫn còn đứng gác cổng thành?",
            ),
            DialogueLine(
                "ARTHAS – Kỵ Sĩ Sa Ngã",
                "arthas",
                "Dừng bước, kẻ mang hơi thở của ma thuật cổ xưa. Ta là Arthas — Tổng Chỉ Huy cuối cùng của Vương Quốc Sụp Đổ.",
            ),
            DialogueLine(
                "ARTHAS – Kỵ Sĩ Sa Ngã",
                "arthas",
                "Ta đã tự tay chôn vùi tất cả những gì ta yêu quý nhất để giữ vững bức tường thành này. Ta sẽ không để thêm một pháp sư nào phá nát vương quốc này lần nữa!",
            ),
            DialogueLine(
                "Aether",
                "aether",
                "Ngươi nói 'lần nữa'?... Thanh kiếm của ngươi đang run lên vì nỗi đau, không phải vì tà ác. Hãy để ta nhìn thấy sự thật, Arthas!",
            ),
        ],
        phase2_bark="Ngọn lửa lời thề chưa bao giờ tắt! Ta thà hóa tro chứ không lùi bước!",
        flashback_title="HỒI ỨC CỦA ARTHAS — GIÁ CỦA LỜI THỀ",
        flashback_lines=[
            DialogueLine(
                "Ký Ức Vang Vọng",
                None,
                "Đêm bóng tối tràn vào kinh đô, cổng phía Đông — nơi vợ ông (Elena) và cô con gái nhỏ (Mira) trú ẩn — bị bao vây cùng lúc với Hoàng Thành.",
            ),
            DialogueLine(
                "Arthas (Quá khứ)",
                "arthas",
                "Nếu ta mở cổng để cứu Elena và Mira, biển bóng tối sẽ nuốt chửng hàng vạn dân thường phía sau lưng ta... Xin lỗi em, xin lỗi con gái nhỏ của cha...",
            ),
            DialogueLine(
                "Ký Ức Vang Vọng",
                None,
                "Ông đã tự tay hạ thanh chắn cổng sắt, chấp nhận đánh đổi cả gia đình để giữ lấy vương quốc. Dưới cơn mưa tro, Mảnh Trái Tim Thứ Nhất bị nỗi dằn vặt của ông thu hút, khóa ông vào lời nguyền bất tử.",
            ),
            DialogueLine(
                "Arthas",
                "arthas",
                "Đôi mắt lam ấy... giống hệt vị pháp sư năm xưa đã quỳ cùng ta trước hai ngôi mộ nhỏ và thề sẽ phá bỏ lời nguyền... Hãy cầm lấy ngọn lửa của ta, Aether. Ta cuối cùng... cũng được về với hai mẹ con rồi.",
            ),
        ],
    ),
    2: ChapterData(
        number=2,
        title_en="THE FORGOTTEN FOREST",
        title_vi="Khu Rừng Bị Lãng Quên",
        boss_id="sylva",
        boss_name="SYLVA",
        boss_title_vi="Nữ Thần Rừng Xanh",
        theme_vi="Thiên Nhiên & Thù Hận",
        reward_spell="ice_arrow",
        reward_title_vi="Mũi Tên Băng (Ice Arrow) — Cử chỉ: 2 Ngón (Chữ V)",
        mystery_clue_vi="Manh mối #2: Đêm quân hoàng gia đốt rừng khai thác ma thạch, có một đại pháp sư đã đứng chắn trước biển lửa...",
        pre_battle=[
            DialogueLine(
                "Aether",
                "aether",
                "Những dây leo cổ thụ đang rỉ dòng nhựa phát sáng... Cả khu rừng này đang gào thét trong nỗi oán hận suốt hàng trăm năm.",
            ),
            DialogueLine(
                "SYLVA – Nữ Thần Rừng Xanh",
                "sylva",
                "Lại thêm một kẻ mang hình hài nhân loại dám đặt chân vào Đại Ngàn Vĩnh Diệp. Lửa và rìu của các ngươi vẫn chưa đủ để thỏa mãn lòng tham sao?",
            ),
            DialogueLine(
                "Aether",
                "aether",
                "Ta không đến để tàn phá, Sylva! Mảnh Trái Tim đang giam cầm linh hồn nàng trong thù hận và khiến chính khu rừng này héo úa!",
            ),
            DialogueLine(
                "SYLVA – Nữ Thần Rừng Xanh",
                "sylva",
                "Im đi! Nhân loại chỉ giỏi hứa hẹn rồi đốt sạch tất cả khi cần sức mạnh! Ta sẽ để gai rừng chôn vùi ngươi cùng những lời dối trá ấy!",
            ),
        ],
        phase2_bark="Cả đại ngàn hãy thức tỉnh! Nghiền nát kẻ xâm phạm này!",
        flashback_title="HỒI ỨC CỦA SYLVA — MẤT ĐI NHÂN TÍNH",
        flashback_lines=[
            DialogueLine(
                "Ký Ức Vang Vọng",
                None,
                "Thuở ban đầu, Sylva từng là một nữ tư tế loài người hiền hòa, người gìn giữ hòa ước thiêng liêng giữa vương quốc và rừng xanh.",
            ),
            DialogueLine(
                "Sylva (Quá khứ)",
                "sylva",
                "Quân đội của Vua Nox đang thiêu rụi cổ thụ để đào ma thạch nuôi Trái Tim... Nếu thân xác phàm trần này quá yếu đuối, ta nguyện dâng cả nhân tính hòa tan vào Cội Cây Tổ!",
            ),
            DialogueLine(
                "Ký Ức Vang Vọng",
                None,
                "Nàng ôm chặt gốc cổ thụ, để rễ cây và Mảnh Trái Tim Thứ Hai xuyên qua tim mình. Khu rừng được cứu khỏi biển lửa, nhưng trái tim con người ấm áp của nàng dần hóa đá trong oán hận.",
            ),
            DialogueLine(
                "Sylva",
                "sylva",
                "Thì ra... ma thuật của ngươi dịu dàng hệt như vị pháp sư năm xưa từng đứng chắn trước đội hỏa công và lén gieo lại mầm xanh... Hãy mang theo Mũi Tên Băng này, Aether.",
            ),
        ],
    ),
    3: ChapterData(
        number=3,
        title_en="THE ASHEN CITY",
        title_vi="Thành Phố Tro Tàn",
        boss_id="ignar",
        boss_name="IGNAR",
        boss_title_vi="Thần Lửa",
        theme_vi="Sự Phản Bội",
        reward_spell="thunder",
        reward_title_vi="Sấm Sét (Thunder) — Cử chỉ: 3 Ngón Tay",
        mystery_clue_vi="Manh mối #3: Đêm Ignar bị đâm sau lưng và xiềng xuống ngục lửa, chính Aether từng liều mạng cứu ông!",
        pre_battle=[
            DialogueLine(
                "Aether",
                "aether",
                "Những sợi xích sắt khổng lồ treo lơ lửng trên sông dung nham... Đây là Lò Rèn Khởi Nguyên của Thành Phố Tro Tàn.",
            ),
            DialogueLine(
                "IGNAR – Thần Lửa",
                "ignar",
                "Khà khà... Ngọn lửa lời thề của Arthas và băng sương của Sylva trên người một pháp sư đơn độc? Vua Nox lại sai tay sai mới đến thu hồi bệ rèn của ta sao?",
            ),
            DialogueLine(
                "Aether",
                "aether",
                "Ta không phải tay sai của Nox! Ta đang đi tìm mảnh vỡ của Trái Tim và sự thật về điều đã hủy diệt vương quốc này!",
            ),
            DialogueLine(
                "IGNAR – Thần Lửa",
                "ignar",
                "Kẻ đeo vương miện nào cũng nói lời hoa mỹ trước khi đâm sau lưng bằng hữu! Nếu muốn lấy mảnh Trái Tim, hãy chịu nổi cơn thịnh nộ của Lò Rèn này trước đã!",
            ),
        ],
        phase2_bark="Xiềng xích của kẻ phản bội không thể trói buộc ta! BÙNG CHÁY ĐI!",
        flashback_title="HỒI ỨC CỦA IGNAR — CHIẾC BÚA BỊ PHẢN BỘI",
        flashback_lines=[
            DialogueLine(
                "Ký Ức Vang Vọng",
                None,
                "Ignar từng là Đại Thợ Rèn trung thành nhất Aethelgard — chính đôi tay ông đã rèn khung tinh kim giữ ổn định Trái Tim Vĩnh Cửu.",
            ),
            DialogueLine(
                "Ignar (Quá khứ)",
                "ignar",
                "Thưa bệ hạ Nox! Thần có thể rèn lưỡi cày nuôi dân, rèn khiên chắn che chở kẻ yếu — nhưng thần TUYỆT ĐỐI không rèn vũ khí hủy diệt hàng loạt từ Trái Tim!",
            ),
            DialogueLine(
                "Ký Ức Vang Vọng",
                None,
                "Đêm ấy, nỗi tuyệt vọng đã che mờ lý trí nhà vua. Cận vệ hoàng gia đâm sau lưng Ignar, xiềng tay ông bằng xích vàng và xô xuống hố dung nham. Mảnh Trái Tim Thứ Ba giữ ông bất tử trong ngọn lửa phẫn nộ.",
            ),
            DialogueLine(
                "Ignar",
                "ignar",
                "Ta nhớ ra giọng nói ấy rồi... Đêm ta bị ném xuống ngục lửa, chính cậu đã liều mạng lao xuống phá xiềng và gào xin Nox tỉnh ngộ... Cầm lấy Sấm Sét này và đánh thức đức vua đi, bạn cũ!",
            ),
        ],
    ),
    4: ChapterData(
        number=4,
        title_en="THE FROZEN ARCHIVE",
        title_vi="Thư Viện Đóng Băng",
        boss_id="veleria",
        boss_name="VELERIA",
        boss_title_vi="Nữ Hoàng Băng Giá",
        theme_vi="Sự Thật & Nỗi Ám Ảnh",
        reward_spell="shield",
        reward_title_vi="Khiên Ma Pháp (Magical Shield) — Cử chỉ: Xòe Bàn Tay",
        mystery_clue_vi="SỰ THẬT HÉ LỘ: Trang đầu bản thiết kế Trái Tim Vĩnh Cửu mang chữ ký của hai người: Vua Nox... và AETHER!",
        pre_battle=[
            DialogueLine(
                "Aether",
                "aether",
                "Hàng vạn cuộn cổ thư bị phong ấn trong pha lê băng... Ba vị Hộ Vệ đều nói họ từng quen ta. Câu trả lời chắc chắn nằm trong Đại Thư Viện này!",
            ),
            DialogueLine(
                "VELERIA – Nữ Hoàng Băng Giá",
                "veleria",
                "Dừng lại! Không một linh hồn nào được phép lật mở Quyển Cổ Thư Sự Thật ấy. Ngươi tiến thêm một bước, ta sẽ đóng băng cả nhịp thở của ngươi!",
            ),
            DialogueLine(
                "Aether",
                "aether",
                "Veleria! Nàng đã tự giam mình trong băng giá hàng trăm năm chỉ để che giấu điều gì? Ta có quyền biết mình là ai!",
            ),
            DialogueLine(
                "VELERIA – Nữ Hoàng Băng Giá",
                "veleria",
                "Sự thật quá tàn nhẫn để tồn tại! Nếu ngươi nhớ ra bàn tay mình đã tạo nên thứ gì, vòng xoáy diệt vong sẽ lại mở ra! Hãy ngủ yên cùng Thư Viện này đi, Aether!",
            ),
        ],
        phase2_bark="Không ai được chạm vào trang cuối cùng! Đóng băng tuyệt đối!",
        flashback_title="HỒI ỨC CỦA VELERIA — BÍ MẬT BỊ PHONG ẤN",
        flashback_lines=[
            DialogueLine(
                "Ký Ức Vang Vọng",
                None,
                "Veleria là nữ đại học giả uyên bác nhất vương quốc. Sau nhiều năm giải mã cổ thư, nàng bàng hoàng phát hiện quy luật ẩn sau Trái Tim Vĩnh Cửu:",
            ),
            DialogueLine(
                "Veleria (Quá khứ)",
                "veleria",
                "Bất tử không sinh ra từ hư không... Để giữ một sinh mạng vượt qua cái chết, Trái Tim rút cạn ký ức và giam cầm linh hồn toàn nhân loại trong vòng lặp hư vô!",
            ),
            DialogueLine(
                "Ký Ức Vang Vọng",
                None,
                "Sợ rằng công thức chế tạo ấy sẽ rơi vào tay thế hệ sau, Veleria dùng Mảnh Trái Tim Thứ Tư đóng băng cả Thư Viện lẫn trái tim mình. Khi băng tan, trang đầu cổ thư rực sáng hai chữ ký: NOX & AETHER.",
            ),
            DialogueLine(
                "Aether",
                "aether",
                "...Ta nhớ ra rồi! Chính ta... là người đã đồng sáng tạo nên Trái Tim Vĩnh Cửu cùng Nox!",
            ),
            DialogueLine(
                "Veleria",
                "veleria",
                "Ký ức của ngươi đã trở về... Vậy đừng lặp lại sai lầm năm xưa nữa. Hãy mang Khiên Ma Pháp này lên Ngai Vàng Hư Vô và kết thúc những gì hai người đã bắt đầu.",
            ),
        ],
    ),
    5: ChapterData(
        number=5,
        title_en="THE THRONE OF NOTHINGNESS",
        title_vi="Ngai Vàng Hư Vô",
        boss_id="nox",
        boss_name="NOX",
        boss_title_vi="Vị Vua Vĩnh Hằng",
        theme_vi="Tình Yêu, Mất Mát & Bất Tử",
        reward_spell=None,
        reward_title_vi="Mảnh Trái Tim Cuối Cùng (Final Heart Fragment)",
        mystery_clue_vi="Sự thật trọn vẹn: Nox muốn hồi sinh người vợ quá cố Lyra. Aether là bạn thân nhất của Nox và là người tạo ra Trái Tim.",
        pre_battle=[
            DialogueLine(
                "NOX – Vị Vua Vĩnh Hằng",
                "nox",
                "Cuối cùng cậu cũng bước qua bốn mảnh ký ức để trở về đây, Aether... Người bạn tri kỷ duy nhất của tớ, kẻ đồng sáng tạo nên Trái Tim Vĩnh Cửu.",
            ),
            DialogueLine(
                "Aether",
                "aether",
                "Nox... tớ nhớ tất cả rồi! Chúng ta từng thề sẽ dùng ma thuật chữa lành thế gian, không phải biến bốn vị Hộ Vệ và cả vương quốc thành tù nhân của sự bất tử!",
            ),
            DialogueLine(
                "NOX – Vị Vua Vĩnh Hằng",
                "nox",
                "Cậu chưa từng nhìn người mình yêu nhất lịm dần trong vòng tay mà bất lực! Khi Lyra nhắm mắt, cả vương quốc hoàn hảo của chúng ta đã chết theo nàng!",
            ),
            DialogueLine(
                "NOX – Vị Vua Vĩnh Hằng",
                "nox",
                "Tớ chỉ muốn một thế giới nơi không ai phải chia lìa nhau nữa! Nếu cậu đến để cướp đi cơ hội cuối cùng đưa Lyra trở về, hãy đánh bại tớ trước đã, người anh em!",
            ),
        ],
        phase2_bark="Lyra... ta sẽ không bao giờ buông tay! TRÁI TIM VĨNH CỬU, HÃY HỢP NHẤT!",
        flashback_title="HỒI ỨC CUỐI CÙNG — NGƯỜI BẠN THÂN & TÌNH YÊU ĐÃ MẤT",
        flashback_lines=[
            DialogueLine(
                "Ký Ức Vang Vọng",
                None,
                "Hàng trăm năm trước, trong căn phòng ngập ánh nến, Hoàng hậu Lyra — ánh sáng duy nhất trong đời Nox — lặng lẽ rời bỏ nhân thế vì căn bệnh không ma thuật nào chữa nổi.",
            ),
            DialogueLine(
                "Nox (Quá khứ)",
                "nox",
                "Aether... cậu là pháp sư thiên tài nhất thế gian. Xin cậu, hãy giúp tớ rèn nên Trái Tim Vĩnh Cửu... chỉ cần đánh bại cái chết, Lyra sẽ trở lại bên tớ...",
            ),
            DialogueLine(
                "Aether (Quá khứ)",
                "aether",
                "Tớ đã tạo ra Trái Tim vì quá thương cậu, Nox... Nhưng tớ đã sai lầm. Nó không thể mang Lyra trở về, nó chỉ giam cầm linh hồn người sống lẫn người chết trong cô độc!",
            ),
            DialogueLine(
                "Lyra (Hồi âm dịu dàng)",
                "lyra",
                "Nox yêu dấu... xin chàng hãy buông bỏ. Tình yêu thật sự chưa bao giờ nằm ở sự bất tử... mà ở từng khoảnh khắc ta đã sống trọn vẹn bên nhau.",
            ),
            DialogueLine(
                "Nox",
                "nox",
                "...Cảm ơn cậu vì cuối cùng đã đánh thức tớ, Aether. Suốt hàng trăm năm qua, tớ đã mệt mỏi lắm rồi... Năm mảnh Trái Tim giờ nằm trong tay cậu — hãy thay tớ quyết định tương lai thế giới này.",
            ),
        ],
    ),
}


FINAL_CHOICE_PROMPT = (
    "Năm mảnh vỡ đã hợp nhất thành Trái Tim Vĩnh Cửu nguyên vẹn lơ lửng trước mặt Aether.\n"
    "Linh hồn của Arthas, Sylva, Ignar, Veleria, Nox và cả vương quốc đang chờ phán quyết cuối cùng của ngươi..."
)

ENDING_1_TITLE = "KẾT CỤC 1: BÌNH MINH MỚI (THE NEW DAWN)"
ENDING_1_LINES: List[DialogueLine] = [
    DialogueLine(
        "Aether",
        "aether",
        "Không một linh hồn nào nên bị giam cầm trong sự bất tử cô độc thêm nữa. Vĩnh biệt, người bạn tri kỷ của ta... và vĩnh biệt, Trái Tim Vĩnh Cửu!",
    ),
    DialogueLine(
        "Người Kể Chuyện",
        None,
        "Aether dồn toàn bộ ma lực phá tan Trái Tim Vĩnh Cửu. Một luồng sáng ấm áp bùng nở, quét sạch màn đêm hàng thế kỷ trên lục địa Aethelgard.",
    ),
    DialogueLine(
        "Người Kể Chuyện",
        None,
        "Arthas đoàn tụ cùng Elena và bé Mira; Sylva hóa thành cơn gió xanh dịu dàng; Ignar và Veleria mỉm cười tan vào nắng sớm; còn Nox nắm chặt tay Lyra bay lên bầu trời bình minh.",
    ),
    DialogueLine(
        "Aether",
        "aether",
        "Phép thuật cổ xưa rồi sẽ lùi vào huyền thoại, và con người lại hữu hạn trước thời gian — nhưng thế giới này cuối cùng đã được tự do để sống, để yêu và đón một bình minh mới.",
    ),
]

ENDING_2_TITLE = "KẾT CỤC 2: VƯƠNG QUỐC VĨNH HẰNG (THE ETERNAL KINGDOM)"
ENDING_2_LINES: List[DialogueLine] = [
    DialogueLine(
        "Aether",
        "aether",
        "Nếu thế giới này mong manh và dễ tổn thương đến thế... có lẽ chính ta — người đã tạo ra Trái Tim — mới đủ tỉnh táo để kiểm soát nó mà không lạc lối như Nox.",
    ),
    DialogueLine(
        "Người Kể Chuyện",
        None,
        "Aether khôi phục Trái Tim Vĩnh Cửu. Những phế tích ngừng mục rữa, hoa không bao giờ tàn, cái chết bị đẩy lùi — nhưng cả vương quốc cũng đông cứng trong vẻ đẹp lộng lẫy mà lạnh lẽo đến rợn người.",
    ),
    DialogueLine(
        "Người Kể Chuyện",
        None,
        "Trên Ngai Vàng Hư Vô, vị pháp sư cuối cùng lặng lẽ ngồi xuống dưới ánh sáng rực rỡ của Trái Tim. Trong bóng tối dưới chiếc mũ trùm xanh thẫm, đôi mắt lam năm xưa khẽ lóe lên ánh tím cô độc của Nox...",
    ),
    DialogueLine(
        "Aether",
        "aether",
        "Ta sẽ bảo vệ tất cả mãi mãi... Cho dù cái giá phải trả là tự mình trở thành vị Vua Vĩnh Hằng tiếp theo.",
    ),
]

# ------------------------------------------------------------------
# SECRETS & SIDE QUESTS: 5 AETHER MEMORY SHARDS & TRUE PAST OF NOX
# ------------------------------------------------------------------
AETHER_MEMORY_LORE: Dict[int, Tuple[str, str]] = {
    1: (
        "Mảnh Ký Ức #1 — Lời Thề Tuổi Trẻ",
        "Aether và Nox từng là hai đứa trẻ mồ côi lớn lên dưới mái tháp cổ Aethelgard. Nox đã hứa: 'Sau này lên ngôi, tớ sẽ dùng ngai vàng bảo vệ mọi nụ cười trên thế gian này!'",
    ),
    2: (
        "Mảnh Ký Ức #2 — Mùa Hoa Của Lyra",
        "Chính Aether là người đã giới thiệu nàng thảo dược sư dịu dàng Lyra cho Nox. Trong lễ cưới hoàng gia, Nox nắm tay cả hai người và nói rằng họ là gia đình duy nhất của mình.",
    ),
    3: (
        "Mảnh Ký Ức #3 — Đêm Căn Bệnh Ập Đến",
        "Khi Lyra mắc lời nguyền héo tàn, Nox đã quỳ suốt bảy đêm trong mưa xin Aether đừng để nàng ra đi. Aether đã xé một nửa linh hồn mình để tạo nên lõi Trái Tim Vĩnh Cửu.",
    ),
    4: (
        "Mảnh Ký Ức #4 — Sự Hy Sinh Thầm Lặng Của Aether",
        "Đêm Trái Tim vỡ, Aether không bị đánh mất ký ức một cách ngẫu nhiên — chính chàng đã TỰ PHONG ẤN ký ức của mình để ngăn bản thân dùng công thức cấm rèn lại Trái Tim lần thứ hai!",
    ),
    5: (
        "Mảnh Ký Ức #5 — Bức Thư Chưa Gửi Của Nox",
        "Dưới Ngai Vàng Hư Vô có bức thư ố vàng Nox viết trước khi mất hết lý trí: 'Aether, nếu ngày nào đó tớ hóa thành quái vật vì không buông bỏ được Lyra... xin cậu hãy là người kết liễu tớ.'",
    ),
}

# Dynamic dialogue reaction depending on whether Aether Freed or Absorbed previous Bosses
MORAL_DARK_REACTION = DialogueLine(
    "Linh Hồn Phản Chiếu",
    None,
    "(Luồng hắc ma lực từ những Ma Chủ bị ngươi HẤP THỤ đang gầm gừ quanh Aether — đối thủ cảm nhận rõ bóng dáng của Nox trong ngươi!)",
)
MORAL_LIGHT_REACTION = DialogueLine(
    "Linh Hồn Phản Chiếu",
    None,
    "(Ánh sáng dịu dàng từ những linh hồn ngươi đã GIẢI THOÁT tỏa ấm quanh Aether — khiến cơn điên loạn trong mắt đối thủ thoáng khựng lại.)",
)

ENDING_1_TRUE_EXTRA = DialogueLine(
    "Người Kể Chuyện (KẾT CỤC CHÂN THỰC)",
    None,
    "Vì ngươi đã GIẢI THOÁT những linh hồn sa ngã và thấu hiểu quá khứ thật sự của Nox, Trái Tim tan biến không còn chút oán khí — một Bình Minh Vĩnh Cửu rực rỡ mở ra cho Aethelgard!",
)
ENDING_2_DARK_EXTRA = DialogueLine(
    "Người Kể Chuyện (KẾT CỤC HẮC ÁM)",
    None,
    "Hấp thụ sức mạnh của các Ma Chủ đã biến Aether thành vị Bạo Chúa Vĩnh Hằng hùng mạnh hơn cả Nox năm xưa — cả thế giới quỳ rạp dưới ngai vàng bất tử tuyệt đối!",
)
