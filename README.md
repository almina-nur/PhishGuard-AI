
<div align="center">

# 🛡️ PhishGuard AI

**URL oltalama (phishing) tespiti, yapısal öznitelik analizi ve dayanıklı dağıtım.**

Python · scikit-learn (`HistGradientBoosting`) · Gradio · Hugging Face Spaces

[![Hugging Face Spaces](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-Canl%C4%B1%20Demo-ffc107?style=for-the-badge)](https://huggingface.co/spaces/alminanur/phishguard-ai)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-HistGradientBoosting-F7931E?logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![Gradio](https://img.shields.io/badge/Gradio-Web%20UI-FF7C00?style=for-the-badge)](https://www.gradio.app/)

</div>

---

## Bu proje neden var?

Oltalama (*phishing*) saldırılarında URL'ler çoğu zaman meşru alan adlarını taklit etmek için uzun alt alan adları, tireler, sayısal diziler, şüpheli parametreler, IP adresleri veya HTTP/HTTPS farkları gibi yapısal izler taşır. Ancak dağıtım ortamlarında yalnızca model dosyasını kaydetmek her zaman yeterli değildir; ortamlar arası `scikit-learn` sürüm uyuşmazlıkları veya donanım/runtime farkları servisin açılışta kırılmasına yol açabilir.

**PhishGuard AI**, girilen URL'lerden sayısal öznitelikler çıkaran, `Phishing (0)` ve `Legitimate (1)` sınıfları için olasılık tabanlı tahmin üreten ve sürüm uyuşmazlıklarına karşı yedek eğitim mekanizmasıyla ayakta kalan modüler bir URL analiz uygulamasıdır.

## ✨ Öne Çıkan Özellikler

| | |
|---|---|
| 🔍 **Öznitelik Çıkarımı** | URL, alan adı (*hostname*), yol (*path*) ve sorgu (*query*) uzunlukları ile yapısal karakter sayımları (`url_features.py`) |
| 🎯 **Sınıflandırma** | `HistGradientBoostingClassifier` ile `Phishing (0)` / `Legitimate (1)` tahmini ve sınıf olasılıkları |
| 🛡️ **Sürüm Dayanıklılığı** | `joblib` yükleme/serileştirme (`_loss` vb. sürüm farkı) hatalarında otomatik yedek eğitim akışı (`app.py`) |
| 📊 **Şeffaf İnceleme** | Her URL için çıkarılan tüm özellik değerlerini arayüzde tablo halinde görüntüleme |
| 🌐 **Canlı Arayüz** | Hazır örnek URL'lerle tek tıkla test edilebilen Gradio arayüzü (`Hugging Face Spaces`) |
| 📦 **Hafif Dağıtım** | Minimal bağımlılıklarla (`requirements.txt`) hızlı kurulum ve bulutta çalıştırma |

## 🚀 Hızlı Başlangıç

URL analizi için [Hugging Face Spaces demosunu](https://huggingface.co/spaces/alminanur/phishguard-ai) açabilirsin. Bu depo, veri denetimi ve keşif analizi için kullanılan notebook'u ve raporları içerir.

**Notebook'u çalıştırmak için** Git ve Python 3.10+ gerekir.

```bash
git clone https://github.com/almina-nur/PhishGuard-AI.git
cd PhishGuard-AI
python -m pip install -r requirements.txt notebook
python -m notebook notebooks/01_data_audit_and_eda.ipynb
```

## 📊 Değerlendirme ve Mühendislik Notları

> ⚠️ **Önemli not.** Mevcut sürüm, sözdizimsel/yapısal URL özelliklerinin uçtan uca akışını ve canlı arayüz kararlılığını doğrulamaya odaklanır. Gerçek dünyadaki farklı oltalama kampanyalarına karşı nihai genelleme başarımı için geniş kapsamlı, dengeli ve dış kaynaklı etiketli veri setleriyle değerlendirme gereklidir.

### Ne öğrendik ve nelerin doğrulanması gerekiyor?

1. **Sürüm uyumsuzlukları dağıtımı kırabilir.** Farklı `scikit-learn` sürümleri arasında serileştirilmiş ağaç/boosting modelleri yüklenirken iç modül uyumsuzlukları (`ModuleNotFoundError` vb.) ortaya çıkabiliyor. `app.py` içine eklenen güvenli yükleme + yedek eğitim (`fallback`) akışı sayesinde arayüzün çökmeden açılması sağlandı.
2. **Sözdizimsel özellikler tek başına tüm saldırıları kapsamaz.** URL uzunluğu, tire/rakam/nokta sayıları, HTTPS ve IP kullanımı güçlü başlangıç sinyalleri verir; ancak IDN/homograf saldırıları, yeni kaydedilmiş alan adları veya sayfa içeriği/DNS sinyalleri olmadan bazı gelişmiş oltalama URL'leri gözden kaçabilir.
3. **Gerçek dünya veri setiyle doğrulama şart.** Küçük veya sentetik örneklerle elde edilen yüksek skorlar gerçek trafikteki çeşitliliği temsil etmez; `Precision`, `Recall`, `F1-Score` ve `ROC-AUC` metriklerinin geniş ve bağımsız bir test setinde ölçülmesi gerekir.

### Alan adı ayrımıyla çevrimdışı değerlendirme

[UCI PhiUSIIL veri setinin](https://archive.ics.uci.edu/dataset/967/phiusil-phishing-url-dataset) ZIP dosyasını indir. Aşağıdaki komutlar Python 3.11 kullanır.

```sh
python -m pip install -r requirements-benchmark.txt
python -m unittest discover -s tests -v
python -m src.evaluate path/to/data.zip --output evaluation.json
```

- Değerlendirme, URL kök alan adına göre eğitim, doğrulama ve test kümelerini ayırır. Tekrarlanan URL'ler bir kez sayılır ve çelişen etiketli tekrarlar çıkarılır.
- Oltalama pozitif sınıftır. Varsayılan ayar, doğrulama kümesinde yanlış pozitif oranı en fazla %1 olan eşiklerden F1'i en yüksek olanı seçer.
- JSON raporu, dokunulmamış test kümesinde hem 0.5 eşiğinin hem seçilen eşiğin sonuçlarını, ROC-AUC ve ortalama precision ile birlikte verir. Doğrulamadaki %1 sınırı test kümesi için garanti değildir.
- Deney, URL metnini çevrimdışı işler ve bağlantıları ziyaret etmez. Kullanılan model bu deney için yeniden eğitilir. Hugging Face demosu ayrı bir dağıtımdır ve buradaki skorlar canlı demoya ait değildir.
- Ölçüm aynı açık veri kaynağı içindeki yeni alan adlarını kapsar. Farklı tarih veya veri kaynağındaki genelleme ayrıca test edilmelidir.

#### İlk doğrulanmış sonuç

[PhiUSIIL test raporu](reports/phiusil_evaluation.json), eğitimden ve doğrulamadan ayrı **42.062 URL** ve **35.088 alan adı** içerir. Test ROC-AUC değeri **0,8403**. [GitHub Actions çalıştırması](https://github.com/almina-nur/PhishGuard-AI/actions/runs/46174663970) altı testi ve veri seti değerlendirmesini tamamladı.

| Eşik | Yanlış pozitif | Kaçırılan oltalama | Test F1 |
| --- | ---: | ---: | ---: |
| 0,5000 | 378 | 6.238 | 0,7298 |
| 0,5747 | 268 | 6.334 | 0,7281 |

Seçilen eşik 110 daha az yanlış pozitif üretti ve 96 ek oltalama örneğini kaçırdı. Bu sonuç, eşiği belirlerken yanlış alarm ile kaçırılan olayların maliyetini birlikte değerlendirmenin neden önemli olduğunu gösterir.

## 🏗️ Mimari

```mermaid
flowchart LR
    U([Kullanıcı]) --> UI[Gradio Web Arayüzü<br/>app.py]
    UI --> FE[Öznitelik Çıkarımı<br/>url_features.py]
    FE --> ML{Model Yükleme<br/>phishguard_url_model.joblib}
    ML -->|Başarılı| INF[Tahmin & Olasılık]
    ML -->|Sürüm/Dosya Hatası| FB[Otomatik Yedek Eğitim] --> INF
    INF --> UI

```

### Depo yapısı

```text
PhishGuard-AI/
├── notebooks/01_data_audit_and_eda.ipynb
├── reports/figures/
├── reports/logs/
├── requirements.txt
└── README.md
```

## ⚠️ Bilinen Sınırlamalar

* Yalnızca URL metninden çıkarılan yapısal/sözdizimsel özellikler kullanılır; sayfa içeriği, WHOIS/DNS geçmişi veya sertifika analizi yapılmaz.
* Geniş, çok kaynaklı gerçek oltalama veri setleriyle kapsamlı benchmark raporları henüz eklenmemiştir.
* Güvenlik uyarısı: Bu uygulama analiz ve karar destek amaçlıdır; kurumsal ağ, tarayıcı veya e-posta güvenlik sistemlerinin tek başına yerine geçmez.

## 🗺️ Yol Haritası

**Tamamlananlar**

* [x] `url_features.py` öznitelik çıkarım modülünün oluşturulması
* [x] `HistGradientBoostingClassifier` sınıflandırma ve olasılık çıktısı akışı
* [x] `scikit-learn` sürüm uyumsuzluklarına karşı otomatik yedek (`fallback`) mekanizması
* [x] Gradio arayüzünün Hugging Face Spaces üzerinde yayına alınması

**Sıradaki Adımlar**

* [ ] Geniş ve dengeli açık oltalama/meşru URL veri setleriyle yeniden eğitim ve `F1 / ROC-AUC` raporlaması
* [ ] Alan adı entropisi, TLD/alt alan adı derinliği ve kısaltılmış URL sinyalleriyle öznitelik setinin genişletilmesi
* [x] Ayrı doğrulama kümesinde eşik seçimi ve test kümesinde yanlış pozitif / yanlış negatif analizi
* [x] URL öznitelikleri ve değerlendirme için otomatik testler ve CI iş akışı

## 🤝 Katkı Sağlama

Öneriler, hata bildirimleri ve pull request'ler memnuniyetle karşılanır. Büyük değişiklikler için önce bir *issue* açarak kapsamı paylaşabilirsin.
