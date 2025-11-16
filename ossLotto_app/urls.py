from django.urls import path
from . import views

urlpatterns = [
    path('accounts/signup/', views.signup, name='signup'),
    path('buy/', views.buy_ticket, name='buy_ticket'),
    path('buy/multi/', views.multi_buy, name='multi_buy'),
    path('buy/success/', views.buy_success, name='buy_success'),
    path('mypage/', views.mypage, name='mypage'),
    path('check/', views.check_result, name='check_result'),
]
