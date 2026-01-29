from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponseForbidden
from django.contrib.auth.forms import UserCreationForm
from django import forms
from ...models import User, Employee, Student, Position, Group, Talon, Benefit
from django.contrib.auth.hashers import make_password

def is_admin(user):
    return user.is_authenticated and (user.is_superuser or hasattr(user, 'employee'))

class UserCreationFormWithRole(UserCreationForm):
    """Форма создания пользователя с дополнительными полями"""
    last_name = forms.CharField(label='Фамилия', max_length=150, required=True)
    first_name = forms.CharField(label='Имя', max_length=150, required=True)
    patronymic = forms.CharField(label='Отчество', max_length=100, required=False)
    email = forms.EmailField(label='Email', required=True)
    phone = forms.CharField(label='Телефон', max_length=20, required=False)
    birth_date = forms.DateField(label='Дата рождения', required=False, 
                                widget=forms.DateInput(attrs={'type': 'date'}))
    is_active = forms.BooleanField(label='Активен', initial=True, required=False)
    is_staff = forms.BooleanField(label='Персонал', initial=False, required=False)
    is_superuser = forms.BooleanField(label='Администратор', initial=False, required=False)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'last_name', 'first_name', 'patronymic',
                 'phone', 'birth_date', 'is_active', 'is_staff', 'is_superuser']

class EmployeeForm(forms.ModelForm):
    """Форма для сотрудника"""
    class Meta:
        model = Employee
        fields = ['position']
        widgets = {
            'position': forms.Select(attrs={'class': 'form-select'})
        }

class StudentForm(forms.ModelForm):
    """Форма для студента"""
    class Meta:
        model = Student
        fields = ['group', 'talon', 'benefits']
        widgets = {
            'group': forms.Select(attrs={'class': 'form-select'}),
            'talon': forms.Select(attrs={'class': 'form-select'}),
            'benefits': forms.SelectMultiple(attrs={'class': 'form-select', 'size': '5'})
        }

@login_required
@user_passes_test(is_admin)
def user_list(request):
    """Список пользователей с фильтрацией по ролям и статусу"""
    role = request.GET.get('role', 'all')  # По умолчанию все пользователи
    status = request.GET.get('status', 'active')  # По умолчанию активные
    search_query = request.GET.get('search', '')
    page_number = request.GET.get('page', 1)
    
    # Базовый запрос
    users = User.all_objects.all().order_by('-date_joined')
    
    # Фильтрация по роли
    if role == 'employee':
        users = users.filter(employee__isnull=False)
    elif role == 'student':
        users = users.filter(student__isnull=False)
    elif role == 'admin':
        users = users.filter(is_superuser=True)
    elif role == 'all':
        # Все пользователи
        pass
    
    # Фильтрация по статусу
    if status == 'active':
        users = users.filter(is_deleted=False, is_active=True)
    elif status == 'inactive':
        users = users.filter(is_deleted=False, is_active=False)
    elif status == 'deleted':
        users = users.filter(is_deleted=True)
    elif status == 'all_status':
        # Все статусы
        pass
    
    # Поиск
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(patronymic__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    # Статистика
    total_count = users.count()
    active_count = users.filter(is_deleted=False, is_active=True).count()
    inactive_count = users.filter(is_deleted=False, is_active=False).count()
    deleted_count = users.filter(is_deleted=True).count()
    
    # Пагинация
    paginator = Paginator(users, 20)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'role': role,
        'status': status,
        'search_query': search_query,
        'total_count': total_count,
        'active_count': active_count,
        'inactive_count': inactive_count,
        'deleted_count': deleted_count,
    }
    return render(request, 'admin/users/list.html', context)

@login_required
@user_passes_test(is_admin)
def user_detail(request, user_id):
    """Детальная информация о пользователе"""
    user = get_object_or_404(User, id=user_id)
    
    context = {
        'user_obj': user,
    }
    return render(request, 'admin/users/detail.html', context)

