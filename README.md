# PhishGuard AI

URL metninden oltalama tespiti üzerine çevrimdışı bir değerlendirme projesi. Bu depoda veri denetimi ve keşif notebook'u, yerel öznitelik çıkarımı, model değerlendirme kodu ve testler bulunur.

**Canlı demo:** [Hugging Face Spaces](https://huggingface.co/spaces/alminanur/phishguard-ai). Gradio uygulamasının dağıtımı ve kaynak dosyaları bu ayrı Space'te yönetilir.

## Depo içeriği

- [Keşif ve veri denetimi notebook'u](notebooks/01_data_audit_and_eda.ipynb) ilk Colab çalışmasıdır. Veri dosyası yollarını kendi ortamına göre düzenle.
- [Öznitelik çıkarımı](src/url_features.py) ve [değerlendirme komutu](src/evaluate.py) bu depodaki çevrimdışı uygulamadır.
- [Testler](tests/test_evaluate.py) ve [GitHub Actions iş akışı](.github/workflows/evaluation.yml) değerlendirmeyi denetler.
- [Sonuç raporu](reports/phiusil_evaluation.json) deney koşullarını ve toplu ölçümleri içerir.

## Değerlendirme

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

## Bağımsız veri setiyle değerlendirme

```sh
python -m src.evaluate path/to/phiusil.zip --external-csv path/to/external.csv --output evaluation.json
```

Dış CSV dosyası `URL,label` sütunlarını kullanır. UCI etiket düzeninde `0` oltalama, `1` meşru kayıttır. Dosyanın kaynağını ve toplama dönemini raporla. Komut ana veri setindeki alan adlarıyla örtüşen dış kayıtları çıkarır, kalan kayıtları ana doğrulama kümesinde seçilen sabit eşikle puanlar ve sonucu `external` alanına yazar. Etiketler ve URL'ler çevrimdışı işlenir. Yukarıdaki sayılar PhiUSIIL deneyine aittir.

## Yol haritası

- [x] Açık veri setinde alan adı ayrımıyla eğitim, doğrulama ve test
- [x] Eşik seçimi ve yanlış pozitif / yanlış negatif analizi
- [x] URL öznitelikleri ve değerlendirme için otomatik testler ve CI
- [ ] Bağımsız bir veri kaynağında ve farklı zaman aralıklarında genelleme ölçümü
