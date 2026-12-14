# DERMAL – AI Ana Kuralları (Token Dostu)

## Proje
Genel cilt bakımı/kozmetik içerik **bilgilendirme** uygulaması. Python 3.14 + Streamlit + SQLite + AI API.
Kullanıcı: Python **başlangıç** seviyesinde bir öğrenci. Kodu **açıkla**, küçük adımlarla ilerle.

## Çalışma düzeni (token dostu)
- Oturum başında **yalnızca** `PROJE_HAFIZA.md` ve **aktif** `faz-N.md` dosyasını oku. Diğer faz dosyalarını açma.
- Tek seferde **tek gün / tek dosya**. Tüm projeyi yeniden yazma; yalnızca değişen kısmı ver.
- Her adımda: (1) hangi dosya, (2) kod, (3) satır satır kısa açıklama, (4) test komutu ve beklenen sonuç.
- Test geçmeden sonraki güne geçme. Gün sonunda `PROJE_HAFIZA.md`’yi güncelle, commit mesajı öner.
- Sürüm/paket ekleme: yalnızca `TECH-STACK.md`’deki paketler. Yeni paket gerekirse önce sor.

## Mimari
- Arayüz: `app.py`, `pages/` (yalnızca ekran). İş mantığı: `core/` (saf Python, test edilebilir).
- Veri: `data/*.json` (içerik/ürün), SQLite `data/dermal.db` (git’e girmez).
- Sırlar yalnızca `.env`. Asla koda/loga/ekrana yazma.

## DEĞİŞMEZ KURALLAR
1. Teşhis, hastalık adı, ilaç/doz/tedavi önerisi **yok**. “Tedavi eder/geçirir” dili **yok**; “genellikle/olabilir” dili var.
2. Her sayfada sabit uyarı bandı (`core/ui.py → disclaimer()`).
3. SQL’de **yalnızca parametreli sorgu** (`?`). f-string ile SQL **yok**.
4. Hata durumunda uygulama **çökmez**; kullanıcıya teknik detay gösterilmez.
5. Dil: arayüz Türkçe; kod değişken adları İngilizce; yorumlar Türkçe.

## 4 İlke (ayrıntılı kurallar)
- Güvenlik → `.agents/rules/01-guvenlik.md` (her zaman aktif)
- Performans ve hız → `.agents/rules/02-performans-hiz.md`
- Kullanıcı deneyimi → `.agents/rules/03-kullanici-deneyimi.md`
- Front-end tasarım kalitesi → `.agents/rules/04-frontend-tasarim-kalitesi.md`

## Bitti tanımı (Definition of Done)
Kod çalışıyor · testi var/geçti · 4 ilke kapısı işaretli · `PROJE_HAFIZA.md` güncel · commit atıldı.
