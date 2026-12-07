# DERMAL – Yapay Zekâ Destekli Cilt Bakım ve Ürün Analiz Sistemi

## 1. Proje Özeti

DERMAL, kullanıcıların cilt tiplerini tanımalarına, kozmetik ürünlerin içeriklerini değerlendirmelerine ve kişisel ihtiyaçlarına uygun cilt bakım rutinleri oluşturmalarına yardımcı olmak amacıyla geliştirilecek yapay zekâ destekli bir uygulamadır.

Proje kapsamında kullanıcıların cilt profilleri oluşturulacak, kozmetik ürün içerikleri analiz edilecek ve elde edilen bilgiler doğrultusunda kişiselleştirilmiş ürün önerileri ve bakım rutinleri sunulacaktır. Yapay zekâ teknolojilerinden yararlanılarak kullanıcıların cilt bakımı konusunda daha bilinçli kararlar vermesi hedeflenmektedir.

## 2. Problem Tanımı

Günümüzde kozmetik ürün çeşitliliğinin artması, kullanıcıların kendi cilt tiplerine uygun ürünleri seçmesini zorlaştırmaktadır. Ürünlerin içerik listeleri çoğu zaman teknik terimlerden oluştuğu için kullanıcılar bu bileşenlerin ne işe yaradığını ve ciltleri üzerindeki olası etkilerini anlamakta güçlük çekmektedir.

Ayrıca farklı cilt bakım ürünlerinin birlikte kullanılması bazı kişilerde tahriş veya hassasiyet oluşturabilmektedir. Kullanıcıların ürün içeriklerini karşılaştırabilecekleri, cilt ihtiyaçlarını değerlendirebilecekleri ve kişiselleştirilmiş bakım önerileri alabilecekleri bütünleşik sistemlere ihtiyaç duyulmaktadır.

DERMAL projesi, bu sorunlara teknoloji destekli ve kullanıcı dostu bir çözüm sunmayı amaçlamaktadır.

## 3. Çözüm Yaklaşımı

DERMAL, kullanıcıdan alınan bilgiler ve ürün içerik verileri doğrultusunda çalışan yapay zekâ destekli bir cilt bakım asistanı olarak tasarlanacaktır.

Uygulamanın temel çözüm bileşenleri şunlardır:

- **Cilt Profili Oluşturma:** Kullanıcının cevapladığı sorular doğrultusunda cilt tipi ve bakım ihtiyaçlarının belirlenmesi.
- **Cilt Özelliklerini Değerlendirme:** İsteğe bağlı fotoğraf ve kullanıcı bilgileri üzerinden gözlemlenebilir cilt özelliklerinin değerlendirilmesi.
- **Ürün İçerik Analizi:** Kozmetik ürünlerde bulunan bileşenlerin görevlerinin, olası faydalarının ve dikkat edilmesi gereken etkilerinin açıklanması.
- **Kişiselleştirilmiş Ürün Önerileri:** Kullanıcının cilt profiline ve ihtiyaçlarına uygun ürün seçeneklerinin sunulması.
- **Bakım Rutini Oluşturma:** Sabah ve akşam uygulanabilecek kişiselleştirilmiş bakım planlarının hazırlanması.
- **Yapay Zekâ Asistanı:** Kullanıcıların cilt bakımı ve kozmetik içerikleri hakkındaki sorularına anlaşılır yanıtlar verilmesi.

## 4. Sistem Mimarisi

Projenin ilk sürümünde Python programlama dili ve Streamlit kullanılarak web tabanlı bir uygulama geliştirilecektir. Kullanıcı ve ürün bilgilerinin saklanması için SQLite veri tabanından yararlanılması planlanmaktadır.

Sistemin temel mimari bileşenleri:

