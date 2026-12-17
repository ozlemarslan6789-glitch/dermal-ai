"""DERMAL 10 soruluk cilt tipi test motoru ve bilgilendirici bakım ipuçları."""

from typing import Any

# F2-G1-1: 10 soruluk sabit test verisi (her seçenekte 0-2 arası kuru, yagli, hassas puanı)
QUESTIONS: tuple[dict[str, Any], ...] = (
    {
        "id": "q1",
        "topic": "Yıkama sonrası gerginlik",
        "question": "Yüzünü su ve nazik bir temizleyiciyle yıkadıktan 20-30 dakika sonra cildin nasıl hissedilir?",
        "options": (
            {
                "label": "Rahat ve dengeli; belirgin bir gerginlik veya yağlanma hissetmem.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Yüzümün genelinde belirgin bir gerginlik ve nem ihtiyacı hissederim.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Yanaklarım gerilir ama alın ve burun çevrem rahat kalır.",
                "scores": {"kuru": 1, "yagli": 1, "hassas": 0},
            },
            {
                "label": "Çok gerilir; hafif kızarıklık veya sızlama hissi oluşabilir.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 2},
            },
        ),
    },
    {
        "id": "q2",
        "topic": "Öğlen parlaklık",
        "question": "Nemlendirici sürmediğin sıradan bir günde öğle saatlerinde cildindeki parlaklık nasıldır?",
        "options": (
            {
                "label": "Doğal görünür; belirgin bir parlama veya matlaşma olmaz.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Tamamen mat ve kuru görünür.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Yalnızca alın, burun ve çene (T bölgesi) çevresinde parlama olur.",
                "scores": {"kuru": 1, "yagli": 2, "hassas": 0},
            },
            {
                "label": "Yanaklar dahil yüzümün tamamında belirgin yağlı parlaklık oluşur.",
                "scores": {"kuru": 0, "yagli": 2, "hassas": 0},
            },
        ),
    },
    {
        "id": "q3",
        "topic": "Gözenek görünümü",
        "question": "Aynaya yakından baktığında gözenek görünümünü nasıl tanımlarsın?",
        "options": (
            {
                "label": "Çok küçük ve neredeyse belirsizdir.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Dengeli ve normal düzeydedir; dikkat çekmez.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Burun ve alında belirgin, yanaklarda ise oldukça küçüktür.",
                "scores": {"kuru": 1, "yagli": 2, "hassas": 0},
            },
            {
                "label": "Yanaklar ve T bölgesi dahil geniş bir alanda belirgindir.",
                "scores": {"kuru": 0, "yagli": 2, "hassas": 0},
            },
        ),
    },
    {
        "id": "q4",
        "topic": "Yeni ürüne tepki",
        "question": "Cildin yeni denediğin bir kozmetik ürüne genellikle nasıl tepki verir?",
        "options": (
            {
                "label": "Çoğu ürüne kolayca uyum sağlar, rahatsızlık hissetmem.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Yoğun dokulu ürünler cildimde ağırlık ve ekstra parlama yapabilir.",
                "scores": {"kuru": 0, "yagli": 2, "hassas": 0},
            },
            {
                "label": "Parfümlü veya aktif içerikli ürünlerde bazen hafif batma olabilir.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 1},
            },
            {
                "label": "Sık sık kızarıklık, karıncalanma veya yanma hissi yaşayabilirim.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 2},
            },
        ),
    },
    {
        "id": "q5",
        "topic": "Güneşte kızarma",
        "question": "Güneşli veya sıcak havalarda kısa süre dışarıda kaldığında cildin nasıl etkilenir?",
        "options": (
            {
                "label": "Belirgin bir kızarıklık veya rahatsızlık hissi oluşmaz.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Terlemeyle birlikte cildimde parlama ve yağlanma hissi artar.",
                "scores": {"kuru": 0, "yagli": 2, "hassas": 0},
            },
            {
                "label": "Hafif pembeleşme ve sıcaklık hissi oluşabilir.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 1},
            },
            {
                "label": "Çok çabuk kızarır ve hassasiyet hissi belirginleşir.",
                "scores": {"kuru": 1, "yagli": 0, "hassas": 2},
            },
        ),
    },
    {
        "id": "q6",
        "topic": "Pullanma",
        "question": "Cildinde kuruluk kaynaklı pürüzlülük veya pullanma gözlemler misin?",
        "options": (
            {
                "label": "Hayır, cildim genellikle pürüzsüz ve dengeli kalır.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Yalnızca yanak veya ağız çevresinde ara sıra hafif kuruluk olur.",
                "scores": {"kuru": 1, "yagli": 1, "hassas": 0},
            },
            {
                "label": "Özellikle soğuk havalarda belirgin pullanma ve kuruluk yaşarım.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Sık sık pullanma olur ve beraberinde kızarıklık eğilimi hissedebilirim.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 2},
            },
        ),
    },
    {
        "id": "q7",
        "topic": "T bölgesi",
        "question": "Alın, burun ve çeneden oluşan T bölgeni gün sonunda nasıl tarif edersin?",
        "options": (
            {
                "label": "Dengeli; ne kuru ne de yağlı hissederim.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Mat ve neme ihtiyaç duyan bir yapıda olur.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Yanaklarıma kıyasla daha parlak ve yağlı hissedilir.",
                "scores": {"kuru": 1, "yagli": 2, "hassas": 0},
            },
            {
                "label": "Gün boyu belirgin şekilde yağlıdır, sık sık parlama yapar.",
                "scores": {"kuru": 0, "yagli": 2, "hassas": 0},
            },
        ),
    },
    {
        "id": "q8",
        "topic": "Yanaklar",
        "question": "Yanak bölgendeki cilt hissiyatı genellikle nasıldır?",
        "options": (
            {
                "label": "Yumuşak, esnek ve konforludur.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Genellikle kuru, mat veya nemlendiriciye ihtiyaç duyar gibidir.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 0},
            },
            {
                "label": "T bölgesi gibi yanaklarım da parlak ve yağlı hissedilebilir.",
                "scores": {"kuru": 0, "yagli": 2, "hassas": 0},
            },
            {
                "label": "Kızarıklığa yatkın ve rüzgar/soğuk gibi etkenlere duyarlıdır.",
                "scores": {"kuru": 1, "yagli": 0, "hassas": 2},
            },
        ),
    },
    {
        "id": "q9",
        "topic": "Ürün tutunması",
        "question": "Nemlendirici sürdüğünde ürünün cildinde emilimi ve kalıcılığı nasıl olur?",
        "options": (
            {
                "label": "Kolayca emilir ve uzun süre dengeli bir konfor bırakır.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Cildim ürünü hızla emer; kısa süre sonra tekrar nem ihtiyacı duyabilirim.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Yanaklarım hemen emer ancak T bölgemde ürün fazla gelebilir.",
                "scores": {"kuru": 2, "yagli": 2, "hassas": 0},
            },
            {
                "label": "Ürün cilt yüzeyinde ağır kalabilir veya hafif batma hissi verebilir.",
                "scores": {"kuru": 0, "yagli": 1, "hassas": 2},
            },
        ),
    },
    {
        "id": "q10",
        "topic": "Mevsim geçişi",
        "question": "Mevsim geçişlerinde (yazdan kışa veya kıştan yaza) cildin nasıl değişir?",
        "options": (
            {
                "label": "Büyük bir değişim olmaz; genel dengesini korur.",
                "scores": {"kuru": 0, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Kışın kuruluk belirginleşir, yazın ise rahatlar.",
                "scores": {"kuru": 2, "yagli": 0, "hassas": 0},
            },
            {
                "label": "Kışın yanaklarım kurur, yazın T bölgemde parlama artar.",
                "scores": {"kuru": 2, "yagli": 2, "hassas": 0},
            },
            {
                "label": "Sıcaklık ve rüzgar değişimlerinde kolayca kızarıp hassaslaşabilir.",
                "scores": {"kuru": 1, "yagli": 0, "hassas": 2},
            },
        ),
    },
)

# F2-G1-3: Tıbbi olmayan 2 cümlelik açıklama ve 3 genel bakım ipucu sözlüğü
SKIN_TYPE_INFO: dict[str, dict[str, Any]] = {
    "normal": {
        "label": "Normal Cilt",
        "description": (
            "Cildin nem ve sebum dengesi gün içinde genellikle uyumlu bir görünüm sergileyebilir. "
            "Aşırı kuruluk veya belirgin parlama hissi çoğu zaman yoğun şekilde gözlenmeyebilir."
        ),
        "tips": (
            "Nazik bir temizleyici ile sabah ve akşam cildi yormadan temizlemek dengeyi korumaya yardımcı olabilir.",
            "Günlük hafif yapılı bir nemlendirici ile cildin nem bariyerini desteklemek faydalı olabilir.",
            "Gündüz rutininde geniş spektrumlu güneş koruyucu kullanmak cildi dış etkenlere karşı destekleyebilir.",
        ),
    },
    "kuru": {
        "label": "Kuru Cilt",
        "description": (
            "Cilt yüzeyi yıkama sonrasında veya gün içinde genellikle gerginlik ve matlık eğilimi gösterebilir. "
            "Nem tutma kapasitesi mevsim geçişlerinde azalabileceği için nazik ve nem destekleyici bakım yararlı olabilir."
        ),
        "tips": (
            "Köpürmesi düşük, kurutmayan nazik temizleyiciler tercih etmek gerginlik hissini azaltmaya yardımcı olabilir.",
            "Yıkama sonrası cilt hafif nemliyken nemlendirici uygulamak nemin ciltte tutulmasını destekleyebilir.",
            "Çok sıcak su yerine ılık suyla yüz yıkamak cilt konforunu korumaya katkıda bulunabilir.",
        ),
    },
    "yagli": {
        "label": "Yağlı Cilt",
        "description": (
            "Cilt gün içinde özellikle alın, burun ve yanak genelinde daha parlak bir görünüm sergileyebilir. "
            "Sebum üretimi genellikle daha hareketli olabilir ve gözenek görünümü daha belirgin hissedilebilir."
        ),
        "tips": (
            "Cildi aşırı kurutmadan arındıran jel veya su bazlı nazik temizleyiciler günlük konfor sağlayabilir.",
            "Ağır kremler yerine su bazlı, hafif dokulu nemlendiriciler kullanmak dengeyi destekleyebilir.",
            "Cildi sertçe ovalamaktan kaçınmak, sebum dengesinin korunmasına genellikle yardımcı olabilir.",
        ),
    },
    "karma": {
        "label": "Karma Cilt",
        "description": (
            "Alın, burun ve çeneden oluşan T bölgesinde parlama görülürken yanaklarda kuruluk veya normal bir his olabilir. "
            "Farklı bölgelerin ihtiyaçları değişkenlik gösterebildiği için dengeli bir bakım rutini uyumlu olabilir."
        ),
        "tips": (
            "Tüm yüzü kurutmayan dengeli bir temizleyici kullanmak bölgeler arası konforu korumaya yardımcı olabilir.",
            "Hafif bir nemlendiriciyi tüm yüze uygulayıp kuru hissedilen bölgelere ek nem desteği vermek faydalı olabilir.",
            "Mevsim geçişlerinde ürün dokularını cildin anlık hissine göre uyarlamak rahatlık sağlayabilir.",
        ),
    },
    "hassas": {
        "label": "Hassasiyet Eğilimi",
        "description": (
            "Cilt yeni ürünlere, güneşe veya rüzgar gibi çevresel değişimlere karşı genellikle daha hızlı tepki verebilir. "
            "Zaman zaman kızarıklık veya batma hissi oluşabileceği için sade içerikli ürünler daha konforlu olabilir."
        ),
        "tips": (
            "Parfüm ve sert temizleyici içerikler barındırmayan sade formülleri tercih etmek cildi yormamaya yardımcı olabilir.",
            "Yeni bir kozmetik ürünü tüm yüze uygulamadan önce küçük bir bölgede denemek faydalı olabilir.",
            "Aynı anda çok sayıda farklı ürün denemek yerine adımları sade tutmak cilt konforunu destekleyebilir.",
        ),
    },
}


def calculate_skin_type(answers: dict[str, int]) -> dict[str, Any]:
    """10 soruluk test yanıtlarından cilt tipini, hassasiyet eğilimini ve ipuçlarını hesaplar."""
    if not isinstance(answers, dict):
        raise ValueError("Yanıtlar sözlük formatında olmalıdır.")

    expected_ids = {q["id"] for q in QUESTIONS}
    if set(answers.keys()) != expected_ids:
        raise ValueError("Tüm sorular (10/10) eksiksiz yanıtlanmalıdır.")

    totals = {"kuru": 0, "yagli": 0, "hassas": 0}

    for question in QUESTIONS:
        qid = question["id"]
        choice_idx = answers[qid]
        options = question["options"]

        # Python'da bool tipi int'in alt sınıfı olduğu için ayrıca kontrol edilir
        if isinstance(choice_idx, bool) or not isinstance(choice_idx, int):
            raise ValueError(f"Geçersiz seçenek tipi: {qid}")
        if choice_idx < 0 or choice_idx >= len(options):
            raise ValueError(f"Seçenek aralığı dışında yanıt: {qid}")

        option_scores = options[choice_idx]["scores"]
        totals["kuru"] += option_scores["kuru"]
        totals["yagli"] += option_scores["yagli"]
        totals["hassas"] += option_scores["hassas"]

    kuru = totals["kuru"]
    yagli = totals["yagli"]
    hassas = totals["hassas"]

    # F2-G1-2 karar kuralları
    if kuru >= 8 and yagli >= 8 and abs(kuru - yagli) <= 2:
        skin_type = "karma"
    elif kuru < 6 and yagli < 6:
        skin_type = "normal"
    elif kuru > yagli:
        skin_type = "kuru"
    elif yagli > kuru:
        skin_type = "yagli"
    else:
        # 6 veya 7 puanda eşitlik durumunda her iki eğilim dengede olduğundan karma kabul edilir
        skin_type = "karma"

    sensitive = hassas >= 8
    info = SKIN_TYPE_INFO[skin_type]
    label = f"{info['label']} (Hassasiyet Eğilimli)" if sensitive else info["label"]

    return {
        "skin_type": skin_type,
        "sensitive": sensitive,
        "label": label,
        "scores": totals,
        "description": info["description"],
        "tips": list(info["tips"]),
        "sensitivity_info": SKIN_TYPE_INFO["hassas"] if sensitive else None,
    }
