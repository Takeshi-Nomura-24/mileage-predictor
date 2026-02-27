from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static  # ← 追加

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('predict.urls', namespace='predict')),
] + static(settings.STATIC_URL, document_root=settings.BASE_DIR / 'static')  # ← 追加