"""
Пакет admin_views для административной части приложения.
"""

from .dashboard import admin_dashboard
from .users import (
    user_list, user_detail, user_create, user_edit, 
    user_toggle, user_soft_delete, user_hard_delete, 
    user_restore, users_mass_delete, get_user_stats
)
from .students import student_list, student_detail


__all__ = [
    'admin_dashboard',
    'user_list', 'user_detail', 'user_create', 'user_edit',
    'user_toggle', 'user_soft_delete', 'user_hard_delete',
    'user_restore', 'users_mass_delete', 'get_user_stats',
    'student_list', 'student_detail',
]