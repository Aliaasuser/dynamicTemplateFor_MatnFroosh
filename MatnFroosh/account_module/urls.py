from django.urls import path
from . import views

urlpatterns = [
    path('account-activation/<str:email_active_code>/', views.account_activation, name='account_activation_page'),
    path('forgot-password/', views.ForgotPassword_view.as_view(), name='forgot_password_page'),
    path('forgot-password/<str:email_active_code>/', views.ForgotPassword_view.as_view(), name='reset_password_page'),
    path('dashboard/', views.Dashboard_view.as_view(), name='dashboard_page'),
    path('dashboard/remove-my-avatar/', views.remove_my_avatar, name='remove_my_avatar'),
    
    path('basket/', views.ShoppingBasket_view.as_view(), name='shopping_basket_page'),
    path('basket/remove-from-basket/', views.remove_from_basket, name='remove_from_basket'),
    path('basket/remove-basket-discount/', views.remove_basket_discount, name='remove_basket_discount'),
    path('basket/add-basket-discount/', views.add_basket_discount, name='add_basket_discount'),
    path('basket/emptying-basket/', views.emptying_basket, name='emptying_basket'),
    path('basket/check-basket/', views.check_basket, name='check_basket'),

    path('settings/', views.Dashboard_view.as_view(), name='settings_page'),
    path('news/', views.Dashboard_view.as_view(), name='news_page'),
    path('my-products/', views.Dashboard_view.as_view(), name='my_products_page'),
    path('previous-buys/', views.Dashboard_view.as_view(), name='previous_buys_page'),
    path('support/', views.Dashboard_view.as_view(), name='support_page'),
]