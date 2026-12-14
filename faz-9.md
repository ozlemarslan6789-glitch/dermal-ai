# FAZ 9 – Profil Ayarları ve Premium Üyelik Ekranı

**Amaç:** Kullanıcının hesap ayarlarını (görünen ad, parola değiştirme, veri dışa aktarma, kalıcı hesap silme) yönetebileceği Profil Ayarları ekranı ile Ücretsiz ve Premium üyelik özelliklerini/kotalarını sunan Premium Üyelik ekranını tamamlamak.
**Önkoşul:** Faz 8 bitti · **Çıktı:** Profil Ayarları ve Premium Üyelik ekranları çalışır, plan kotaları uygulanır.
**Oku:** `01-guvenlik.md`, `03-kullanici-deneyimi.md`, `04-frontend-tasarim-kalitesi.md`

## Gün 1 – Hesap Yönetimi ve Üyelik Planı Mantığı
Dosyalar: `core/account.py`, `tests/test_account.py`
- [ ] **F9-G1-1** `core/account.py`:
  - `update_display_name(user_id, new_name)` (`clean_text(≤ 60)`).
  - `change_password(user_id, current_password, new_password)` (mevcut parola doğrulama + `valid_password` 8–72 bayt kontrolü + yeni bcrypt hash).
  - `export_user_data(user_id) -> dict` (KVKK/şeffaflık ruhu: kullanıcının profil, test, analiz ve rutin kayıtlarını JSON olarak indirme).
  - `delete_user_account(user_id, password)` (parola onayı sonrası `DELETE FROM users WHERE id = ?` → `ON DELETE CASCADE` ile tüm bağlı tablolar silinir).
- [ ] **F9-G1-2** Üyelik Planı ve Kota Yönetimi (`get_plan_limits(plan)`):
  - **Ücretsiz Plan (`free`):** Günlük 3 AI sohbet mesajı, haftalık 1 fotoğraf analizi, sınırsız cilt testi ve INCI içerik analizi, temel sabah/akşam rutini.
  - **Premium Plan (`premium` — Demo/Simülasyon Aktivasyonu):** Günlük 50 AI sohbet mesajı, sınırsız fotoğraf analizi, gelişmiş haftalık rutin & değer analizi dışa aktarımı, öncelikli yanıt. *(Not: Ödeme altyapısı yerine akademik proje/demo amaçlı simülasyon geçişi sunulur.)*
- [ ] **F9-G1-3** `tests/test_account.py` (≥ 6 test): parola değiştirme, yanlış parolayla hesap silme reddi, silme sonrası tüm alt tablolarda 0 kayıt kalması, plan limit kontrolü.
- **Test:** `pytest -q tests/test_account.py` yeşil.

## Gün 2 – Profil Ayarları Ekranı
Dosya: `pages/7_Profil_Ayarlar.py`
- [ ] **F9-G2-1** `require_login()`, `page_header("Profil ve Hesap Ayarları", "Hesap bilgilerini, güvenlik tercihlerini ve verilerini yönet")`, `disclaimer()`.
- [ ] **F9-G2-2** 3 düzenli bölüm:
  1. **Hesap Bilgileri:** E-posta (salt okunur), görünen ad güncelleme formu, aktif üyelik rozeti.
  2. **Güvenlik ve Parola:** Mevcut parola + yeni parola (8–72 bayt) güncelleme formu.
  3. **Veri Gizliliği ve Hesap Silme:** “Verilerimi JSON Olarak İndir” (`st.download_button`) ve tehlikeli bölge içinde onay kutusu + parola ile “Hesabımı Kalıcı Olarak Sil” düğmesi.
- **Test:** Veri indirildiğinde yalnızca giriş yapan kullanıcının kayıtları iner; hesap silinince oturum kapanır ve tekrar giriş yapılamaz.

## Gün 3 – Premium Üyelik Ekranı
Dosya: `pages/8_Premium_Uyelik.py`
- [ ] **F9-G3-1** `require_login()`, `page_header("Premium Üyelik", "İhtiyacına uygun planı incele ve özellik sınırlarını karşılaştır")`, `disclaimer()`.
- [ ] **F9-G3-2** Yan yana 2 karşılaştırma kartı (**Ücretsiz Başlangıç** vs **DERMAL Premium**): kota tablosu, yapay zekâ kullanım sayacı (“Bugün kullanılan: X / Y”) ve demo modunda tek tıkla plan geçişi (`free` ↔ `premium` test düğmesi).
- [ ] **F9-G3-3** Sıkça sorulan sorular (4 kısa madde: tıbbi hizmet olmadığı, iptal/veri silme hakkı) + `/gun-bitir` ile commit.
- **Test:** Plan değiştirildiğinde yapay zekâ kota göstergesi ve erişim limitleri anında güncellenir.

## İlke Kapıları
- **Güvenlik:** hesap silmede parola tekrar doğrulaması · `ON DELETE CASCADE` · dışa aktarımda parola hash'i hariç tutulur · `user_id` filtresi
- **Performans/Hız:** kota sorguları indeksli `ai_usage` tablosundan `< 50 ms`
- **UX:** tehlikeli işlemler (hesap silme) görsel olarak ayrılmış ve çift onaylı · kota şeffaflığı
- **Tasarım:** 2 sütunlu plan karşılaştırma kartları · renk kontrastı yüksek rozetler · 380 px uyumlu

## Bitiş Kriteri
Kullanıcı hesap ayarlarını yönetebiliyor, verilerini indirebiliyor, hesabını silebiliyor ve Premium üyelik ekranını kullanabiliyor. **Sonraki:** `faz-10.md`
