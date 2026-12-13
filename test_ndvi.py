import numpy as np
import pytest
from ndvi_hesapla import (
    dn_to_reflectance,
    gecersiz_piksel_maskesi,
    ndvi_hesapla,
)


def test_dn_to_reflectance_ve_ndvi_elle_hesap():
    # Örnek DN değerleri:
    # dn = 20000 -> refl = 20000 * 0.0000275 - 0.2 = 0.35
    # dn = 30000 -> refl = 30000 * 0.0000275 - 0.2 = 0.625
    # Elle NDVI = (0.625 - 0.35) / (0.625 + 0.35) = 0.275 / 0.975 = 0.28205128...
    red_raw = np.array([[20000]], dtype=np.float32)
    nir_raw = np.array([[30000]], dtype=np.float32)
    qa = np.array([[0]], dtype=np.uint16)

    red = dn_to_reflectance(red_raw)
    nir = dn_to_reflectance(nir_raw)
    gecersiz = gecersiz_piksel_maskesi(red_raw, nir_raw, qa)
    ndvi = ndvi_hesapla(red, nir, gecersiz)

    beklenen_ndvi = (0.625 - 0.35) / (0.625 + 0.35)
    assert not gecersiz[0, 0]
    assert ndvi[0, 0] == pytest.approx(beklenen_ndvi, rel=1e-5)


def test_qa_pixel_bulut_ve_golge_maskeleme():
    red_raw = np.array([[15000, 15000, 15000]], dtype=np.float32)
    nir_raw = np.array([[25000, 25000, 25000]], dtype=np.float32)
    # 0: temiz (QA=0), 1: Cloud (bit 3 -> 8), 2: Cloud Shadow (bit 4 -> 16)
    qa = np.array([[0, 1 << 3, 1 << 4]], dtype=np.uint16)

    gecersiz = gecersiz_piksel_maskesi(red_raw, nir_raw, qa)
    ndvi = ndvi_hesapla(dn_to_reflectance(red_raw), dn_to_reflectance(nir_raw), gecersiz)

    assert not gecersiz[0, 0]
    assert gecersiz[0, 1]
    assert gecersiz[0, 2]
    assert not np.isnan(ndvi[0, 0])
    assert np.isnan(ndvi[0, 1])
    assert np.isnan(ndvi[0, 2])