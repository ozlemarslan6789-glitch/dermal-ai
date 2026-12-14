# /gun-bitir
Açıklama: Günü güvenli kapat: test, ilke kapıları, hafıza güncelleme, commit.

1. `pytest -q` çalıştır; hata varsa dur ve önce düzelt.
2. `ruff check .` ve `ruff format .` çalıştır.
3. Bugünkü faz dosyasındaki **ilke kapılarını** (Güvenlik · Performans · UX · Tasarım) tek tek kontrol et.
4. `git status` ile `.env`, `data/dermal.db`, `venv/` dosyalarının **izlenmediğini** doğrula.
5. Faz dosyasındaki bitmiş maddeleri `[x]` yap.
6. `PROJE_HAFIZA.md` içinde “Durum” ve “Son 3 commit mesajı” bölümlerini güncelle.
7. Türkçe, kısa bir commit mesajı öner ve komutu ver.
