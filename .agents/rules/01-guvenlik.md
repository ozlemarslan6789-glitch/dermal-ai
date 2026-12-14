---
trigger: always_on
description: "DERMAL güvenlik kuralları: parola, SQL, girdi doğrulama, AI/prompt injection, fotoğraf, KVKK ruhu, tıbbi güvenlik."
---
# 01 – GÜVENLİK
- Sırlar yalnızca `.env` dosyasında tutulur; asla loga/ekrana/git'e yazılmaz.
- Parola: `bcrypt` (rounds=12), UTF-8 en fazla 72 bayt. Tek tip giriş hatası ("E-posta veya parola hatalı."), 5 yanlış denemede 5 dk kilit.
- SQL: yalnızca parametreli sorgular (`?`). Her sorguda `WHERE user_id = ?` ve `PRAGMA foreign_keys = ON`.
- Girdi sınırları: e-posta ≤ 254, ad ≤ 60, INCI listesi ≤ 3000, sohbet mesajı ≤ 500 karakter.
- AI ve Fotoğraf: sabit sistem promptu, kırmızı bayrak ve prompt injection ön filtresi, EXIF temizleme, diske görsel yazmama, tıbbi teşhis/ilaç önerisi yasağı.
