#!/usr/bin/env node
/**
 * Zero-Cost ($0, 0 API Key) Google AI Studio (Gemini 3.8 Flash TTS) Golden Voice Bank Collector.
 * Connects over Chrome CDP (port 9223) to https://aistudio.google.com/generate-speech
 * and synthesizes studio-clean, 100% pure Northern Vietnamese (Hanoi) multi-emotion WAVs
 * for either quick Audition comparisons (Puck vs Sadachbia, Kore vs Aoede) or 6-8 minute
 * RVC v2 48 kHz training datasets.
 */

import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";

const WORKSPACE_ROOT = process.cwd();
const DEFAULT_SERIES = "dai-chien-chung-cu";

function parseArgs(argv) {
  const out = {
    mode: "audition", // audition | dataset
    cdp: "http://127.0.0.1:9223",
    series: DEFAULT_SERIES,
    chars: null,
    outDir: null,
    force: false,
  };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--mode") out.mode = String(argv[++i] || "audition").toLowerCase();
    else if (a === "--cdp") out.cdp = String(argv[++i] || out.cdp);
    else if (a === "--series") out.series = String(argv[++i] || out.series);
    else if (a === "--chars") out.chars = String(argv[++i] || "").split(",").map((s) => s.trim()).filter(Boolean);
    else if (a === "--out-dir") out.outDir = String(argv[++i] || "");
    else if (a === "--force") out.force = true;
  }
  return out;
}

const NORTH_LOCK =
  "Bắt buộc phát âm 100% chuẩn giọng miền Bắc Hà Nội gốc, tròn vành rõ chữ, phát âm đúng thanh điệu hỏi ngã sắc huyền nặng ngang miền Bắc, tuyệt đối KHÔNG pha giọng miền Nam hay miền Trung.";

// Audition profiles (so user can compare Puck vs Sadachbia and Kore vs Aoede in pure Northern Vietnamese)
const AUDITION_JOBS = [
  {
    id: "MUOP_CAM_Puck_Bac",
    voice: "Puck",
    style: `${NORTH_LOCK} Giọng nam trẻ hoạt hình mèo béo đỏng đảnh, láu cá, lanh chanh, tự mãn, pha chút mỉa mai hài hước, nhịp nói lanh lợi.`,
    text: "Anh Xám nhìn này! Đời mèo phố hết nước chấm, sáng súp thưởng, tối độc chiếm đệm cừu! Ê, khen thật hay khịa đểu thái tử đấy hả thằng hộp giày mặc áo len?! <gasp> Ối mẹ ơi, nó biết bay thật! Cứu thái tử với con Sen ơi!",
  },
  {
    id: "MUOP_CAM_Sadachbia_Bac",
    voice: "Sadachbia",
    style: `${NORTH_LOCK} Giọng nam trẻ hoạt hình mèo béo đỏng đảnh, láu cá, lanh chanh, tự mãn, pha chút mỉa mai hài hước, nhịp nói lanh lợi.`,
    text: "Anh Xám nhìn này! Đời mèo phố hết nước chấm, sáng súp thưởng, tối độc chiếm đệm cừu! Ê, khen thật hay khịa đểu thái tử đấy hả thằng hộp giày mặc áo len?! <gasp> Ối mẹ ơi, nó biết bay thật! Cứu thái tử với con Sen ơi!",
  },
  {
    id: "BA_TRON_Kore_Bac",
    voice: "Kore",
    style: `${NORTH_LOCK} Giọng bà nội miền Bắc 70 tuổi hiền hậu, ấm áp, xởi lởi, có chút ngân nga thương con cháu kiểu bà cụ Hà Nội xưa.`,
    text: "Tới cửa tám lẻ hai rồi Vàng ơi, đứng ngoan bà bấm chuông đừng sủa ầm nhé con. <sigh> Úi giời cái hòm sắt rút ruột mẹ lên tận mây xanh! Xời mấy viên sỏi khô nhạt thếch, bà kho sẵn hộp cá rô đồng tương bần hết nước chấm rồi đây!",
  },
  {
    id: "BA_TRON_Aoede_Bac",
    voice: "Aoede",
    style: `${NORTH_LOCK} Giọng bà nội miền Bắc 70 tuổi hiền hậu, ấm áp, xởi lởi, có chút ngân nga thương con cháu kiểu bà cụ Hà Nội xưa.`,
    text: "Tới cửa tám lẻ hai rồi Vàng ơi, đứng ngoan bà bấm chuông đừng sủa ầm nhé con. <sigh> Úi giời cái hòm sắt rút ruột mẹ lên tận mây xanh! Xời mấy viên sỏi khô nhạt thếch, bà kho sẵn hộp cá rô đồng tương bần hết nước chấm rồi đây!",
  },
  {
    id: "XAM_DAI_CA_Charon_Bac",
    voice: "Charon",
    style: `${NORTH_LOCK} Giọng nam trầm trung niên miền Bắc Hà Nội, lạnh lùng, chậm rãi, tỉnh bơ phũ phàng, cà khịa kiểu đại ca bất cần đời.`,
    text: "Cứ gáy sớm đi em. Bố Còi vừa cất bình gốm, Mẹ Vuông trải chiếu chờ biến rồi. Sinh nhật mày tháng mười một, còn ngoài hành lang vừa có tiếng thang máy dừng kia kìa. Một không cho đội lũy tre làng, đòn khen thật thà lúc nào cũng đau gấp đôi đòn chửi.",
  },
  {
    id: "CAU_VANG_Fenrir_Bac",
    voice: "Fenrir",
    style: `${NORTH_LOCK} Giọng chàng trai quê đồng bằng Bắc Bộ thật thà, chất phác, hồn nhiên, hào sảng, đôi lúc ngơ ngác trầm trồ cực duyên.`,
    text: "Ối giời ơi, nhà trên tỉnh lát gương dưới đất sao cháu soi rõ cả răng khểnh thế này! Áo len với túi bùa Bà Nội đan đấy, chào bác bí ngô đeo yếm biết nói ạ! Ở quê em quả bí tròn cỡ bác là để dành cúng rằm! Ấy bác bí ngô cẩn thận, giống gián đất này sắp xòe cánh bay thẳng vào mặt đấy!",
  },
  {
    id: "ME_VUONG_Zephyr_Bac",
    voice: "Zephyr",
    style: `${NORTH_LOCK} Giọng mẹ trẻ Hà Nội hiện đại 30 tuổi, sáng rõ, nhanh gọn, sắc sảo, dứt khoát và ấm áp khi nói chuyện với mẹ chồng.`,
    text: "Ơ mẹ mới lên ạ! Đường xa thế mà mẹ còn xách cả làn quà quê thơm nức! Mẹ xem nhà sạch bóng thế này, Vàng ăn hạt hữu cơ ba trăm nghìn một túi này mới chuẩn bài, không hề có mùi gì đâu mẹ ạ!",
  },
];

