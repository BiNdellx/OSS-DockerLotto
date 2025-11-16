# ossLotto/urls.py
from django.contrib import admin
from django.urls import path, include
from ossLotto_app.views import CustomLoginView  # ✅ 추가
from django.contrib.auth.views import LogoutView

urlpatterns = [
    path('admin/', admin.site.urls),

    # ✅ 로그인 / 로그아웃 (커스텀 뷰 연결)
    path('accounts/login/', CustomLoginView.as_view(), name='login'),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),

    # 앱 라우팅
    path('', include('ossLotto_app.urls')),
]
