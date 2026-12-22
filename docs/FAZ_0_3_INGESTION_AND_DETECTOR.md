# FAZ 0.3 — Giriş Kuyruğu ve Detector Sınırı

## Detector sözleşmesi

Detector adapter yalnız kabul edilmiş bir kare referansı alır ve immutable `DetectionEvidence` demeti döndürür.

Çıktı için zorunlu kurallar:

- detector kimliği boş olamaz,
- çıktı mutable liste olamaz,
- her öğe doğrulanmış `DetectionEvidence` olmalıdır,
- detection kaynağı gözlenen kare kaynağıyla birebir aynı olmalıdır,
- detection kimlikleri benzersiz olmalıdır.

Detector sonucu karar, kimlik teşhisi, görev veya uçuş komutu değildir.

## Sınırlı kare kuyruğu

Kuyruk yalnız metadata ve payload referansı taşır; görüntü baytlarını saklamaz. Varsayılan davranış `reject-new` yöntemidir. Kapasite dolduğunda daha önce kabul edilmiş kare sessizce atılmaz.

Açık sonuçlar:

- `ACCEPTED`
- `REJECTED_STALE`
- `REJECTED_OUT_OF_ORDER`
- `REJECTED_DUPLICATE`
- `REJECTED_FULL`

Aynı sensör için kabul edilen capture zamanı kesin biçimde artmalıdır. Farklı sensörlerin zaman sıraları birbirinden bağımsızdır. Kabul edilmiş bir kare kuyruktan çıkarılsa bile aynı sensör/kare kimliği tekrar kabul edilmez.

## Doğrulama

İlk tam çalışmada bir öncelik hatası yakalandı: hem eski hem sıra dışı olan kare `STALE` sınıflandırılıyordu. Karar önceliği `OUT_OF_ORDER` olacak şekilde düzeltildi.

Düzeltme sonrasında GitHub dalındaki gerçek kaynaklarla:

```text
33 tests PASS
compileall PASS
```

Bu faz kamera açma, görüntü çözme, ağdan veri alma, gerçek model çalıştırma veya uçuş entegrasyonu içermez.
