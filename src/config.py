"""Barcha sozlamalar bir joyda."""
from dataclasses import dataclass


@dataclass
class Config:
    max_side: int = 1024            # katta rasmlar shu o'lchamgacha kichraytiriladi
    blur_sigma: float = 2.0         # ExG xaritasini yumshatish (shovqinga qarshi)
    exg_drop_thr: float = 0.15      # ExG shu qiymatdan ko'p tushsa -> zararlangan deb hisoblanadi
    veg_thr_min: float = 0.10       # o'simlik chegarasi (Otsu) uchun pastki chegara
    veg_thr_max: float = 0.30       # o'simlik chegarasi (Otsu) uchun yuqori chegara
    min_blob_area: int = 150        # shundan kichik o'choqlar shovqin deb tashlanadi (piksel)
    changed_min_percent: float = 0.5  # zararlangan ulush shundan kam bo'lsa -> "o'zgarish yo'q"
    border_erode: int = 7           # moslashtirishdan keyingi chekka artefaktlarni kesish (piksel)
