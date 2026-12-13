import csv
import os
import numpy as np
import rasterio
from rasterio.warp import transform

KLASOR = os.path.dirname(os.path.abspath(__file__))
TIF_YOLU = os.path.join(KLASOR, "ndvi_calisma_alani.tif")
CSV_YOLU = os.path.join(KLASOR, "kontrol_noktalari.csv")
ESIK = 0.30
NOKTA_SAYISI = 36


def main():
  with rasterio.open(TIF_YOLU) as src:
    ndvi = src.read(1).astype(np.float32)
    nodata = src.nodata
    crs = src.crs
    transform_affine = src.transform

  gecerli_mask = ~np.isnan(ndvi)
  if nodata is not None:
    gecerli_mask &= ~np.isclose(ndvi, nodata)

  satirlar, sutunlar = np.where(gecerli_mask)
  rng = np.random.default_rng(42)
  secilen = rng.choice(len(satirlar), size=NOKTA_SAYISI, replace=False)

  r_idx = satirlar[secilen]
  c_idx = sutunlar[secilen]

  xs, ys = rasterio.transform.xy(transform_affine, r_idx, c_idx, offset="center")
  lons, lats = transform(crs, "EPSG:4326", xs, ys)

  with open(CSV_YOLU, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(
        ["no", "enlem", "boylam", "ndvi", "model_sinif", "referans_sinif"]
    )
    for i in range(NOKTA_SAYISI):
      ndvi_val = float(ndvi[r_idx[i], c_idx[i]])
      model_sinif = 1 if ndvi_val > ESIK else 0
      # referans_sinif: 1 = Bitkili, 0 = Bitkisiz (Google Earth / haritadan kontrol edip yazılacak)
      writer.writerow([
          i + 1,
          round(float(lats[i]), 6),
          round(float(lons[i]), 6),
          round(ndvi_val, 4),
          model_sinif,
          "",
      ])

  print(f"{NOKTA_SAYISI} kontrol noktası oluşturuldu: {CSV_YOLU}")


if __name__ == "__main__":
  main()