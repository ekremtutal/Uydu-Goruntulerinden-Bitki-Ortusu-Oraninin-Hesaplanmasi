# Uydu Görüntülerinden Bitki Örtüsü Oranının Hesaplanması

Fırat Üniversitesi Bilgisayar Mühendisliği Tasarım Dersi kapsamında, **Landsat 9 Collection 2 Level-2** (`SR_B4`, `SR_B5`, `QA_PIXEL`, `QA_RADSAT`, `MTL.txt`) uydu verileri ve çalışma alanı GeoJSON sınırı kullanılarak NDVI ve bitki örtüsü alanı hesaplayan Python projesi.

## Metodoloji ve Veri İşleme

* **Koordinat Sistemi ve Kırpma:** Çalışma alanı poligonu (`EPSG:4326`) raster koordinat sistemine (`EPSG:32637` — UTM Zone 37N) dönüştürülerek bantlar çalışma alanına kırpılır.
* **Yüzey Yansıtımı Dönüşümü:** Dijital sayılar (`DN`) ölçek faktörü uygulanarak yüzey yansıtımına çevrilir:
  $$\rho = \text{DN} \times 0.0000275 - 0.2$$
* **Piksel Maskeleme:** `QA_PIXEL` kalite bitleri (0: Fill, 1: Dilated Cloud, 2: Cirrus, 3: Cloud, 4: Cloud Shadow, 5: Snow), `QA_RADSAT` doygunluk uyarıları ve sıfır/negatif bant değerleri maskelenir.
* **NDVI Hesabı ve Sınıflandırma:** Geçerli pikseller için $\text{NDVI} = \frac{\text{NIR} - \text{Red}}{\text{NIR} + \text{Red}}$ hesaplanır (`30m × 30m = 900 m²` piksel alanı ile `ha` ve `km²` dönüşümü yapılır).

## Analiz Sonuçları (Landsat 9 — 7 Haziran 2026)

* **Kırpılan Toplam Piksel:** `86,478`
* **Geçerli Piksel:** `65,848` | **Maskelenen Piksel:** `20,630` (`%23.86`)
* **NDVI İstatistikleri:** Min: `-0.059` | Max: `1.000` | Ortalama: `0.339`
* **GeoTIFF Bilgileri:** `ndvi_calisma_alani.tif` (`EPSG:32637`, `406 × 213` piksel, `NoData: -9999.0`, LZW sıkıştırmalı)

| NDVI Eşiği | Bitki Örtüsü Oranı | Alan (Hektar) | Alan ($\text{km}^2$) |
| :--- | :---: | :---: | :---: |
| **$\text{NDVI} > 0.20$** | `%76.09` | `4509.6 ha` | `45.10 km²` |
| **$\text{NDVI} > 0.30$** | `%54.59` | `3235.1 ha` | `32.35 km²` |
| **$\text{NDVI} > 0.40$** | `%34.33` | `2034.3 ha` | `20.34 km²` |

## Doğruluk Analizi (36 Kontrol Noktası)

* **Genel Doğruluk (Overall Accuracy):** `%94.44`
* **Kappa Katsayısı:** `0.8861`
* **Bitkili Sınıfı:** Kullanıcı Doğruluğu (UA): `%87.50` | Üretici Doğruluğu (PA): `%100.00`
* **Bitkisiz Sınıfı:** Kullanıcı Doğruluğu (UA): `%100.00` | Üretici Doğruluğu (PA): `%90.91`

## Proje Yapısı

* `ndvi_hesapla.py`: Kırpma, maskeleme, NDVI hesabı, eşik tabloları, GeoTIFF ve harita görselleri üretimi
* `dogruluk_hazirla.py` & `dogruluk_hesapla.py`: Kontrol noktası üretimi, hata matrisi, OA ve Kappa hesabı
* `test_ndvi.py`: `pytest` birim testleri
* `calisma_alani_ndvi.png` & `siniflandirma_haritasi.png`: Üretilen harita çıktıları
* `requirements.txt`: Gerekli Python paketleri

## Kurulum ve Kullanım

```bash
pip install -r requirements.txt
python ndvi_hesapla.py
python dogruluk_hazirla.py
python dogruluk_hesapla.py