// Rich 6-8 minute multi-emotion Northern Vietnamese training corpus per character (8 chunks x ~45-55s each)
const CHARACTER_PROFILES = {
  MUOP_CAM: {
    voice: "Puck",
    style: `${NORTH_LOCK} Giọng nam trẻ hoạt hình mèo béo đỏng đảnh, láu cá, lanh chanh, tự mãn, pha chút mỉa mai hài hước, nhịp nói lanh lợi.`,
  },
  XAM_DAI_CA: {
    voice: "Charon",
    style: `${NORTH_LOCK} Giọng nam trầm trung niên miền Bắc Hà Nội, lạnh lùng, chậm rãi, tỉnh bơ phũ phàng, cà khịa trầm tĩnh.`,
  },
  CAU_VANG: {
    voice: "Fenrir",
    style: `${NORTH_LOCK} Giọng chàng trai quê miền Bắc thật thà, chất phác, ngơ ngác, nhiệt tình hào sảng, lễ phép nhưng vô tình gây hài.`,
  },
  BA_TRON: {
    voice: "Kore",
    style: `${NORTH_LOCK} Giọng bà nội miền Bắc 70 tuổi hiền hậu, ấm áp, xởi lởi, có chút ngân nga thương con cháu kiểu bà cụ đồng bằng Bắc Bộ.`,
  },
  ME_VUONG: {
    voice: "Zephyr",
    style: `${NORTH_LOCK} Giọng phụ nữ trẻ Hà Nội hiện đại 30 tuổi, sáng rõ, sắc sảo, nói năng mạch lạc nhanh gọn, dứt khoát nhưng lễ phép yêu gia đình.`,
  },
  BO_COI: {
    voice: "Orus",
    style: `${NORTH_LOCK} Giọng ông bố trẻ Hà Nội hiền lành, hơi rụt rè sợ vợ, ngập ngừng lúng túng chột dạ nhưng chân thành dễ mến.`,
  },
  CUC_BOT: {
    voice: "Leda",
    style: `${NORTH_LOCK} Giọng em bé tập nói nhỏ xíu trong trẻo, líu lo, ngây thơ hồn nhiên, vui tươi ngọt ngào kiểu bé Hà Nội.`,
  },
  GA_NHON: {
    voice: "Algenib",
    style: `${NORTH_LOCK} Giọng hàng xóm trung niên miền Bắc phông bạt, lươn lẹo, khoe mẽ sang chảnh rởm, giọng sắc và đầy kịch tính hài hước.`,
  },
};

