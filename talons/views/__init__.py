"""
Пакет views для приложения talons.
Организует разделение views по ролям пользователей.
"""

# Импортируем все admin views для удобного доступа
from .admin_views import (
    admin_dashboard,
    user_list, user_detail, user_create, user_edit, user_toggle,
    user_soft_delete, user_hard_delete, user_restore,
    users_mass_delete, get_user_stats,
    student_list, student_detail
)

# Экспортируем все views
__all__ = [
    'admin_dashboard',
    'user_list', 'user_detail', 'user_create', 'user_edit', 'user_toggle',
    'user_soft_delete', 'user_hard_delete', 'user_restore',
    'users_mass_delete', 'get_user_stats',
    'student_list', 'student_detail',
]