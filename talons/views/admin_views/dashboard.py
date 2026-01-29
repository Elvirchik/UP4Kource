from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render
from ...models import (  # Исправлено
    Student, TalonDistribution, Sponsorship, 
    Talon, Employee, Group, Attendance
)
from django.db.models import Sum, Count, Q
from datetime import date, timedelta
from django.utils import timezone

def is_admin(user):
    return user.is_authenticated and (user.is_superuser or hasattr(user, 'employee'))

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """Главная панель администратора"""
    
    # Основная статистика
    total_students = Student.objects.count()
    total_employees = Employee.objects.count()
    total_groups = Group.objects.count()
    
    # Статистика за сегодня
    today = date.today()
    today_distributions = TalonDistribution.objects.filter(
        issue_date__date=today
    ).aggregate(
        total_count=Sum('quantity'),
        total_amount=Sum('total_amount')
    )
    
    # Статистика спонсирования
    active_sponsorships = Sponsorship.objects.filter(
        is_active=True, is_deleted=False
    ).aggregate(
        total_funds=Sum('funding_amount'),
        remaining_funds=Sum('remaining_funds')
    )
    
    # Расчет процента использованных средств
    total_funds = active_sponsorships['total_funds'] or 0
    remaining_funds = active_sponsorships['remaining_funds'] or 0
    
    if total_funds > 0:
        used_percentage = ((total_funds - remaining_funds) / total_funds) * 100
    else:
        used_percentage = 0
    
    # Последние выдачи талонов
    recent_distributions = TalonDistribution.objects.filter(
        is_deleted=False
    ).select_related('student', 'talon', 'issued_by')[:10]
    
    # Статистика по группам
    groups_with_stats = Group.objects.annotate(
        student_count=Count('student', filter=Q(student__is_deleted=False))
    ).order_by('name')[:5]
    
    # Спонсирования с низким остатком
    low_funds_sponsorships = Sponsorship.objects.filter(
        remaining_funds__lt=10000,
        is_active=True,
        is_deleted=False
    ).order_by('remaining_funds')[:5]
    
    context = {
        'total_students': total_students,
        'total_employees': total_employees,
        'total_groups': total_groups,
        'today_count': today_distributions['total_count'] or 0,
        'today_amount': today_distributions['total_amount'] or 0,
        'total_funds': total_funds,
        'remaining_funds': remaining_funds,
        'used_percentage': round(used_percentage, 1),  # Округляем до 1 знака
        'recent_distributions': recent_distributions,
        'groups_with_stats': groups_with_stats,
        'low_funds_sponsorships': low_funds_sponsorships,
        'today': today,
    }
    
    return render(request, 'admin/dashboard.html', context)