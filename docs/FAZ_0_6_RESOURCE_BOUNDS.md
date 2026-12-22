# FAZ 0.6 — Çalışma Zamanı Kaynak Sınırları

## Denetim bulguları

FAZ 0 kaynak incelemesinde iki uzun-süre bellek riski bulundu:

1. Kabul edilmiş sensör/kare kimlikleri süresiz saklanıyordu.
2. `STALE` takip kayıtları süresiz bellekte kalıyordu.

Bu davranışlar kısa sentetik testlerde sorun oluşturmasa da sürekli çalışan bir gözlem sisteminde sınırsız büyümeye yol açabilirdi.

## Düzeltmeler

### Replay geçmişi

`IngestionConfig.replay_window_size` eklendi.

- Varsayılan değer: 1024 kabul edilmiş kare kimliği.
- Geçmiş FIFO düzeninde sınırlandırılır.
- Pencereden çıkan eski bir kare aynı sensörde yeniden sunulursa artan zaman kapısı nedeniyle yine fail-closed `OUT_OF_ORDER` reddi alır.
- Kuyruk kapasitesi ve replay geçmişi birbirinden ayrıdır.

### STALE takip saklama

`LifecycleConfig.stale_retention_cycles` eklendi.

- Varsayılan değer: 2 STALE çevrimi.
- Takip önce `LOST`, sonra `STALE` olur.
- Belirlenen STALE görünürlük süresinden sonra aktif bellekten kaldırılır.
- Kaldırma uçuş, görev veya olay kararı üretmez.

## GitHub dal taraması

AYZERS-PILOT, AYZERS-NAVIGASYON ve AYZERS-OTONOM-HEDEF-TAKIP-SISTEMI içindeki bütün görünür dallar tarandı. Bildirilen ortak harita/KARTAL-6X R2 yerel entegrasyon kaynakları bu dallarda bulunmadı. Entegrasyon, Issue #2 kapsamındaki yerel aday olarak HOLD durumundadır.

## Doğrulama

GitHub dalındaki gerçek kaynaklarla:

```text
46 tests PASS
compileall PASS
synthetic example PASS
audit_verified=True
```
