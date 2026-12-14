---
trigger: glob
globs: "app.py, pages/*.py, core/ui.py"
description: "DERMAL kullanıcı deneyimi kuralları."
---
# 03 – KULLANICI DENEYİMİ (UX)
- Her sayfada sabit uyarı bandı (`disclaimer()`).
- Her işlem için 4 durum: boş yönlendirme (`empty_state`), yükleniyor (`spinner`), başarı + sonraki adım, anlaşılır hata.
- Şeffaflık: "Neden önerildi?" ve "Skor nasıl hesaplandı?" açıklamaları.
