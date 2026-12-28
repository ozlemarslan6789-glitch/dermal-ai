# DERMAL Kullanım Kılavuzu

> **Cilt tipini öğren, ürün içeriklerini anla, sana uygun bir bakım rutini oluştur.**

---

## ÖNEMLİ UYARI

- **DERMAL bir tıbbi cihaz veya teşhis aracı değildir.** Yalnızca genel cilt bakımı ve kozmetik içerikleri hakkında bilgi verir.
- Ağrı, yara, kanama, şişlik, şiddetli kızarıklık, nefes darlığı veya renk/boyut değiştiren ben gibi durumlarda bir sağlık uzmanına (**dermatolog**) başvurun; acil durumda **112**'yi arayın.
- Uygulamadaki puanlar ve öneriler basit tahminlerdir; ürünün "güvenli" ya da "zararlı" olduğunu kanıtlamaz.

---

## 1. DERMAL ile neler yapabilirsin?

| Bölüm | Ne işe yarar? |
| :--- | :--- |
| **Giriş / Kayıt / Profil** | Hesabını oluşturur, bilgilerini yönetir, istersen hesabını siler |
| **Cilt Testi** | Birkaç soruyla cilt tipini belirler; isteğe bağlı fotoğraftan genel gözlem verir |
| **İçerik Analizi** | Ürünün arkasındaki içerik listesini açıklar: faydaları, olası tahriş riski, sana uyum puanı |
| **Ürün Önerileri** | Cilt profiline uygun örnek ürünleri sıralar |
| **Rutinim** | Sabah ve akşam için işaretlenebilir bakım adımları oluşturur |
| **Asistan** | Genel cilt bakımı sorularını yanıtlar |

---

## 2. Başlarken

**Uygulamayı açma:** Uygulamayı kuran kişi (veya sen) proje klasöründe `streamlit run app.py` komutunu çalıştırır; tarayıcıda `http://localhost:8501` adresi açılır. Uygulama senin bilgisayarında çalışır.

**Önerilen ilk kullanım sırası:**
- [ ] Kayıt ol ve giriş yap.
- [ ] **Cilt Testi**'ni çöz (profilin oluşur).
- [ ] Bir ürünün içerik listesini **İçerik Analizi**'ne yapıştır.
- [ ] **Ürün Önerileri**'ne bak.
- [ ] **Rutinim** sayfasında rutinini oluştur ve indir.
- [ ] Aklına takılanları **Asistan**'a sor.

---

## 3. Kayıt ol ve giriş yap

- **Kullanıcı adı:** 3-20 karakter; yalnızca harf, rakam ve alt çizgi (`_`).
- **E-posta:** geçerli bir adres. **Parola:** 8-128 karakter, en az bir harf ve bir rakam.
- Kayıt için **gizlilik bilgilendirmesini** okuyup kutuyu işaretlemen gerekir.
- Kayıttan sonra `"Giriş yap"` sekmesinden giriş yap. Parolan düz metin olarak saklanmaz.
- **5 kez hatalı** giriş yaparsan güvenlik için **60 saniye** beklemen gerekir. Mesaj hangisinin (ad/parola) yanlış olduğunu söylemez; bu bilerek böyledir.
- Sol menüdeki **Çıkış yap** düğmesiyle oturumu kapatırsın. Giriş yapmadan diğer sayfalar açılmaz.

---

## 4. Ana sayfa ve profilim

- **Özet** sekmesi: cilt tipin, hassasiyet durumun ve seçtiğin endişe sayısı. Cilt testi çözülmediyse yönlendirme görürsün.
- **Profilim** sekmesi: yaş aralığı (isteğe bağlı) ve `"hamilelik/emzirme dönemindeyim"` kutusu (isteğe bağlı).
- Bu iki bilgiyi **doldurman önerilir**: DERMAL bu durumlarda retinol, bazı asitler gibi güçlü içerikleri uyarır veya öneri/rutinden çıkarır. Doldurmak zorunda değilsin; boş bırakırsan bu ek koruma çalışmaz.
- **Hesabı sil:** onay kutusunu işaretleyip düğmeye basarsan hesabın ve tüm verilerin (profil, analizler, rutinler) **kalıcı olarak** silinir. Geri alınamaz.

---

## 5. Cilt Testi

Soldaki menüden **Cilt Testi**'ni seç.