1. **Kullanıcı Arayüzü:** Kullanıcıların uygulamayla etkileşim kurduğu ekranlar.
2. **Veri Katmanı:** Kullanıcı profillerinin ve kozmetik ürün bilgilerinin saklandığı veri tabanı.
3. **Analiz Modülü:** Cilt profili ve ürün içeriklerinin değerlendirilmesini sağlayan yazılım bileşeni.
4. **Yapay Zekâ Modülü:** Kullanıcı girdilerine göre açıklama, öneri ve bakım rutini oluşturan bileşen.
5. **Öneri Modülü:** Analiz sonuçlarını kullanarak uygun ürün ve bakım önerileri sunan sistem.

## 5. Hedef Kitle

DERMAL uygulamasının hedef kitlesini genel olarak cilt bakımına ilgi duyan ve kozmetik ürünleri daha bilinçli kullanmak isteyen bireyler oluşturmaktadır.

Özellikle:

- Cilt tipini öğrenmek isteyen kullanıcılar.
- Kozmetik ürünlerin içeriklerini anlamakta zorlanan bireyler.
- Cilt bakım ürünlerini karşılaştırmak isteyen kişiler.
- Kendi ihtiyaçlarına uygun bakım rutini oluşturmak isteyen kullanıcılar.
- Kozmetik ürün seçiminde bilgi ve rehberlik arayan bireyler.

## 6. Projeden Beklenen Kazanımlar

Projenin tamamlanmasıyla aşağıdaki kazanımların elde edilmesi hedeflenmektedir:

- Kullanıcıların cilt tipleri ve bakım ihtiyaçları hakkında farkındalık kazanması.
- Kozmetik ürün içeriklerinin daha anlaşılır hâle getirilmesi.
- Ürün seçiminde daha bilinçli karar verilmesine yardımcı olunması.
- Kullanıcıların ihtiyaçlarına uygun bakım rutinlerinin oluşturulması.
- Yapay zekâ teknolojilerinin günlük yaşamda kullanılmasına yönelik işlevsel bir uygulama geliştirilmesi.
- Python, veri tabanı yönetimi, yapay zekâ entegrasyonu ve kullanıcı arayüzü geliştirme konularında uygulamalı deneyim kazanılması.

## 7. Kullanılacak Teknolojiler

| Teknoloji | Kullanım Amacı |
|---|---|
| Python | Ana programlama dili |
| Streamlit | Kullanıcı arayüzü |
| SQLite | Veri tabanı yönetimi |
| Yapay Zekâ API'si | Akıllı açıklama ve öneriler |
| Git ve GitHub | Sürüm kontrolü ve proje yönetimi |
| Visual Studio Code | Geliştirme ortamı |

## 8. Projenin Kapsamı ve Sınırlılıkları

DERMAL, genel cilt bakımı ve kozmetik ürün içerikleri hakkında bilgilendirme sağlamak amacıyla geliştirilecektir. Bir sağlık uygulaması veya dermatolojik teşhis sistemi değildir.

Uygulamanın sunduğu öneriler genel bilgilendirme niteliğindedir. Fotoğraf üzerinden yapılacak değerlendirmeler yalnızca gözlemlenebilir özelliklerle sınırlı tutulacaktır. Cilt hastalıklarının teşhisi veya tedavisi hedeflenmemektedir.

Kullanıcı fotoğraflarının işlenmesinde gizlilik ve veri güvenliği esas alınacaktır. Fotoğraf yükleme özelliği isteğe bağlı olacak ve gerekli kullanıcı onayı alınacaktır.

## 9. Sonuç

DERMAL projesi, yapay zekâ teknolojilerini cilt bakımı ve kozmetik ürün analizi alanında kullanarak kullanıcıların daha bilinçli ürün tercihleri yapmasına yardımcı olmayı amaçlamaktadır.

Kullanıcı profili oluşturma, içerik analizi, ürün önerisi ve kişiselleştirilmiş bakım rutini gibi özellikleri tek bir platformda birleştiren bu proje, günlük yaşamda karşılaşılan bir probleme teknolojik çözüm sunmayı hedeflemektedir.