// 8 phonetically-rich Northern Vietnamese monologue chunks covering all 6 tones (ngang/huyền/sắc/hỏi/ngã/nặng),
// consonants (tr/ch, s/x, r/d/gi, l/n), and varied emotions (banter, laugh, whisper, gasp, argument, excitement).
const TRAINING_CHUNKS = [
  {
    tag: "01_banter_morning",
    styleNote: "Nhịp nói đời thường tự nhiên, tươi vui, hào hứng buổi sáng.",
    text: "Sáng sớm nắng vàng ươm rọi qua ô cửa kính tầng tám, gió thổi nhẹ qua giàn cây xanh ngoài ban công mát rượi cả căn hộ. Nói thật chứ sống ở cái chung cư này vui còn hơn trẩy hội đầu xuân! Mới bảy giờ sáng thôi mà dưới sân đã nghe tiếng bà con tập thể dục, tiếng xe đẩy giao hàng lộc cộc ngoài hành lang, rồi mùi phở bò tái chín thoang thoảng từ nhà hàng xóm bay sang thơm nức mũi. Chẳng hiểu sao cứ đến cuối tuần là nhà tám lẻ hai lại có chuyện dở khóc dở cười. Người thì lo dọn dẹp phòng khách cho sạch bóng như gương, kẻ thì lăm le ôm bát hạt hữu cơ ngồi canh chừng từng góc thảm lông cừu. Thế mới bảo, ở chung một mái nhà mà mỗi đứa một tính nết thì ngày nào cũng thành sân khấu hài kịch!",
  },
  {
    tag: "02_teasing_sassy",
    styleNote: "Giọng cà khịa, châm chọc hài hước, lên xuống ngữ điệu sắc nét, pha chút cười khẩy.",
    text: "<laugh> Xời ơi, nghe mà buồn cười rớt cả hàm! Tưởng thế nào, hóa ra chỉ được cái võ mồm là giỏi nhất khu chung cư này thôi à? Đứng chống nạnh oai phong lẫm liệt như thái tử vi hành, thế mà mới thấy bóng con gián đất bò lổm ngổm qua mép bát đã nhảy dựng lên tận nóc tủ lạnh! Này nhé, đừng có mà đứng đấy bĩu môi vênh mặt lên với nhau, ở đây ai lạ gì cái nết sáng ăn súp thưởng, trưa ngủ chổng vó trên đệm êm, tối lại bày trò đổ lỗi cho người khác. Muốn làm anh cả tầng tám thì ít ra cũng phải biết giữ bình tĩnh khi gặp biến, chứ cứ hơi tí lại cuống quýt kêu cứu con Sen thì mất hết uy tín rồi còn đâu nữa!",
  },
  {
    tag: "03_whisper_scheme",
    styleNote: "Giọng hạ thấp thì thầm bí mật, rón rén bày mưu nhưng vẫn rõ chữ, sắc thái tinh quái.",
    text: "Suỵt! Nói khẽ thôi, kẻo người trong bếp nghe thấy bây giờ! Nhìn kỹ góc kệ gỗ bên phải kia kìa, cạnh bức vách gạch bông đỏ ấy, cái bình gốm xanh cổ rạn mà Bố Còi nâng như nâng trứng hồi tuần trước vẫn nằm nguyên ở đó. Hôm qua lúc cả nhà đi vắng, có tiếng giấy sột soạt kỳ lạ lắm, nghe cứ như ai giấu tờ giấy gấp hình trái tim hay mấy tờ tiền xanh bên trong vậy. Khoan đã, đừng có chạm tay vào vội! Nhỡ nó rơi choang một cái vỡ tan tành ra sàn gỗ thì cả hai đứa ra bến xe nằm ngắm sao đêm luôn đấy. Cứ đứng im quan sát từng bước chân, chờ thời cơ chín muồi rồi tính tiếp, tuyệt đối không được manh động lúc này!",
  },
  {
    tag: "04_shock_panic_comedy",
    styleNote: "Giọng bất ngờ cao trào, hoảng hốt hài hước, nhịp nhanh gấp gáp đầy năng lượng.",
    text: "<gasp> Ối giời ơi! Cẩn thận phía trước kìa! Đứng yên đừng nhúc nhích, nó đang rung râu chuẩn bị xòe cánh rồi đấy! Không đùa đâu, giống gián cánh ngoài hành lang mùa nồm này nó bay thẳng vào mặt chứ không chịu chạy vòng quanh sàn nhà đâu! Ái chà chà, tránh sang một bên mau lên! Chết dở rồi, cái làn mây đựng hũ cá rô đồng kho tương bần sắp nghiêng sang mép bàn ăn kìa! Nhanh tay đỡ lấy kẻo nước mắm tương bần đổ lênh láng ra chiếc khăn trải bàn màu kem mới giặt! <gasp> Thôi xong rồi, nó bay vù qua ngay trước mũi, cứu tôi với mọi người ơi, chạy ngay ra phòng khách đóng chặt cửa lại!",
  },
  {
    tag: "05_warm_heartfelt",
    styleNote: "Giọng ấm áp, tình cảm, chân thành, nhịp chậm rãi dễ nghe, tròn vành rõ chữ.",
    text: "Nói đi cũng phải nói lại, tuy suốt ngày trêu chọc cãi cọ nhau chí chóe như chó với mèo, nhưng lúc gặp chuyện khó khăn thì cả nhà vẫn luôn thương yêu đùm bọc nhau hết lòng. Quà quê bà nội xách từ dưới làng lên chẳng có gì cao sang đắt đỏ, chỉ là mấy gói bánh nếp thơm mùi lá dong, cân gạo tám mới gặt đầu mùa, với hũ cá rô đồng kho kỹ cùng tương bần đậm đà hương vị đồng quê. Nhìn mâm cơm nóng hổi nghi ngút khói dưới ánh đèn vàng ấm áp trong căn bếp nhỏ, tự nhiên thấy mọi mệt mỏi bon chen ngoài phố xá ồn ào tan biến sạch sẽ. Hạnh phúc đôi khi đơn giản chỉ là tiếng cười giòn tan quanh chiếc bàn gỗ sồi mỗi buổi tối sum vầy.",
  },
  {
    tag: "06_six_tones_articulation",
    styleNote: "Giọng kể chuyện sinh động, phát âm cực chuẩn đầy đủ sáu thanh điệu miền Bắc: hỏi, ngã, sắc, huyền, nặng, ngang.",
    text: "Hôm nay trời Hà Nội se lạnh, nắng nhẹ hanh hao trải dài khắp ngõ nhỏ phố cổ. Mấy bác hàng xóm rủ nhau đi chợ sớm mua bưởi Diễn, cốm Làng Vòng, chả rươi, và ít rau muống chẻ về nấu canh sấu chua. Trên tầng tám, cậu nhóc mặc áo len đỏ cứ ngẩn ngơ ngắm nghía dãy hành lang lát gạch sáng bóng, miệng lẩm bẩm đếm từng cánh cửa gỗ đánh số từ tám lẻ một đến tám lẻ chín. Quả bí ngô tròn vo màu cam rực rỡ đặt ngay ngắn giữa thảm, cạnh chiếc ghế đẩu gỗ ba chân vững chãi. Mọi âm thanh nhỏ nhất như tiếng chuông thang máy kêu kính coong, tiếng dép tổ ong lẹt xẹt, hay tiếng hạt khô rơi lách tách vào bát inox đều nghe vang rõ mồn một.",
  },
  {
    tag: "07_argument_fast_banter",
    styleNote: "Giọng tranh luận qua lại sắc bén, ăn miếng trả miếng nhanh nhạy, dứt khoát và đầy cá tính.",
    text: "Khoan đã nào! Ai cho phép đứng giữa nhà mà phán như đúng rồi thế hả? Đừng tưởng mặc bộ đồ bảnh bao, đeo thêm chiếc kính râm đen trên trán là muốn nói gì thì nói nhé! Ba trăm nghìn một túi hạt hữu cơ nhập khẩu chứ có phải lá đa ngoài đầu ngõ đâu mà chê khô như ngói vỡ! Đấy, nhìn kỹ xem, hạt thơm lừng, giòn rụm, dinh dưỡng cân bằng từ đầu đến đuôi, ăn vào lông mượt bóng loáng ai nhìn cũng phải trầm trồ. Còn bên kia cứ khăng khăng đòi đổi sang cơm nguội chan nước cá kho thì đến lúc bụng tròn như quả dưa hấu lăn lông lốc trên sàn nhà đừng có mà kêu trời nhé! Nói có sách, mách có chứng, sai đâu sửa đấy chứ không cãi cùn được đâu!",
  },
  {
    tag: "08_laugh_sigh_expressive",
    styleNote: "Giọng biểu cảm phong phú, có tiếng cười sảng khoái, tiếng thở dài nhẹ nhàng và nhấn nhá kịch tính.",
    text: "<sigh> Thở dài một hơi mà thấy nhẹ cả người! <laugh> Nghĩ lại cảnh lúc nãy ở cửa tám lẻ hai mà không nhịn nổi cười. Một đứa thì đứng khoanh tay mặt vênh váo ra vẻ quý tộc tầng tám, một đứa thì ngây thơ hồn nhiên khen thật lòng một câu làm đối phương đứng hình mất năm giây không kịp phản ứng! Đúng là vỏ quýt dày có móng tay nhọn, gừng càng già càng cay, mà khách quê lên phố càng thật thà thì đòn phản công lại càng thấm thía gấp bội phần. Thôi được rồi, hiệp một tạm hòa nhau ở đây nhé, tối nay trăng lên cao ngoài ban công chắc chắn còn lắm trò bất ngờ thú vị chờ phía trước, cứ chuẩn bị tinh thần mà đón xem tập tiếp theo!",
  },
  {
    tag: "09_snappy_roast_bursts",
    styleNote: "Nhịp câu siêu ngắn, gắt nhịp, đối đáp ăn miếng trả miếng nhanh như chớp, lên giọng chanh chua hài hước.",
    text: "Ơ hay! Đứng lại ngay! Ai cho bước qua mép thảm? Nhìn kỹ mặt đi nhé! <laugh> Cười cái gì mà cười? Tưởng mặc cái áo len đỏ là oai lắm hả? Xời! Quê mùa quá đi mất! Này, nói nhỏ thôi không lại ăn dép bây giờ! Thôi thôi, xin lỗi nhé, đùa tý làm gì căng thế? Ôi giời ơi, mặt đỏ tía tai lên rồi kìa! Nín ngay! Không cãi nữa! Đứng im đấy chờ phân xử! Chết chưa, bị bắt quả tang tại trận rồi nhé! Hứ, đáng đời lắm!",
  },
  {
    tag: "10_shock_gasp_rapid",
    styleNote: "Giọng giật mình thon thót, cao độ F0 nhảy vọt mạnh, nhịp nhanh dồn dập đầy kịch tính hoạt hình.",
    text: "<gasp> Ấy khoan! Đừng đụng vào! Vỡ bây giờ! <gasp> Trời đất ơi, nó rung râu kìa! Né sang trái! Nhanh lên! Chạy ngay đi còn đứng ngây ra đấy à? Ối mẹ ơi, bay thẳng vào mặt rồi! Cứu với! Ai mở cửa giúp cái! Đập nó đi! Đừng để nó đậu lên đĩa cá kho! Á! Suýt nữa thì ngã chổng vó! <gasp> Thở không ra hơi nữa rồi! Tim đập thình thịch như trống hội! Hú hồn chim én, may mà tránh kịp trong gang tấc!",
  },
  {
    tag: "11_pout_whine_sulk",
    styleNote: "Giọng rên dỗi, hờn mát nũng nịu, kéo dài nguyên âm cuối đầy biểu cảm trẻ con hài hước.",
    text: "<sigh> Thôi mặc kệ đấy! Không thèm nói chuyện nữa đâu! Lúc nào cũng bênh người mới, chẳng ai thương thái tử cả! Hứ! Bát súp thưởng thì cắt mất nửa, đệm lông cừu cũng bắt nhường một góc! Khổ thân tôi quá đi mất! Này, có nghe thấy người ta đang dỗi không thế hả? Đứng đấy mà cười trêu nữa là bỏ ra ban công ngồi ngắm mây luôn bây giờ! Không thèm ăn hạt khô đâu! Nhạt thếch à! Trả lại sự công bằng cho tôi ngay đi mà!",
  },
  {
    tag: "12_northern_hoi_nga_nang",
    styleNote: "Nhấn cực chuẩn, sắc nét các thanh hỏi, ngã, nặng miền Bắc Hà Nội gốc trong các câu đối thoại ngắn linh hoạt.",
    text: "Hỏi thật nhé, nghĩ kỹ chưa đấy? Cãi nữa là ngã lăn kềnh ra sàn gỗ bây giờ! Bãi cỏ ẩm ướt, ngõ nhỏ rẽ phải, chỗ cũ vẫn để sẵn hũ mắm tép chưng thịt mỡ! Ừ nhỉ, sao bỗng dưng lạnh gáy thế này? Đừng có mà giỡn mặt với lão đại tầng tám! Nhỡ mồm lỡ miệng nói bậy một câu là hỏng bét cả kế hoạch! Giữ vững tinh thần, nghĩ cho thấu đáo, nói năng nhỏ nhẹ lễ phép kẻo bị mắng oan nhé!",
  },
  {
    tag: "13_scoff_mock_sarcasm",
    styleNote: "Giọng cười khẩy mỉa mai, khinh khỉnh châm biếm cực gắt, nhịp ngắt nghỉ sắc lẹm.",
    text: "<laugh> Ha! Nghe hài hước ghê chưa! Quý tộc tầng tám cơ đấy! Săn mồi số một cơ đấy! Thế ai vừa hét toáng lên vì con gián bé tẹo? <laugh> Ôi trời, đỉnh cao võ học quá cơ! Ba trăm cành một túi sỏi khô mà cũng khen ngon cho được! Quả là tầm nhìn vũ trụ! Nhường hết cho bác ăn cả bát cho mau lớn nhé! Em xin kiếu, bụng em chỉ quen cá rô đồng kho tương bần thôi! Đứng hình rồi chứ gì? Cứng họng luôn rồi chứ gì? Một không, ghi sổ nhé!",
  },
  {
    tag: "14_whisper_urgent_plan",
    styleNote: "Giọng thì thầm gấp gáp, rón rén căng thẳng nhưng rõ từng phụ âm, đôi lúc bật tiếng suỵt khẽ.",
    text: "Suỵt! Im lặng ngay! Có tiếng bước chân ngoài hành lang! Nép sát vào gầm ghế sofa đi! Nhìn kìa, tay nắm cửa đang xoay nhẹ! Khoan, đừng thở mạnh! Cái bình gốm trên kệ gỗ vẫn còn nguyên chứ? May quá, không xê dịch phân nào! Đợi đèn phòng bếp tắt hẳn rồi mình lẻn ra kiểm tra tờ giấy vàng nhé! Nhớ đấy, đi nhón chân thôi, lỡ vấp vào chiếc ghế đẩu là lộ sạch bách! Ba, hai, một... đi thôi!",
  },
  {
    tag: "15_bright_innocent_cheer",
    styleNote: "Giọng vui tươi rạng rỡ, ngây thơ nhiệt tình, độ cao sáng bật tràn đầy năng lượng tích cực.",
    text: "Oa! Đẹp quá đi mất thôi! Sàn gỗ bóng loáng soi gương được luôn này! Chào bác ạ! Chào cả nhà buổi sáng vui vẻ nhé! <laugh> Tuyệt vời ông mặt trời! Quà quê ngon hết sảy luôn! Ăn thử miếng bánh nếp này đi, dẻo thơm mùi lá dong lắm đấy! Hoan hô! Cả nhà mình cùng sum vầy thế này thích quá! Cảm ơn nhiều lắm ạ! Hôm nay nhất định sẽ là một ngày siêu vui, đầy ắp tiếng cười giòn tan ở căn hộ tám lẻ hai!",
  },
  {
    tag: "16_shout_command_bossy",
    styleNote: "Giọng quát ra lệnh dứt khoát, uy quyền hài hước, lực hơi khỏe, âm lượng và cao độ bật mạnh.",
    text: "Nghiêm! Xếp hàng ngay ngắn lại hết cho tôi! Bỏ ngay chiếc dép tổ ong màu hồng xuống! Ai cho phép nhảy lên mặt bàn ăn hả? Xuống sàn lập tức! Nói không nghe là tối nay nhịn cơm cả đôi đấy nhé! Đứng sang bên trái! Quay mặt vào nhau! Nhìn thẳng vào mắt đối phương mà xin lỗi đàng hoàng xem nào! Không được lườm nguýt! Không được càu nhàu! Nghe rõ lệnh chưa? Rõ rồi thì bắt tay làm hòa ngay lập tức!",
  },
  {
    tag: "17_stammer_guilty_panic",
    styleNote: "Giọng lắp bắp chột dạ, ấp úng biện minh đầy tội lỗi hài hước, nhịp ngắt quãng bất ngờ.",
    text: "Ơ... ờ... cái này... không phải như mọi người nghĩ đâu ạ! Thật mà! Chỉ là... lúc nãy đi ngang qua kệ TV, tự nhiên cái bình nó... nó hơi nghiêng một xíu thôi! Chứ tuyệt đối không hề có ý định lục lọi hay giấu quỹ đen gì đâu nhé! <gasp> Ấy khoan, đừng nhìn chằm chằm thế chứ, chột dạ quá đi mất! Thôi được rồi, khai thật, khai hết sạch luôn đây! Là do thấy tờ giấy màu xanh thò ra nên tò mò ngó thử đúng một giây thôi mà!",
  },
  {
    tag: "18_sibilant_clean_banter",
    styleNote: "Đối đáp nhanh rõ phụ âm gió tiếng Việt miền Bắc (s, x, ch, tr, r, d, gi) sạch mượt, giàu nhạc tính đời thường.",
    text: "Sáng sớm sương xuống se lạnh, xóm nhỏ xôn xao chuyện chiếc xe đẩy chở rổ chả rươi! Trời trong xanh, chim chóc ríu rít trên giàn hoa giấy ngoài sân thượng. Chờ chút nhé, rót chén trà sen nóng cho ấm bụng đã rồi ta trò chuyện tiếp! Chuyện lớn chuyện nhỏ gì cũng giải quyết gọn gàng sạch sẽ trong sáng nay! <laugh> Xong xuôi rồi nhé, sảng khoái quá đi mất! Hẹn gặp lại ở màn đối đầu kịch tính tập sau!",
  },
];

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

