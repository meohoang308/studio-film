# Mẫu Prompt `Google Veo 3.1 - Fast` Khớp Khẩu Hình Tiếng Việt Gốc (`Frames to Video`)

## 1. Cấu Trúc Chuẩn 4 Cơ Chế Khóa Giọng Trực Tiếp Trên Google Flow (`veo_motion_prompt` / `flow_native_video_prompt`)

```text
[Chuyển động máy & diễn xuất sinh động của chủ thể nói] + @VOICE_<CHAR_ID> (<mô tả ngoại hình>) speaks clearly in natural Northern/Southern Vietnamese with [<CHUỖI NEO THANH QUẢN BẤT BIẾN MỌI CẢNH>], [sounding <cảm xúc an toàn — CẤM screaming/shrieking/raspy/khàn>]: "<Nguyên văn câu thoại tiếng Việt ≤ 20 từ>" + [Nếu có nhân vật thứ 2: while the other character (<mô tả ngoại hình>) listens silently with lips sealed] + Clean dry indoor room acoustics, subtle <foley>, strictly no background music, no singing, no subtitles.
```

---

## 2. Bốn Mẫu Góc Máy Đối Thoại Điện Ảnh (`Shot / Reverse-Shot`)

### Mẫu A — Cận Trung Người Tung (`Medium Shot - Vai Tung Nói`)
- **Start Frame (`Nano Banana Pro`):** Gắn `loc_phong_khach` + `nv_bac_ca`.
- **`veo_motion_prompt` (`Veo 3.1 - Fast`):**
  > `Subtle handheld push-in. The 55-year-old man in the cream silk-cotton shirt gestures warmly with his teacup and speaks clearly in natural conversational Vietnamese with a boastful moralizing tone: "Anh em một nhà cả, miếng đất hương hỏa này cứ giao anh giữ giùm cho ấm cúng." Natural living room acoustics, subtle porcelain cup clink, strictly no background music, no subtitles, no on-screen text.`

### Mẫu B — Cận Trung Người Hứng Đáp Trả (`Reverse Medium Shot - Vai Hứng Bóc Mẽ`)
- **Start Frame (`Nano Banana Pro`):** Gắn `loc_phong_khach` + `nv_chau_it`.
- **`veo_motion_prompt` (`Veo 3.1 - Fast`):**
  > `Static 35mm medium close-up. The 24-year-old young man in round glasses looks up from his phone with a completely deadpan unimpressed face and speaks clearly in natural conversational Vietnamese with a flat dry tone: "Dạ ấm lắm bác, ấm tới mức sáng nay bác dẫn cò đất vô đo sân luôn rồi." Natural indoor room acoustics, subtle phone tap sound, strictly no background music, no subtitles, no on-screen text.`

### Mẫu C — Cảnh Đôi Đối Lập (`Two-Shot: 1 Người Nói + 1 Người Khóa Miệng Phản Ứng`)
- **Start Frame (`Nano Banana Pro`):** Gắn `loc_phong_khach` + `nv_chau_it` + `nv_bac_ca`.
- **`veo_motion_prompt` (`Veo 3.1 - Fast`):**
  > `35mm two-shot across the wooden tea table. The young man in glasses slides a printed land-listing photo across the table and speaks clearly in natural conversational Vietnamese: "Hình rao bán chín tỷ sáu số điện thoại bác đứng tên rành rành đây nè." while the older man in the cream shirt listens silently with his lips closed, his eyes widening in sudden disbelief as he freezes mid-motion. Natural room acoustics and paper sliding sound, strictly no background music, no subtitles, no on-screen text.`

### Mẫu D — Đỉnh Treo Cuối Tập (`Cliffhanger Mid-Reveal / Broken Sentence`)
- **Start Frame (`Nano Banana Pro`):** Gắn `loc_phong_khach` + `nv_me_que`.
- **`veo_motion_prompt` (`Veo 3.1 - Fast`):**
  > `Fast dramatic dolly push-in. The 52-year-old woman in a modest floral blouse places an old red land-title book onto the wooden table with steady hands and speaks clearly in firm emotional Vietnamese: "Khoan cãi nhau đã, cuốn sổ đỏ thật bà nội sang tên từ năm ngoái nằm đây nè!" Natural room acoustics, crisp thud of hardcover folder on wood table, strictly no background music, no subtitles, no on-screen text.`
