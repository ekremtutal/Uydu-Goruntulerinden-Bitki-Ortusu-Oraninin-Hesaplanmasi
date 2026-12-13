import glob
import json
import os
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.mask import mask
from rasterio.warp import transform_geom

KLASOR = os.path.dirname(os.path.abspath(__file__))
PIKSEL_ALANI_M2 = 30.0 * 30.0  # Landsat 30m x 30m = 900 m²


def dosya_bul(desen: str) -> str:
  eslesenler = glob.glob(os.path.join(KLASOR, desen))
  if not eslesenler:
    raise FileNotFoundError(f"Dosya bulunamadı: {desen}")
  return eslesenler[0]


def geojson_yukle(yol: str) -> list:
  with open(yol, "r", encoding="utf-8") as f:
    gj = json.load(f)
  if gj.get("type") == "FeatureCollection":
    return [feat["geometry"] for feat in gj["features"]]
  if gj.get("type") == "Feature":
    return [gj["geometry"]]
  return [gj]


def dn_to_reflectance(dn: np.ndarray) -> np.ndarray:
  return dn.astype(np.float32) * 0.0000275 - 0.2


def gecersiz_piksel_maskesi(
    red_raw: np.ndarray,
    nir_raw: np.ndarray,
    qa: np.ndarray,
    radsat: np.ndarray | None = None,
) -> np.ndarray:
  # QA_PIXEL bitleri: 0=Fill, 1=Dilated Cloud, 2=Cirrus, 3=Cloud, 4=Cloud Shadow, 5=Snow
  qa_gecersiz = np.zeros(qa.shape, dtype=bool)
  for bit in range(6):
    qa_gecersiz |= (qa & (1 << bit)) != 0

  doygun_gecersiz = np.zeros(qa.shape, dtype=bool)
  if radsat is not None:
    doygun_gecersiz = radsat != 0

  return qa_gecersiz | doygun_gecersiz | (red_raw <= 0) | (nir_raw <= 0)


def ndvi_hesapla(red: np.ndarray, nir: np.ndarray, gecersiz: np.ndarray) -> np.ndarray:
  payda = nir + red
  gecerli = (~gecersiz) & (np.abs(payda) > 1e-4)
  ndvi = np.full(red.shape, np.nan, dtype=np.float32)
  ndvi[gecerli] = np.clip((nir[gecerli] - red[gecerli]) / payda[gecerli], -1.0, 1.0)
  return ndvi


def geotiff_kaydet(
    yol: str, veri: np.ndarray, profil: dict, nodata_degeri: float = -9999.0
) -> None:
  cikti = np.where(np.isnan(veri), nodata_degeri, veri).astype(np.float32)
  yeni_profil = profil.copy()
  yeni_profil.update(
      driver="GTiff",
      dtype="float32",
      count=1,
      nodata=nodata_degeri,
      compress="lzw",
  )
  with rasterio.open(yol, "w", **yeni_profil) as dst:
    dst.write(cikti, 1)


def haritalari_kaydet(
    ndvi: np.ndarray, sinif: np.ndarray, varsayilan_esik: float
) -> tuple[str, str]:
  # 1. Renklendirilmiş NDVI Haritası
  plt.figure(figsize=(7, 6))
  im = plt.imshow(ndvi, cmap="RdYlGn", vmin=-0.2, vmax=0.8)
  plt.colorbar(im, label="NDVI")
  plt.title("Çalışma Alanı NDVI (7 Haziran 2026, Landsat 9)")
  plt.axis("off")
  ndvi_png = os.path.join(KLASOR, "calisma_alani_ndvi.png")
  plt.savefig(ndvi_png, dpi=200, bbox_inches="tight")
  plt.close()

  # 2. Bitki Örtüsü Sınıflandırma Haritası (0: Maskeli, 1: Bitki Dışı, 2: Bitki Örtüsü)
  plt.figure(figsize=(7, 6))
  cmap_sinif = plt.matplotlib.colors.ListedColormap(
      ["#d3d3d3", "#d95f02", "#1b9e77"]
  )
  im2 = plt.imshow(sinif, cmap=cmap_sinif, vmin=0, vmax=2)
  cbar = plt.colorbar(im2, ticks=[0.33, 1.0, 1.67])
  cbar.ax.set_yticklabels(["Maskeli", f"NDVI <= {varsayilan_esik:.2f}", f"NDVI > {varsayilan_esik:.2f}"])
  plt.title(f"Bitki Örtüsü Sınıflandırması (Eşik: {varsayilan_esik:.2f})")
  plt.axis("off")
  sinif_png = os.path.join(KLASOR, "siniflandirma_haritasi.png")
  plt.savefig(sinif_png, dpi=200, bbox_inches="tight")
  plt.close()

  return ndvi_png, sinif_png