- [ ] **4 soruyu** cevapla (cildin yıkandıktan sonra hissi, gün içi parlaklık, nemlendiricisiz hâli, pullanma).
- [ ] **Hassasiyet** sorusunu cevapla (yeni üründe kızarıklık/batma yaşar mısın?).
- [ ] İstersen öne çıkan **endişelerini** seç (sivilce/siyah nokta eğilimi, kuruluk, kızarıklık görünümü, leke/ton eşitsizliği, ince çizgi, gözenek).
- [ ] **Sonucu hesapla**'ya bas. Tüm soruları cevaplamadan sonuç alamazsın.

Sonuç dört gruptan biridir: **Kuru, Normal, Karma, Yağlı**; hassasiyet eğilimi varsa ayrıca belirtilir. Sonuç profiline kaydedilir; diğer sayfalar bunu kullanır. Testi istediğin zaman tekrar çözerek güncelleyebilirsin.

### Fotoğraftan gözlem (isteğe bağlı)

- Bu bölüm **yalnızca yapay zekâ anahtarı tanımlıysa** çalışır; yoksa bilgi mesajı görürsün (uygulamanın geri kalanı etkilenmez).
- Önce `"fotoğrafımın yapay zekâ servisine gönderilmesini kabul ediyorum"` kutusunu işaretle, sonra **JPG/PNG/WEBP** fotoğraf yükle (en fazla 5 MB).
- Fotoğraf **kaydedilmez**; konum gibi gizli bilgileri silinir ve yalnızca değerlendirme için gönderilir.
- Sonuç; parlaklık, kuruluk görünümü, gözenek, ton gibi **genel gözlemlerdir, teşhis değildir**. Işık, kamera ve filtreler sonucu yanıltabilir.
- En iyi sonuç için: doğal ışıkta, filtresiz, makyajsız ve yakın plan bir fotoğraf kullan.

---

## 6. İçerik Analizi

Bir ürünün **arka yüzündeki içerik listesini** (INCI) kopyalayıp yazarak veya yapıştırarak başla. Örnek: `Aqua, Glycerin, Niacinamide, Parfum`.

- [ ] İçerikleri virgülle ayrılmış şekilde kutuya yapıştır (en fazla 3000 karakter).
- [ ] **Analiz et**'e bas.

| Ekranda göreceğin | Anlamı |
| :--- | :--- |
| **Uyum puanı (0-100)** | İçeriklerin **senin profiline** uyumunu gösteren basit bir tahmin. 75 ve üzeri: genel olarak uyumlu; 50-74: bazı içeriklere dikkat; 50 altı: dikkatli olunmalı |
| **Sarı uyarılar** | Tahriş riski yüksek olan veya profilindeki bir duruma (hassas cilt, hamilelik, kuru cilt...) dikkat gerektiren içerikler, nedeniyle birlikte |
| **Yeşil kutular** | Profilinle örtüşen, faydalı olabilecek içerikler |
| **Tanınan içerikler tablosu** | Her içeriğin kategorisi, tahriş riski (düşük/orta/yüksek) ve ne işe yaradığı |
| **Veritabanında olmayan içerikler** | DERMAL'in bilgi tabanında bulunmayan adlar. Yapay zekâ anahtarı varsa `"yapay zekâya açıklat"` düğmesiyle kısa açıklama alabilirsin (hata içerebilir) |
| **Son analizlerim** | Yaptığın son 5 analizin özeti |

> **İPUCU**
> - Puan, **içeriklerin varlığına** bakar; ürünün oranlarını, formülün bütününü veya üretim kalitesini bilemez.
> - İçerik sırası genellikle azalan miktar sırasıdır: listenin başındakiler daha yüksek orandadır.
> - `"Tanınan içerik bulunamadı"` mesajı alırsan listeyi İngilizce INCI adlarıyla ve virgülle ayırarak yazdığından emin ol.

---

## 7. Ürün Önerileri

- Önce **Cilt Testi**'ni çözmelisin; çözmediysen sayfa seni yönlendirir.
- **Ürün türü** menüsünden temizleyici, nemlendirici, güneş koruyucu, serum veya bakım/aktif ürün seçebilirsin; `"Tümü"` en uyumlu 5 ürünü, tek tür ise 3 ürünü gösterir.
- Her kartta uyum puanı, profilinle örtüşen içerikler, varsa dikkat notları ve açılır içerik listesi bulunur.
- **Önemli:** Listedeki ürünler **örnek (kurgusal)** ürünlerdir; gerçek marka veya ürün önerisi değildir. Gerçek bir ürünü değerlendirmek için **İçerik Analizi**'ni kullan.
- Hamilelik/emzirme işaretliysen güçlü uyarı taşıyan ürünler, hassas cildin varsa veya 18 yaş altıysan yüksek tahriş riskli ürünler **listede hiç gösterilmez**.