async function selectVoice(page, voiceName) {
  // Dismiss any lingering CDK modal/backdrop before clicking voice picker
  for (let k = 0; k < 3; k++) {
    const hasBackdrop = await page.locator(".cdk-overlay-backdrop-showing").count().catch(() => 0);
    if (!hasBackdrop) break;
    await page.keyboard.press("Escape").catch(() => {});
    await sleep(350);
    const closeBtn = page.locator(".cdk-overlay-pane button:has-text('close'), .cdk-overlay-pane button[aria-label*='Close'], .cdk-overlay-pane button:has-text('Dismiss'), .cdk-overlay-pane button:has-text('Got it')").first();
    if ((await closeBtn.count()) > 0) await closeBtn.click({ force: true }).catch(() => {});
    await sleep(300);
  }
  const vs = page.locator("button[aria-label='Open voice settings'], button:has-text('Speaker 1 -')").first();
  await vs.click();
  await sleep(900);

  const sinp = page.locator(".cdk-overlay-pane input").first();
  if ((await sinp.count()) > 0) {
    await sinp.fill("");
    await sleep(200);
    await sinp.fill(voiceName);
    await sleep(700);
  }

  // Click the exact voice entry inside the overlay pane
  const clicked = await page.evaluate((target) => {
    const pane = document.querySelector(".cdk-overlay-pane");
    if (!pane) return false;
    const candidates = Array.from(pane.querySelectorAll("div, button, li, span"));
    // Find the smallest element whose exact trimmed text matches target, then click its clickable row
    const exact = candidates.find((el) => (el.innerText || "").trim() === target);
    if (exact) {
      const clickable = exact.closest("button, [role='option'], [role='listitem'], .voice-card, .mat-mdc-list-item") || exact.parentElement || exact;
      clickable.click();
      return true;
    }
    return false;
  }, voiceName);

  if (!clicked) {
    await page.locator(`.cdk-overlay-pane >> text="${voiceName}"`).first().click();
  }
  await sleep(700);
  await page.keyboard.press("Escape").catch(() => {});
  await sleep(400);

  // Verify speaker button reflects selected voice
  const label = await page.locator("button:has-text('Speaker 1 -')").first().innerText().catch(() => "");
  return label.replace(/\s+/g, " ").trim();
}