def main(varsayilan_esik: float = 0.30) -> None:
  b4_yolu = dosya_bul("*_SR_B4.TIF")
  b5_yolu = dosya_bul("*_SR_B5.TIF")
  qa_yolu = dosya_bul("*_QA_PIXEL.TIF")
  radsat_adaylari = glob.glob(os.path.join(KLASOR, "*_QA_RADSAT.TIF"))
  radsat_yolu = radsat_adaylari[0] if radsat_adaylari else None

  geojson_aday = os.path.join(KLASOR, "calisma_alani.geojson")
  geojson_yolu = (
      geojson_aday if os.path.exists(geojson_aday) else os.path.join(KLASOR, "Untitled.geojson")
  )
  geometriler = geojson_yukle(geojson_yolu)

  with (
      rasterio.open(b4_yolu) as src_red,
      rasterio.open(b5_yolu) as src_nir,
      rasterio.open(qa_yolu) as src_qa,
  ):
    donusmus_geom = [
        transform_geom("EPSG:4326", src_red.crs, g) for g in geometriler
    ]
    red_crop, out_transform = mask(src_red, donusmus_geom, crop=True)
    nir_crop, _ = mask(src_nir, donusmus_geom, crop=True)
    qa_crop, _ = mask(src_qa, donusmus_geom, crop=True)

    if radsat_yolu is not None:
      with rasterio.open(radsat_yolu) as src_radsat:
        radsat_crop, _ = mask(src_radsat, donusmus_geom, crop=True)
        radsat_raw = radsat_crop[0]
    else:
      radsat_raw = None

    profil = src_red.meta.copy()
    profil.update(
        height=red_crop.shape[1],
        width=red_crop.shape[2],
        transform=out_transform,
    )

  red_raw = red_crop[0]
  nir_raw = nir_crop[0]
  qa = qa_crop[0]

  red = dn_to_reflectance(red_raw)
  nir = dn_to_reflectance(nir_raw)
  gecersiz = gecersiz_piksel_maskesi(red_raw, nir_raw, qa, radsat_raw)
  ndvi = ndvi_hesapla(red, nir, gecersiz)

  toplam_piksel = int(ndvi.size)
  maskelenen_piksel = int(np.sum(np.isnan(ndvi)))
  gecerli_piksel = int(toplam_piksel - maskelenen_piksel)
  maskelenen_oran = (maskelenen_piksel / toplam_piksel) * 100.0
  gecerli_ndvi = ndvi[~np.isnan(ndvi)]

  print(f"Kırpılan toplam piksel: {toplam_piksel}")
  print(f"Geçerli piksel: {gecerli_piksel} | Maskelenen piksel: {maskelenen_piksel} (%{maskelenen_oran:.2f})")
  print(
      f"NDVI Min: {np.nanmin(ndvi):.3f} | Max: {np.nanmax(ndvi):.3f} | Ortalama: {np.nanmean(ndvi):.3f}"
  )
  print("\n--- Eşik Karşılaştırma Tablosu (Geçerli Pikseller Üzerinden) ---")
  for esik in [0.20, 0.30, 0.40]:
    bitki_piksel = int(np.sum(gecerli_ndvi > esik))
    oran = (bitki_piksel / gecerli_piksel) * 100.0
    alan_ha = (bitki_piksel * PIKSEL_ALANI_M2) / 1e4
    alan_km2 = (bitki_piksel * PIKSEL_ALANI_M2) / 1e6
    print(
        f"Eşik > {esik:.2f}: %{oran:.2f} | {alan_ha:.1f} ha ({alan_km2:.2f} km²)"
    )

  # Sınıflandırma matrisi (0: Maskeli, 1: Bitki dışı, 2: Bitki örtüsü)
  sinif = np.zeros(ndvi.shape, dtype=np.uint8)
  gecerli_mask = ~np.isnan(ndvi)
  sinif[gecerli_mask & (ndvi <= varsayilan_esik)] = 1
  sinif[gecerli_mask & (ndvi > varsayilan_esik)] = 2

  tif_yolu = os.path.join(KLASOR, "ndvi_calisma_alani.tif")
  geotiff_kaydet(tif_yolu, ndvi, profil)
  ndvi_png, sinif_png = haritalari_kaydet(ndvi, sinif, varsayilan_esik)

  print(f"\nGeoTIFF kaydedildi: {tif_yolu}")
  print(f"NDVI PNG kaydedildi: {ndvi_png}")
  print(f"Sınıflandırma PNG kaydedildi: {sinif_png}")


if __name__ == "__main__":
  main(varsayilan_esik=0.30)