@login_required
@user_passes_test(is_admin)
def user_create(request):
    """Создание нового пользователя"""
    user_type = request.GET.get('type', 'employee')
    
    if request.method == 'POST':
        form = UserCreationFormWithRole(request.POST)
        
        if form.is_valid():
            # Сохраняем пользователя
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password1'])
            user.save()
            
            # Создаем связанные объекты в зависимости от типа
            if user_type == 'employee' and 'position' in request.POST:
                position = get_object_or_404(Position, id=request.POST['position'])
                Employee.objects.create(user=user, position=position)
                messages.success(request, f'Сотрудник {user.get_full_name()} успешно создан')
                
            elif user_type == 'student' and 'group' in request.POST:
                group = get_object_or_404(Group, id=request.POST['group'])
                talon = get_object_or_404(Talon, id=request.POST['talon']) if request.POST.get('talon') else None
                
                student = Student.objects.create(
                    user=user,
                    group=group,
                    talon=talon
                )
                
                if 'benefits' in request.POST:
                    benefits = Benefit.objects.filter(id__in=request.POST.getlist('benefits'))
                    student.benefits.set(benefits)
                
                messages.success(request, f'Студент {user.get_full_name()} успешно создан')
                
            else:
                messages.success(request, f'Пользователь {user.get_full_name()} успешно создан')
            
            return redirect('admin_user_detail', user_id=user.id)
    else:
        form = UserCreationFormWithRole()
    
    # Подготавливаем контекст
    positions = Position.objects.filter(is_deleted=False)
    groups = Group.objects.filter(is_deleted=False)
    talons = Talon.objects.filter(is_deleted=False, is_active=True)
    benefits = Benefit.objects.filter(is_deleted=False)
    
    employee_form = EmployeeForm()
    student_form = StudentForm()
    
    context = {
        'form': form,
        'user_type': user_type,
        'positions': positions,
        'groups': groups,
        'talons': talons,
        'benefits': benefits,
        'employee_form': employee_form,
        'student_form': student_form,
    }
    return render(request, 'admin/users/form.html', context)

@login_required
@user_passes_test(is_admin)
def user_edit(request, user_id):
    """Редактирование пользователя"""
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = UserCreationFormWithRole(request.POST, instance=user)
        
        if form.is_valid():
            # Обновляем пароль, если он был изменен
            if form.cleaned_data['password1']:
                user.set_password(form.cleaned_data['password1'])
            
            user = form.save()
            
            # Обновляем связанные объекты
            if hasattr(user, 'employee') and 'position' in request.POST:
                position = get_object_or_404(Position, id=request.POST['position'])
                user.employee.position = position
                user.employee.save()
                
            elif hasattr(user, 'student') and 'group' in request.POST:
                group = get_object_or_404(Group, id=request.POST['group'])
                talon = get_object_or_404(Talon, id=request.POST['talon']) if request.POST.get('talon') else None
                
                user.student.group = group
                user.student.talon = talon
                user.student.save()
                
                if 'benefits' in request.POST:
                    benefits = Benefit.objects.filter(id__in=request.POST.getlist('benefits'))
                    user.student.benefits.set(benefits)
            
            messages.success(request, f'Пользователь {user.get_full_name()} успешно обновлен')
            return redirect('admin_user_detail', user_id=user.id)
    else:
        form = UserCreationFormWithRole(instance=user)
    
    # Определяем тип пользователя
    if user.is_superuser:
        user_type = 'admin'
    elif hasattr(user, 'employee'):
        user_type = 'employee'
    elif hasattr(user, 'student'):
        user_type = 'student'
    else:
        user_type = 'user'
    
    # Подготавливаем формы для связанных объектов
    positions = Position.objects.filter(is_deleted=False)
    groups = Group.objects.filter(is_deleted=False)
    talons = Talon.objects.filter(is_deleted=False, is_active=True)
    benefits = Benefit.objects.filter(is_deleted=False)
    
    employee_form = None
    student_form = None
    
    if hasattr(user, 'employee'):
        employee_form = EmployeeForm(instance=user.employee)
    else:
        employee_form = EmployeeForm()
    
    if hasattr(user, 'student'):
        student_form = StudentForm(instance=user.student)
    else:
        student_form = StudentForm()
    
    context = {
        'form': form,
        'user_type': user_type,
        'positions': positions,
        'groups': groups,
        'talons': talons,
        'benefits': benefits,
        'employee_form': employee_form,
        'student_form': student_form,
    }
    return render(request, 'admin/users/form.html', context)

