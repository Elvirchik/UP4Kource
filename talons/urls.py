from django.urls import path
from django.contrib.auth import views as auth_views
from .views.admin_views import (
    admin_dashboard,
    user_list, user_detail, user_create, user_edit, user_toggle,
    user_soft_delete, user_hard_delete, user_restore,
    users_mass_delete, get_user_stats,
    student_list, student_detail
)

urlpatterns = [
    # Аутентификация
    path('login/', auth_views.LoginView.as_view(
        template_name='login.html',
        redirect_authenticated_user=True
    ), name='login'),
    
    path('logout/', auth_views.LogoutView.as_view(
        next_page='login'
    ), name='logout'),
    
    # Административная панель
    path('admin/dashboard/', admin_dashboard, name='admin_dashboard'),
    
    # Пользователи
    path('admin/users/', user_list, name='admin_users'),
    path('admin/users/create/', user_create, name='admin_user_create'),
    path('admin/users/<int:user_id>/', user_detail, name='admin_user_detail'),
    path('admin/users/<int:user_id>/edit/', user_edit, name='admin_user_edit'),
    path('admin/users/<int:user_id>/toggle/', user_toggle, name='admin_user_toggle'),
    path('admin/users/<int:user_id>/soft-delete/', user_soft_delete, name='admin_user_soft_delete'),
    path('admin/users/<int:user_id>/hard-delete/', user_hard_delete, name='admin_user_hard_delete'),
    path('admin/users/<int:user_id>/restore/', user_restore, name='admin_user_restore'),
    path('admin/users/mass-delete/', users_mass_delete, name='admin_users_mass_delete'),
    path('admin/users/stats/', get_user_stats, name='admin_users_stats'),
    
    # Студенты
    path('admin/students/', student_list, name='admin_students'),
    path('admin/students/<int:student_id>/', student_detail, name='admin_student_detail'),
    
    # Главная страница перенаправляет на дашборд
    path('', admin_dashboard, name='home'),
]