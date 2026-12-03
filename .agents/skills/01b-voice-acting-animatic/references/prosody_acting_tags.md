# Vietnamese Prosody Tagging Guide for Gemini Native Audio TTS

When prompting `gemini-2.5-flash-preview-tts` (or ElevenLabs v2), wrap performance guidance in the style prefix while preserving exact Vietnamese tonal marks in the transcript:

| Comedic Beat | Style Prefix for `gemini-tts` | Text Punctuation Pattern |
| :--- | :--- | :--- |
| **Thảo mai thăm dò** (Fake polite probe) | `Speak in a sweet, overly polite Vietnamese neighbor tone with a subtle judgmental pause:` | `"Ủa bác ơi... dạo này tầng mình có mùi gì lạ lắm nha..."` |
| **Đá xéo cà khịa** (Deadpan sarcasm) | `Speak in a dry, deadpan, unhurried sarcastic Vietnamese tone, crisp consonants:` | `"À thế à... để em mở lại camera lúc sáu rưỡi sáng xem sao nhỉ."` |
| **Chột dạ lấp liếm** (Guilty stammer) | `Speak with a brief startled pause, slightly rushed defensive tone:` | `"Ơ... cái hộp đấy... là đồ khuyến mãi thôi mà!"` |
| **Tổ trưởng nghiêm trọng hóa** (Mock-detective authority) | `Speak like an overly serious neighborhood committee chief announcing a state secret:` | `"Yêu cầu toàn thể tầng tám... giữ nguyên hiện trường!"` |