@login_required
@user_passes_test(is_admin)
def user_toggle(request, user_id):
    """Активация/деактивация пользователя"""
    user = get_object_or_404(User, id=user_id)
    
    if user != request.user:  # Нельзя деактивировать себя
        user.is_active = not user.is_active
        user.save()
        
        messages.success(
            request, 
            f"Пользователь {user.get_full_name()} {'активирован' if user.is_active else 'деактивирован'}"
        )
    else:
        messages.error(request, "Вы не можете деактивировать свой собственный аккаунт")
    
    return redirect('admin_user_detail', user_id=user.id)

@login_required
@user_passes_test(is_admin)
def user_soft_delete(request, user_id):
    """Мягкое удаление пользователя"""
    user = get_object_or_404(User, id=user_id)
    
    if user != request.user:  # Нельзя удалить себя
        user.soft_delete()
        messages.success(request, f"Пользователь {user.get_full_name()} перемещен в архив")
    else:
        messages.error(request, "Вы не можете удалить свой собственный аккаунт")
    
    return redirect('admin_users')

@login_required
@user_passes_test(is_admin)
def user_hard_delete(request, user_id):
    """Полное удаление пользователя из базы данных"""
    user = get_object_or_404(User, id=user_id)
    
    if user != request.user:  # Нельзя удалить себя
        full_name = user.get_full_name()
        user.hard_delete()
        messages.success(request, f"Пользователь {full_name} полностью удален из базы данных")
    else:
        messages.error(request, "Вы не можете удалить свой собственный аккаунт")
    
    return redirect('admin_users')

@login_required
@user_passes_test(is_admin)
def user_restore(request, user_id):
    """Восстановление пользователя из архива"""
    user = get_object_or_404(User, id=user_id)
    
    user.restore()
    messages.success(request, f"Пользователь {user.get_full_name()} восстановлен")
    
    return redirect('admin_user_detail', user_id=user.id)

@login_required
@user_passes_test(is_admin)
def users_mass_delete(request):
    """Массовое удаление пользователей"""
    if request.method == 'POST':
        user_ids = request.POST.get('user_ids', '').split(',')
        
        if user_ids:
            # Фильтруем, чтобы пользователь не мог удалить себя
            users_to_delete = User.all_objects.filter(
                id__in=user_ids
            ).exclude(id=request.user.id)
            
            count = 0
            for user in users_to_delete:
                user.soft_delete()
                count += 1
            
            messages.success(request, f"Удалено пользователей: {count}")
    
    return redirect('admin_users')

@login_required
@user_passes_test(is_admin)
def get_user_stats(request):
    """Получение статистики по пользователям для AJAX"""
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        stats = {
            'total': User.all_objects.count(),
            'active': User.objects.filter(is_active=True).count(),
            'inactive': User.objects.filter(is_active=False).count(),
            'deleted': User.all_objects.filter(is_deleted=True).count(),
            'employees': Employee.objects.filter(is_deleted=False).count(),
            'students': Student.objects.filter(is_deleted=False).count(),
            'admins': User.objects.filter(is_superuser=True).count(),
        }
        return JsonResponse(stats)
    return HttpResponseForbidden()