async function setStyle(page, styleText) {
  const styleBtn = page.locator("button:has-text('Style')").first();
  if ((await styleBtn.count()) === 0) return;
  await styleBtn.click();
  await sleep(600);
  const styleTa = page.locator(".cdk-overlay-pane textarea[aria-label='Describe the voice style'], .cdk-overlay-pane textarea").first();
  if ((await styleTa.count()) > 0) {
    await styleTa.fill(styleText);
    await sleep(300);
  }
  await page.keyboard.press("Escape").catch(() => {});
  await sleep(300);
}

async function synthesizeAndDownload(page, voiceName, styleText, speechText, outWavPath) {
  const curLabel = await selectVoice(page, voiceName);
  await setStyle(page, styleText);

  const ta = page.locator("textarea[aria-label='Speech block text']").first();
  await ta.fill(speechText);
  await sleep(350);

  // Remember previous audio src so we wait for a genuinely NEW completed synthesis
  const prevSrcLen = await page.evaluate(() => {
    const a = document.querySelector("audio");
    return a && a.src ? a.src.length : 0;
  });

  // Trigger Run
  const runBtn = page.locator("button:has-text('Run')").last();
  await runBtn.click();
  await sleep(1500);

  // Wait until Run button is back (not "Stop") AND download button is enabled & visible
  let ready = false;
  for (let i = 0; i < 90; i++) {
    const state = await page.evaluate(() => {
      const btns = Array.from(document.querySelectorAll("button"));
      const isStopping = btns.some((b) => /\bStop\b/i.test((b.innerText || "").trim()) && b.offsetParent !== null);
      const dlBtn = btns.find((b) => /download/i.test((b.innerText || b.getAttribute("aria-label") || "").trim()) && !b.disabled && b.offsetParent !== null);
      const runReady = btns.some((b) => /\bRun\b/i.test((b.innerText || "").trim()) && !b.disabled && b.offsetParent !== null);
      const aud = document.querySelector("audio");
      const dur = aud && isFinite(aud.duration) ? aud.duration : 0;
      const srcLen = aud && aud.src ? aud.src.length : 0;
      return { isStopping, hasDl: !!dlBtn, runReady, dur, srcLen };
    });
    if (!state.isStopping && state.hasDl && state.runReady && i >= 2) {
      ready = true;
      break;
    }
    await sleep(1000);
  }
  if (!ready) {
    throw new Error(`Timed out waiting for AI Studio TTS completion for ${voiceName}`);
  }
  await sleep(800);

  // Download via Playwright download event on the download button
  const dlBtn = page.locator("button:has-text('download'), button[aria-label*='Download']").last();
  const dlPromise = page.waitForEvent("download", { timeout: 25000 }).catch(() => null);
  await dlBtn.click();
  const dl = await dlPromise;
  fs.mkdirSync(path.dirname(outWavPath), { recursive: true });
  if (dl) {
    await dl.saveAs(outWavPath);
    const sz = fs.statSync(outWavPath).size;
    if (sz > 10000) {
      return { sizeBytes: sz, voiceLabel: curLabel };
    }
  }
  // Fallback: extract audio data URL directly
  const b64 = await page.evaluate(async () => {
    const a = document.querySelector("audio");
    if (!a || !a.src) return null;
    if (a.src.startsWith("data:")) return a.src.split(",")[1];
    const r = await fetch(a.src);
    const buf = await r.arrayBuffer();
    let bin = "";
    const bytes = new Uint8Array(buf);
    for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin);
  });
  if (!b64) throw new Error(`Download failed and no <audio> src found for ${voiceName}`);
  const rawBuf = Buffer.from(b64, "base64");
  fs.writeFileSync(outWavPath, rawBuf);
  return { sizeBytes: rawBuf.length, voiceLabel: curLabel };
}

