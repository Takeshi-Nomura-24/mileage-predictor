from django.db import models
from django.utils import timezone  # ← 追加


class PredResult(models.Model):

    # ── 連続値パラメータ ──────────────────────────────────────────
    displacement    = models.FloatField(verbose_name='排気量 (cubic inches)')
    horsepower      = models.FloatField(verbose_name='馬力 (hp)')
    weight          = models.FloatField(verbose_name='車重 (lbs)')
    acceleration    = models.FloatField(verbose_name='加速性能 (0-60mph, sec)')
    model_year      = models.IntegerField(verbose_name='モデル年式')

    # ── カテゴリパラメータ（元の値を保存） ────────────────────────
    cylinders       = models.IntegerField(verbose_name='シリンダー数')
    origin          = models.IntegerField(verbose_name='産地 (1=米, 2=欧, 3=日)')

    # ── ワンホットエンコード：シリンダー数 ───────────────────────
    cylinders_3     = models.BooleanField(default=False)
    cylinders_4     = models.BooleanField(default=False)
    cylinders_5     = models.BooleanField(default=False)
    cylinders_6     = models.BooleanField(default=False)
    cylinders_8     = models.BooleanField(default=False)

    # ── ワンホットエンコード：産地 ───────────────────────────────
    origin_1        = models.BooleanField(default=False)
    origin_2        = models.BooleanField(default=False)
    origin_3        = models.BooleanField(default=False)

    # ── 予測結果 ──────────────────────────────────────────────────
    mileage_of_cars = models.FloatField(verbose_name='予測燃費 (miles/gallon)')

    # ── 管理用 ────────────────────────────────────────────────────
    created_at      = models.DateTimeField(default=timezone.now, verbose_name='予測日時')  # auto_now_add → default

    class Meta:
        verbose_name        = '予測結果'
        verbose_name_plural = '予測結果一覧'
        ordering            = ['-created_at']

    def __str__(self):
        return f'{self.created_at:%Y-%m-%d %H:%M}  {self.mileage_of_cars} mpg'