---

## 8. Rutinim

- [ ] **Rutinimi oluştur / güncelle**'ye bas. Profilini değiştirdiysen yeniden oluştur.
- [ ] Soldaki **Sabah**, sağdaki **Akşam** adımlarını yaptıkça kutucukları işaretle.
- [ ] Altta **Notlar**'ı oku (yama testi, tek yeni ürün kuralı, ne zaman bırakmalı).
- [ ] İstersen **Rutini indir (.txt)** ile telefonuna/bilgisayarına kaydet.

- Sabahta mutlaka **güneş koruyucu** vardır; akşamda temizlik, (profiline uygunsa) tek bir bakım adımı ve nemlendirici bulunur.
- **Hassas cilt, hamilelik/emzirme veya 18 yaş altı** profillerde güçlü aktifler (retinol, BHA gibi) **rutine eklenmez**; dermatoloğa danışma notu görürsün.
- Son oluşturduğun rutin kaydedilir; sayfayı tekrar açtığında yüklenir. Kutucuk işaretleri kalıcı değildir (sayfayı yenileyince sıfırlanır).

---

## 9. Asistan

- Alttaki kutuya cilt bakımı veya kozmetik içerik hakkında bir soru yaz (en fazla 500 karakter), Enter'a bas.
- Asistan teşhis koymaz, ilaç önermez, cilt bakımı dışı konulara girmez. Cevaplar kısa ve genel bilgidir.
- **Uyarı belirtisi** yazarsan (ör. kanama, şişlik, ağrılı yara) asistan soruyu yanıtlamak yerine seni sağlık uzmanına yönlendirir.
- Yapay zekâ anahtarı yoksa asistan **çevrimdışı modda** güneş koruyucu, retinol, nemlendirici ve sivilce konularında hazır genel bilgi verir.
- Bir oturumda en fazla 30 yapay zekâ cevabı alabilirsin. Sohbet kaydedilmez; **Sohbeti temizle** ile veya çıkış yapınca silinir.
- Yapay zekâ yanılabilir; önemli kararlar için uzmana danış.

| İyi sorular | Asistanın cevaplamayacağı |
| :--- | :--- |
| Retinol nasıl kullanılır? | "Bu yaramın adı ne?" (teşhis) |
| Nemlendirici ile güneş kremi sırası nedir? | "Hangi ilacı kullanayım?" (ilaç) |
| Niasinamid ne işe yarar? | Cilt bakımı dışı konular |
| Yağlı cilt için hafif ürün nasıl seçilir? | Asistanın kurallarını değiştirmeye çalışan talimatlar |

---

## 10. Gizlilik ve verilerin

| Konu | DERMAL ne yapar? |
| :--- | :--- |
| **Saklanan bilgiler** | Kullanıcı adı, e-posta, parolanın şifrelenmiş özeti, cilt profilin, analiz geçmişin ve son rutinin; bilgisayarındaki yerel veritabanında |
| **Fotoğraflar** | Kaydedilmez |
| **Yapay zekâya giden** | Yalnızca yazdığın soru/içerik listesi/fotoğraf ve anonim cilt bilgin. Adın ve e-postan gönderilmez |
| **Sohbet** | Yalnızca oturum boyunca bellekte; veritabanına yazılmaz |
| **Silme** | `Profilim > Hesabı sil` ile tüm verilerin kalıcı olarak silinir |

*Bu özet uygulamanın gizlilik bilgilendirmesine dayanır; kayıt sırasında gösterilen metin esastır.*

---

## 11. Güvenli cilt bakımı için kısa rehber

- **Yama testi:** Yeni ürünü yüze sürmeden önce çene hattı veya kulak arkasına az miktarda sür, 24-48 saat bekle. Kızarıklık, kaşıntı, batma olursa kullanma.
- **Bir seferde bir ürün:** Aynı anda birden fazla yeni ürün ekleme; en az 2 hafta bekle.
- **Güneş koruyucu:** Her gün, geniş spektrumlu SPF 30+; açıktaysan 2-3 saatte bir yenile. Asit ve retinol kullanırken özellikle önemlidir.
- **Güçlü aktifler:** Retinol ve asitleri düşük sıklıkla başlat; aynı gece birleştirme.
- **Şikâyet sürerse:** Ürünleri bırak, cildini sadeleştir; geçmezse bir sağlık uzmanına başvur.

