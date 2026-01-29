from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q
from ...models import Student, Group, Benefit, Talon, Sponsorship
from django.core.paginator import Paginator

def is_admin(user):
    return user.is_authenticated and (user.is_superuser or hasattr(user, 'employee'))

@login_required
@user_passes_test(is_admin)
def student_list(request):
    """Список студентов"""
    search_query = request.GET.get('search', '')
    group_filter = request.GET.get('group', '')
    has_benefits = request.GET.get('has_benefits', '')
    
    students = Student.objects.all().select_related(
        'user', 'group', 'talon', 'sponsorship'
    ).order_by('group__name', 'user__last_name')
    
    # Фильтрация по группе
    if group_filter:
        students = students.filter(group_id=group_filter)
    
    # Фильтрация по наличию льгот
    if has_benefits == 'yes':
        students = students.filter(benefits__isnull=False).distinct()
    elif has_benefits == 'no':
        students = students.filter(benefits__isnull=True)
    
    # Поиск
    if search_query:
        students = students.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__patronymic__icontains=search_query) |
            Q(group__name__icontains=search_query)
        )
    
    groups = Group.objects.filter(is_deleted=False)
    paginator = Paginator(students, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'groups': groups,
        'search_query': search_query,
        'selected_group': group_filter,
        'has_benefits': has_benefits,
        'total_students': students.count(),
    }
    return render(request, 'admin/students/student_list.html', context)

@login_required
@user_passes_test(is_admin)
def student_detail(request, student_id):
    """Детальная информация о студенте"""
    student = get_object_or_404(Student, id=student_id)
    
    context = {
        'student': student,
    }
    return render(request, 'admin/students/student_detail.html', context)