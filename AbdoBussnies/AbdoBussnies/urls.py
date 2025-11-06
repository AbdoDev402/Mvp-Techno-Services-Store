from django.urls import path, include
from django.contrib.auth import views as auth_views
from bussnis import views
from bussnis.views import CustomLoginView

urlpatterns = [
    # Authentication URLs
    path('login/', CustomLoginView.as_view(), name='login'),
    path('signup/', views.signup_view, name="signup"),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Password Reset URLs
    path('reset/', 
         auth_views.PasswordResetView.as_view(template_name='forgot.html'),
         name='password_reset'),

    path('password-done/', 
         auth_views.PasswordResetDoneView.as_view(template_name='forgotdone.html'), 
         name='password_reset_done'),

    path('reset/confirm', 
         auth_views.PasswordResetConfirmView.as_view(template_name='forgotcontinue.html'), 
         name='password_reset_confirm'),

    path('reset/done/', 
         auth_views.PasswordResetCompleteView.as_view(template_name='forgotdone.html'), 
         name='password_reset_complete'),

    # Home and Dashboard
    path('home/', views.home_view, name='home'),
    path('', CustomLoginView.as_view()),  # الصفحة الرئيسية دلوقتي Login
    path('dev/', views.dev_view, name='dev'),

    # Escrow System URLs
    path('escrow/', include([
        path('dashboard/', views.escrow_dashboard, name='escrow_dashboard'),
        path('create/', views.create_transaction, name='create_transaction'),
        path('transaction/<str:transaction_id>/', views.transaction_detail, name='transaction_detail'),
        path('transaction/<str:transaction_id>/confirm/', views.confirm_transaction, name='confirm_transaction'),
        path('transaction/<str:transaction_id>/complete/', views.complete_transaction, name='complete_transaction'),
        path('transaction/<str:transaction_id>/cancel/', views.cancel_transaction, name='cancel_transaction'),
        path('transaction/<str:transaction_id>/dispute/', views.create_dispute, name='create_dispute'),
        path('add-funds/', views.add_funds, name='add_funds'),
        path('transactions/', views.transaction_list, name='transaction_list'),
        path('dev/approve/<str:transaction_id>/', views.dev_approve_transaction, name='dev_approve_transaction'),
        path('dev/reject/<str:transaction_id>/', views.dev_reject_transaction, name='dev_reject_transaction'),
    ])),
]