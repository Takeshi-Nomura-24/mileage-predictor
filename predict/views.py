from django.shortcuts import render
from django.views.decorators.http import require_POST
from django.conf import settings
import joblib
import os
import logging

from .models import PredResult

logger = logging.getLogger(__name__)

# ── MLモデルのパス（最上層 = BASE_DIRに配置）─────────────────────────────
SCALER_PATH = os.path.join(settings.BASE_DIR, 'STDScaler.pkl')
MODEL_PATH  = os.path.join(settings.BASE_DIR, 'RFR_model.pkl')

# ── モデルはモジュールロード時に一度だけ読み込む ─────────────────────────
try:
    STD_SCALER = joblib.load(SCALER_PATH)
    RFR_MODEL  = joblib.load(MODEL_PATH)
    logger.info('MLモデルの読み込みに成功しました。')
except FileNotFoundError as e:
    logger.critical(f'pklファイルが見つかりません: {e}')
    STD_SCALER = None
    RFR_MODEL  = None
except Exception as e:
    logger.critical(f'MLモデルの読み込みに失敗しました: {e}')
    STD_SCALER = None
    RFR_MODEL  = None

# ── 定数定義 ──────────────────────────────────────────────────────────────
VALID_CYLINDERS   = [3, 4, 5, 6, 8]
VALID_ORIGINS     = [1, 2, 3]
CYLINDERS_CHOICES = [(3, '3気筒'), (4, '4気筒'), (5, '5気筒'), (6, '6気筒'), (8, '8気筒')]
ORIGIN_CHOICES    = [(1, 'USA'), (2, 'Europe'), (3, 'Japan')]


# ── ユーティリティ関数 ────────────────────────────────────────────────────
def one_hot_encode(value: int, categories: list) -> list:
    """カテゴリ値をワンホットエンコードしたリストを返す"""
    return [1 if value == cat else 0 for cat in categories]


def parse_request_params(request) -> dict:
    """リクエストから予測に必要なパラメータを取得・バリデーションする"""
    required_fields = ['displacement', 'horsepower', 'weight',
                       'acceleration', 'model_year', 'cylinders', 'origin']
    params = {}
    for field in required_fields:
        value = request.POST.get(field)
        if value is None:
            raise ValueError(f'パラメータ "{field}" が見つかりません。')
        try:
            params[field] = float(value)
        except ValueError:
            raise ValueError(f'パラメータ "{field}" には数値を入力してください。')

    if int(params['cylinders']) not in VALID_CYLINDERS:
        raise ValueError(f'シリンダー数は {VALID_CYLINDERS} のいずれかを入力してください。')
    if int(params['origin']) not in VALID_ORIGINS:
        raise ValueError(f'産地は {VALID_ORIGINS} のいずれかを入力してください。')
    return params


def get_form_context(result: str, result_type: str = 'info') -> dict:
    """
    フォーム描画に必要な共通コンテキストを返す
    result_type: 'info'（案内）| 'success'（予測成功）| 'danger'（エラー）
    """
    return {
        'result'           : result,
        'result_type'      : result_type,
        'cylinders_choices': CYLINDERS_CHOICES,
        'origin_choices'   : ORIGIN_CHOICES,
    }


# ── ビュー ────────────────────────────────────────────────────────────────
def home(request):
    context = get_form_context(
        result='車のパラメータを入力して予測を実行してください',
        result_type='info',  # 初期表示は青いインフォメッセージ
    )
    return render(request, 'home.html', context)


@require_POST
def predict(request):

    # モデルロードチェック
    if STD_SCALER is None or RFR_MODEL is None:
        context = get_form_context(
            result='モデルの読み込みに失敗しています。管理者に連絡してください。',
            result_type='danger',
        )
        return render(request, 'home.html', context)

    # パラメータ取得・バリデーション
    try:
        params = parse_request_params(request)
    except ValueError as e:
        context = get_form_context(result=str(e), result_type='danger')
        return render(request, 'home.html', context)

    # ── ワンホットエンコーディング ──
    cylinders_encoded = one_hot_encode(int(params['cylinders']), VALID_CYLINDERS)
    origin_encoded    = one_hot_encode(int(params['origin']),    VALID_ORIGINS)

    # ── 標準化 ──
    continuous_features = [[
        params['displacement'], params['horsepower'], params['weight'],
        params['acceleration'], params['model_year']
    ]]
    try:
        scaled_features = STD_SCALER.transform(continuous_features)[0].tolist()
    except Exception as e:
        logger.error(f'標準化処理でエラーが発生しました: {e}')
        context = get_form_context(result='標準化処理中にエラーが発生しました。', result_type='danger')
        return render(request, 'home.html', context)

    # ── 推論 ──
    model_input = [scaled_features + cylinders_encoded + origin_encoded]
    try:
        result          = RFR_MODEL.predict(model_input)
        mileage_of_cars = round(float(result[0]), 2)
    except Exception as e:
        logger.error(f'推論処理でエラーが発生しました: {e}')
        context = get_form_context(result='予測処理中にエラーが発生しました。', result_type='danger')
        return render(request, 'home.html', context)

    # ── DB保存 ──
    cyl = dict(zip([f'cylinders_{c}' for c in VALID_CYLINDERS], cylinders_encoded))
    org = dict(zip([f'origin_{o}'    for o in VALID_ORIGINS],   origin_encoded))
    try:
        PredResult.objects.create(
            displacement=params['displacement'],
            horsepower=params['horsepower'],
            weight=params['weight'],
            acceleration=params['acceleration'],
            model_year=int(params['model_year']),
            cylinders=int(params['cylinders']),
            origin=int(params['origin']),
            mileage_of_cars=mileage_of_cars,
            **cyl,
            **org,
        )
    except Exception as e:
        logger.error(f'DB保存でエラーが発生しました: {e}')

    context = get_form_context(
        result=f'予測結果は {mileage_of_cars} miles/gallon です。',
        result_type='success',  # 予測成功は緑
    )
    return render(request, 'home.html', context)


def data_base(request):
    data = {'dataset': PredResult.objects.all()}
    return render(request, 'data_base.html', data)