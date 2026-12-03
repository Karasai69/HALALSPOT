from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    # Подключаем стандартные маршруты Django auth (сюда входят login, logout, password_change и т.д.)
    path('accounts/', include('django.contrib.auth.urls')),

    # Подключаем маршруты вашего приложения core
    path('', include('core.urls')),
]