async function main() {
  const cli = parseArgs(process.argv);
  const vr = await (await fetch(`${cli.cdp}/json/version`)).json();
  const browser = await chromium.connectOverCDP(vr.webSocketDebuggerUrl);
  const ctx = browser.contexts()[0];
  let page = ctx.pages().find((p) => p.url().includes("aistudio.google.com/generate-speech"));
  if (!page) {
    page = await ctx.newPage();
    await page.goto("https://aistudio.google.com/generate-speech", { waitUntil: "domcontentloaded", timeout: 45000 });
    await sleep(4000);
  }
  // Ensure we're inside the speech dialog editor
  const createBtn = page.locator("text=Create new dialog").first();
  if ((await createBtn.count()) > 0 && (await createBtn.isVisible().catch(() => false))) {
    await createBtn.click();
    await sleep(2500);
  }

  if (cli.mode === "audition") {
    const outDir =
      cli.outDir ||
      path.join(WORKSPACE_ROOT, "series", cli.series, "assets", "voice_samples", "audition_northern_3_8");
    fs.mkdirSync(outDir, { recursive: true });
    const jobs = cli.chars
      ? AUDITION_JOBS.filter((j) => cli.chars.some((c) => j.id.toUpperCase().includes(c.toUpperCase())))
      : AUDITION_JOBS;

    console.log(`🎙 Collecting ${jobs.length} Northern Vietnamese audition clips via Gemini 3.8 Flash TTS ($0)...`);
    for (let idx = 0; idx < jobs.length; idx++) {
      const job = jobs[idx];
      const outPath = path.join(outDir, `${job.id}.wav`);
      if (!cli.force && fs.existsSync(outPath) && fs.statSync(outPath).size > 20000) {
        console.log(`  ↷ [${idx + 1}/${jobs.length}] Cached: ${path.basename(outPath)}`);
        continue;
      }
      console.log(`  ▶ [${idx + 1}/${jobs.length}] ${job.id} (voice=${job.voice})...`);
      const res = await synthesizeAndDownload(page, job.voice, job.style, job.text, outPath);
      console.log(`  ✔ Saved ${(res.sizeBytes / 1024).toFixed(1)} KB -> ${outPath} [${res.voiceLabel}]`);
      await sleep(1200);
    }
  } else if (cli.mode === "dataset") {
    const baseDir =
      cli.outDir ||
      path.join(WORKSPACE_ROOT, "series", cli.series, "assets", "audio_bank", "golden_rvc_dataset");
    const targetChars = cli.chars || ["XAM_DAI_CA", "CAU_VANG", "ME_VUONG"];
    console.log(`🎙 Collecting 6-8 min Northern Vietnamese RVC v2 Golden Bank for: ${targetChars.join(", ")} ($0)...`);

    for (const chKey of targetChars) {
      const prof = CHARACTER_PROFILES[chKey];
      if (!prof) {
        console.warn(`  ⚠ Unknown character profile '${chKey}' (available: ${Object.keys(CHARACTER_PROFILES).join(", ")})`);
        continue;
      }
      const charDir = path.join(baseDir, chKey);
      fs.mkdirSync(charDir, { recursive: true });
      for (let i = 0; i < TRAINING_CHUNKS.length; i++) {
        const chunk = TRAINING_CHUNKS[i];
        const outPath = path.join(charDir, `${chKey}_${chunk.tag}.wav`);
        if (!cli.force && fs.existsSync(outPath) && fs.statSync(outPath).size > 100000) {
          console.log(`  ↷ [${chKey}] [${i + 1}/${TRAINING_CHUNKS.length}] Cached ${path.basename(outPath)}`);
          continue;
        }
        const combinedStyle = `${prof.style} ${chunk.styleNote}`;
        console.log(`  ▶ [${chKey}] [${i + 1}/${TRAINING_CHUNKS.length}] ${chunk.tag} (voice=${prof.voice})...`);
        let ok = false;
        for (let attempt = 1; attempt <= 2; attempt++) {
          try {
            const res = await synthesizeAndDownload(page, prof.voice, combinedStyle, chunk.text, outPath);
            console.log(`  ✔ [${chKey}] Saved ${(res.sizeBytes / 1024).toFixed(1)} KB -> ${path.basename(outPath)}`);
            ok = true;
            break;
          } catch (err) {
            console.warn(`  ⚠ [${chKey}] ${chunk.tag} attempt ${attempt} failed: ${err.message}`);
            await sleep(2500);
          }
        }
        if (!ok) console.error(`  ✘ [${chKey}] Skipped ${chunk.tag} after 2 attempts.`);
        await sleep(1500);
      }
    }
  }

  await browser.close();
  console.log("✔ AI Studio Golden Voice Bank collection finished.");
}

main().catch((err) => {
  console.error("FATAL:", err);
  process.exit(1);
});