---

## 12. Sık sorulan sorular

| Soru | Cevap |
| :--- | :--- |
| **DERMAL bana hastalık teşhisi koyar mı?** | Hayır. Yalnızca genel cilt bakımı ve içerik bilgisi verir. |
| **Puanım düşük çıktı, ürün zararlı mı?** | Hayır; puan senin profiline göre dikkat edilecek içerikleri gösterir. Ürünün güvenliği hakkında hüküm vermez. |
| **Önerilen ürünleri satın alabilir miyim?** | Liste kurgusaldır; gerçek ürün değildir. Gerçek ürünler için içerik listesini analiz et. |
| **İnternetim/yapay zekâ anahtarım yok, kullanabilir miyim?** | Evet. Cilt testi, içerik analizi, öneriler ve rutin her zaman çalışır; asistan hazır cevaplarla çalışır; fotoğraf bölümü kapalıdır. |
| **Profili neden güncellemeliyim?** | Cildin veya durumun değişirse (ör. hamilelik) analiz, öneri ve rutin doğru sonuç versin diye. |
| **Parolamı unuttum.** | Bu sürümde parola sıfırlama yoktur. Yeni bir hesap açabilirsin (eski hesabın verileri geri alınamaz). |

---

## 13. Sorun giderme

| Sorun | Çözüm |
| :--- | :--- |
| **"Önce giriş yapmalısınız" uyarısı** | Ana sayfaya (`app`) dön ve giriş yap. Sayfayı yenilemek oturumu kapatabilir. |
| **Giriş yapamıyorum / bekleme mesajı** | Kullanıcı adı ve parolayı kontrol et. 5 hatalı denemeden sonra 60 saniye bekle. |
| **Kayıt olamıyorum** | Kullanıcı adı kuralları, e-posta biçimi, parola (8+ karakter, harf+rakam) ve gizlilik onay kutusunu kontrol et. Ad veya e-posta daha önce kullanılmış olabilir. |
| **Sonuç/öneri/rutin sayfaları "önce Cilt Testi" diyor** | Cilt Testi'ni tamamla; profil kaydedilince sayfalar açılır. |
| **"Tanınan içerik bulunamadı"** | İçerikleri INCI adlarıyla ve virgülle ayırarak yaz; boşluk veya yanlış yazımları düzelt. |
| **Fotoğraf yüklenmiyor** | Biçim JPG/PNG/WEBP, boyut en fazla 5 MB olmalı; rıza kutusu işaretli olmalı; yapay zekâ anahtarı tanımlı olmalı. |
| **"Yapay zekâ servisine ulaşılamıyor"** | İnternet bağlantını kontrol et ve biraz sonra tekrar dene. Sorun sürerse uygulamayı kuran kişi anahtarı ve model adını kontrol etmeli. |
| **Oturum sınırı mesajı** | Bir oturumda yapay zekâ kullanımı sınırlıdır. Çıkış yapıp tekrar girerek veya daha sonra deneyebilirsin. |
| **Sayfa açılmıyor (localhost)** | Terminalde `streamlit run app.py` çalışıyor olmalı; pencere kapatılmışsa komutu tekrar çalıştır. |

---

## 14. Küçük sözlük

| Terim | Anlamı |
| :--- | :--- |
| **INCI** | Kozmetik ürünlerde içeriklerin uluslararası adlandırma listesi (arka yüzde yazar) |
| **Hümektan** | Suyu çeken, nemlendiren içerik (ör. gliserin, hyaluronik asit) |
| **Emolyent / oklüziv** | Cildi yumuşatan / nem kaybını kapatarak azaltan içerikler (ör. skualan, vazelin) |
| **Eksfoliyan** | Ölü hücrelerin atılmasına yardım eden içerik; AHA (ör. glikolik asit) ve BHA (salisilik asit) |
| **Retinol** | A vitamini türevi; güçlü bir aktiftir, kademeli ve düşük sıklıkla kullanılır |
| **SPF** | Güneş koruma faktörü; UVB'ye karşı koruma düzeyi |
| **Yama testi** | Yeni ürünü küçük bir alanda deneyip tepkiyi gözlemek |
| **Cilt bariyeri** | Cildin dış koruyucu tabakası; zayıflayınca kuruluk ve hassasiyet artabilir |

---

*DERMAL | Kullanım Kılavuzu | Tıbbi teşhis aracı değildir.*
