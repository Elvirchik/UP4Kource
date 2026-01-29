from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager 
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from datetime import date
from django.db.models import Sum


class SoftDeleteModel(models.Model):
    """Абстрактная модель для soft delete (мягкого удаления)"""
    is_deleted = models.BooleanField('Удален', default=False)
    deleted_at = models.DateTimeField('Дата удаления', null=True, blank=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        """Мягкое удаление"""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()

    def restore(self):
        """Восстановление из удаленных"""
        self.is_deleted = False
        self.deleted_at = None
        self.save()

    def delete(self, *args, **kwargs):
        """По умолчанию - мягкое удаление"""
        self.soft_delete()


class SoftDeleteManager(models.Manager):
    """Менеджер для работы с soft delete"""

    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)

    def all_with_deleted(self):
        return super().get_queryset()

    def deleted(self):
        return super().get_queryset().filter(is_deleted=True)


class User(AbstractUser, SoftDeleteModel):
    """Модель пользователя с soft delete"""
    patronymic = models.CharField('Отчество', max_length=100, blank=True, null=True)
    birth_date = models.DateField('Дата рождения', null=True, blank=True)
    phone = models.CharField('Номер телефона', max_length=20, blank=True)
    email = models.EmailField('Почта', blank=True)

    objects = UserManager()

    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['last_name', 'first_name']

    def __str__(self):
        parts = [self.last_name, self.first_name]
        if self.patronymic:
            parts.append(self.patronymic)
        return " ".join(parts)

    @property
    def is_student(self):
        """Проверяет, является ли пользователь студентом"""
        return hasattr(self, 'student') and not self.student.is_deleted

    @property
    def is_employee(self):
        """Проверяет, является ли пользователь сотрудником"""
        return hasattr(self, 'employee') and not self.employee.is_deleted

    def get_role(self):
        """Возвращает роль пользователя"""
        if self.is_superuser:
            return 'superadmin'
        elif self.is_employee:
            return self.employee.position.name
        elif self.is_student:
            return 'student'
        else:
            return 'unknown'

    def delete(self, *args, **kwargs):
        """Переопределяем delete для мягкого удаления"""
        self.soft_delete()

    def hard_delete(self):
        """Полное удаление пользователя"""
        super().delete()


class Department(SoftDeleteModel):
    """Отделение"""
    name = models.CharField('Название отделения', max_length=255, unique=True)

    objects = SoftDeleteManager()  
    all_objects = models.Manager() 

    class Meta:
        verbose_name = 'Отделение'
        verbose_name_plural = 'Отделения'

    def __str__(self):
        return self.name
    
    def delete(self, *args, **kwargs):
        """Переопределяем delete для мягкого удаления с проверкой связей"""
        # Проверяем, есть ли связанные специальности
        if Speciality.objects.filter(department=self, is_deleted=False).exists():
            raise ValueError(f'Нельзя удалить отделение "{self.name}", так как в нем есть специальности.')
        return super().delete(*args, **kwargs)


class Speciality(SoftDeleteModel):
    """Специальность"""
    name = models.CharField('Название специальности', max_length=255, unique=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        verbose_name='Отделение',
        limit_choices_to={'is_deleted': False}
    )

    objects = SoftDeleteManager()  
    all_objects = models.Manager() 

    class Meta:
        verbose_name = 'Специальность'
        verbose_name_plural = 'Специальности'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.department})"


class Qualification(SoftDeleteModel):
    """Квалификация"""
    name = models.CharField('Название квалификации', max_length=255, unique=True)
    speciality = models.ForeignKey(
        Speciality,
        on_delete=models.PROTECT,
        verbose_name='Специальность',
        limit_choices_to={'is_deleted': False}
    )

    objects = SoftDeleteManager()  
    all_objects = models.Manager() 

    class Meta:
        verbose_name = 'Квалификация'
        verbose_name_plural = 'Квалификации'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.speciality})"


class Position(SoftDeleteModel):
    """Должность"""
    name = models.CharField('Название должности', max_length=255, unique=True)

    # Типы должностей для группировки
    class PositionType(models.TextChoices):
        ADMIN = 'admin', 'Администрация'
        ACCOUNTING = 'accounting', 'Бухгалтерия/Экономисты'
        TEACHER = 'teacher', 'Преподаватель'
        CURATOR = 'curator', 'Куратор'
        OTHER = 'other', 'Другое'

    position_type = models.CharField(
        'Тип должности',
        max_length=20,
        choices=PositionType.choices,
        default=PositionType.OTHER
    )

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Должность'
        verbose_name_plural = 'Должности'
        ordering = ['name']

    def __str__(self):
        return self.name


class Employee(SoftDeleteModel):
    """Сотрудник"""
    position = models.ForeignKey(
        Position,
        on_delete=models.PROTECT,
        verbose_name='Должность',
        limit_choices_to={'is_deleted': False}
    )
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        verbose_name='Пользователь',
        limit_choices_to={'is_deleted': False}
    )

    objects = SoftDeleteManager()  
    all_objects = models.Manager() 

    class Meta:
        verbose_name = 'Сотрудник'
        verbose_name_plural = 'Сотрудники'
        ordering = ['user__last_name', 'user__first_name']

    def __str__(self):
        return f"{self.user} ({self.position})"

    def save(self, *args, **kwargs):
        # При создании сотрудника устанавливаем флаг is_staff
        is_new = not self.pk
        if is_new:
            self.user.is_staff = True
            self.user.save()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """При удалении сотрудника также помечаем пользователя как удаленного"""
        if self.user and not self.user.is_deleted:
            self.user.soft_delete()
        super().delete(*args, **kwargs)

    def restore(self):
        """При восстановлении сотрудника также восстанавливаем пользователя"""
        super().restore()
        if self.user and self.user.is_deleted:
            self.user.restore()


class Group(SoftDeleteModel):
    """Группа студентов"""
    name = models.CharField('Название группы', max_length=50, unique=True)
    employee = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Куратор/Преподаватель',
        limit_choices_to={'is_deleted': False}
    )
    qualification = models.ForeignKey(
        Qualification,
        on_delete=models.PROTECT,
        verbose_name='Квалификация',
        limit_choices_to={'is_deleted': False}
    )

    objects = SoftDeleteManager()  
    all_objects = models.Manager() 

    class Meta:
        verbose_name = 'Группа'
        verbose_name_plural = 'Группы'
        ordering = ['name']

    def __str__(self):
        return self.name

    def student_count(self):
        """Количество студентов в группе"""
        return self.student_set.filter(is_deleted=False).count()


class Benefit(SoftDeleteModel):
    """Льгота - только название и тип"""
    name = models.CharField('Название льготы', max_length=255, unique=True)
    description = models.TextField('Описание льготы', blank=True, null=True)

    class BenefitType(models.TextChoices):
        STATE = 'state', 'Государственная'
        SOCIAL = 'social', 'Социальная'
        SPORTS = 'sports', 'Спортивная'
        OTHER = 'other', 'Другая'

    benefit_type = models.CharField(
        'Тип льготы',
        max_length=20,
        choices=BenefitType.choices,
        default=BenefitType.SOCIAL
    )

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Льгота'
        verbose_name_plural = 'Льготы'
        ordering = ['name']

    def __str__(self):
        return self.name

    def student_count(self):
        """Количество студентов с этой льготой"""
        return self.student_set.filter(is_deleted=False).count()


class Sponsorship(SoftDeleteModel):
    """Спонсирование - финансирование"""
    name = models.CharField('Название спонсирования', max_length=255, unique=True)
    sponsor = models.CharField('Спонсор/Источник', max_length=255)
    funding_amount = models.DecimalField('Сумма спонсирования', max_digits=10, decimal_places=2)
    remaining_funds = models.DecimalField('Остаток средств', max_digits=10, decimal_places=2, default=0)
    start_date = models.DateField('Дата начала', default=timezone.now)
    end_date = models.DateField('Дата окончания', null=True, blank=True)
    is_active = models.BooleanField('Активно', default=True)

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Спонсирование'
        verbose_name_plural = 'Спонсирования'
        ordering = ['-start_date', 'name']

    def __str__(self):
        return f"{self.name} ({self.sponsor}) - {self.remaining_funds}/{self.funding_amount} руб."

    def save(self, *args, **kwargs):
        if not self.pk:  # Если это новый объект
            self.remaining_funds = self.funding_amount
        super().save(*args, **kwargs)

    def update_remaining_funds(self, amount):
        """Обновить остаток средств после выдачи талонов"""
        if self.remaining_funds >= amount:
            self.remaining_funds -= amount
            self.save()
            return True
        return False

    def refund_amount(self, amount):
        """Возврат средств (при отмене выдачи талонов)"""
        self.remaining_funds += amount
        self.save()

    @property
    def used_percentage(self):
        """Процент использованных средств"""
        if self.funding_amount > 0:
            used_amount = self.funding_amount - self.remaining_funds
            return (used_amount / self.funding_amount) * 100
        return 0

    @property
    def used_amount(self):
        """Использованная сумма"""
        return self.funding_amount - self.remaining_funds

    @property
    def is_expired(self):
        """Проверяет, истекло ли спонсирование"""
        if self.end_date:
            return date.today() > self.end_date
        return False

    def distribution_count(self):
        """Количество выдач талонов по этому спонсированию"""
        return TalonDistribution.objects.filter(sponsorship=self, is_deleted=False).count()

    def student_count(self):
        """Количество студентов с этим спонсированием"""
        return Student.objects.filter(sponsorship=self, is_deleted=False).count()


class Talon(SoftDeleteModel):
    """Талон"""
    name = models.CharField('Название талона', max_length=255, unique=True)
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)
    description = models.TextField('Описание', blank=True, null=True)

    # Простая связь с спонсированием - откуда берутся деньги
    sponsorship = models.ForeignKey(
        Sponsorship,
        on_delete=models.SET_NULL,  # Если спонсирование удалено, не удаляем талон
        null=True,
        blank=True,
        verbose_name='Источник финансирования',
        related_name='talons',  # Чтобы получить все талоны спонсирования
        limit_choices_to={'is_deleted': False}
    )

    is_active = models.BooleanField('Активен', default=True)

    objects = SoftDeleteManager()  
    all_objects = models.Manager() 

    class Meta:
        verbose_name = 'Талон'
        verbose_name_plural = 'Талоны'
        ordering = ['name']

    def __str__(self):
        if self.sponsorship:
            return f"{self.name} - {self.price} руб. ({self.sponsorship.name})"
        return f"{self.name} - {self.price} руб."

    def distribution_count(self):
        """Количество выдач этого талона"""
        return TalonDistribution.objects.filter(talon=self, is_deleted=False).count()

    def student_count(self):
        """Количество студентов с этим талоном"""
        return Student.objects.filter(talon=self, is_deleted=False).count()


class Student(SoftDeleteModel):
    """Студент"""
    group = models.ForeignKey(
        Group,
        on_delete=models.PROTECT,
        verbose_name='Группа',
        limit_choices_to={'is_deleted': False}
    )
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        verbose_name='Пользователь',
        limit_choices_to={'is_deleted': False}
    )
    talon = models.ForeignKey(
        Talon,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Текущий талон',
        limit_choices_to={'is_deleted': False}
    )
    talon_count = models.IntegerField(
        'Количество талонов',
        default=0,
        validators=[MinValueValidator(0)]
    )
    benefits = models.ManyToManyField(
        Benefit,
        blank=True,
        verbose_name='Льготы',
        limit_choices_to={'is_deleted': False}
    )
    sponsorship = models.ForeignKey(
        Sponsorship,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Спонсирование по умолчанию',
        limit_choices_to={'is_deleted': False}
    )

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Студент'
        verbose_name_plural = 'Студенты'
        ordering = ['user__last_name', 'user__first_name']

    def __str__(self):
        return str(self.user)

    def save(self, *args, **kwargs):
        # Если у студента указан талон и у этого талона есть спонсирование,
        # автоматически проставляем его студенту.
        if self.talon and self.talon.sponsorship:
            self.sponsorship = self.talon.sponsorship
        super().save(*args, **kwargs)

    def has_benefit(self, benefit_name):
        """Проверяет, есть ли у студента определенная льгота"""
        return self.benefits.filter(name=benefit_name, is_deleted=False).exists()

    def delete(self, *args, **kwargs):
        """При удалении студента также помечаем пользователя как удаленного"""
        if self.user and not self.user.is_deleted:
            self.user.soft_delete()
        super().delete(*args, **kwargs)

    def restore(self):
        """При восстановлении студента также восстанавливаем пользователя"""
        super().restore()
        if self.user and self.user.is_deleted:
            self.user.restore()


class Subject(SoftDeleteModel):
    """Предмет"""
    name = models.CharField('Название предмета', max_length=255, unique=True)

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Предмет'
        verbose_name_plural = 'Предметы'
        ordering = ['name']

    def __str__(self):
        return self.name


class TeacherSubject(SoftDeleteModel):
    """Предмет преподавателя (связь многие-ко-многим)"""
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        verbose_name='Предмет',
        limit_choices_to={'is_deleted': False}
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        verbose_name='Преподаватель',
        limit_choices_to={'is_deleted': False}
    )

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Предмет преподавателя'
        verbose_name_plural = 'Предметы преподавателей'
        unique_together = ['subject', 'employee']
        ordering = ['subject__name']

    def __str__(self):
        return f"{self.subject} - {self.employee}"


class PairTime(SoftDeleteModel):
    """Время пар"""
    pair_number = models.IntegerField(
        'Номер пары',
        validators=[MinValueValidator(1), MaxValueValidator(8)]
    )
    start_time = models.TimeField('Время начала')
    end_time = models.TimeField('Время окончания')

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Время пары'
        verbose_name_plural = 'Время пар'
        ordering = ['pair_number']

    def __str__(self):
        return f"Пара {self.pair_number} ({self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')})"


class Schedule(SoftDeleteModel):
    """Расписание пар"""
    pair_time = models.ForeignKey(
        PairTime,
        on_delete=models.CASCADE,
        verbose_name='Время пары',
        limit_choices_to={'is_deleted': False}
    )
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        verbose_name='Группа',
        limit_choices_to={'is_deleted': False}
    )
    date = models.DateField('Дата пары')
    teacher_subject = models.ForeignKey(
        TeacherSubject,
        on_delete=models.CASCADE,
        verbose_name='Предмет и преподаватель',
        limit_choices_to={'is_deleted': False}
    )

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Расписание'
        verbose_name_plural = 'Расписание'
        ordering = ['date', 'pair_time']
        unique_together = ['pair_time', 'group', 'date']

    def __str__(self):
        return f"{self.date} - {self.pair_time} - {self.group} - {self.teacher_subject}"


class Attendance(SoftDeleteModel):
    """Присутствующие на занятиях"""
    schedule = models.ForeignKey(
        Schedule,
        on_delete=models.CASCADE,
        verbose_name='Расписание',
        limit_choices_to={'is_deleted': False}
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        verbose_name='Студент',
        limit_choices_to={'is_deleted': False}
    )

    PRESENCE_CHOICES = [
        ('present', 'Присутствовал'),
        ('absent', 'Отсутствовал'),
        ('late', 'Опоздал'),
    ]

    presence = models.CharField('Присутствие', max_length=10, choices=PRESENCE_CHOICES)

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Посещаемость'
        verbose_name_plural = 'Посещаемость'
        unique_together = ['schedule', 'student']

    def __str__(self):
        return f"{self.student} - {self.schedule.date} - {self.get_presence_display()}"

    @property
    def subject(self):
        return self.schedule.teacher_subject.subject if self.schedule and self.schedule.teacher_subject else None


class TalonDistribution(SoftDeleteModel):
    """Выдача талонов"""
    talon = models.ForeignKey(
        Talon,
        on_delete=models.CASCADE,
        verbose_name='Талон',
        limit_choices_to={'is_deleted': False}
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        verbose_name='Студент',
        null=True,
        blank=True,
        limit_choices_to={'is_deleted': False}
    )
    sponsorship = models.ForeignKey(
        Sponsorship,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Источник финансирования',
        limit_choices_to={'is_deleted': False}
    )
    quantity = models.IntegerField(
        'Количество',
        default=1,
        validators=[MinValueValidator(1)]
    )
    total_amount = models.DecimalField('Общая сумма', max_digits=10, decimal_places=2)
    issue_date = models.DateTimeField('Дата выдачи', default=timezone.now)
    issued_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Выдал',
        related_name='issued_talons',
        limit_choices_to={'is_deleted': False}
    )
    notes = models.TextField('Примечания', blank=True, null=True)

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = 'Выдача талонов'
        verbose_name_plural = 'Выдача талонов'
        ordering = ['-issue_date']

    def __str__(self):
        student_name = str(self.student) if self.student else "Не указан"
        return f"Выдача {self.talon} студенту {student_name} - {self.quantity} шт."

    def save(self, *args, **kwargs):
        # Рассчитываем общую сумму
        if self.talon and self.quantity:
            self.total_amount = self.talon.price * self.quantity

        is_new = self.pk is None

        try:
            if is_new:
                # При создании новой записи
                if self.sponsorship:
                    # Проверяем достаточно ли средств
                    if self.total_amount > self.sponsorship.remaining_funds:
                        raise ValueError(
                            f"Недостаточно средств в спонсировании. "
                            f"Доступно: {self.sponsorship.remaining_funds}, "
                            f"требуется: {self.total_amount}"
                        )

                    super().save(*args, **kwargs)

                    # Обновляем остаток средств в спонсировании
                    if self.sponsorship.update_remaining_funds(self.total_amount):
                        # Создаем запись в истории
                        TalonIssueHistory.objects.create(
                            distribution=self,
                            sponsorship=self.sponsorship,
                            amount_used=self.total_amount,
                            remaining_before=self.sponsorship.remaining_funds + self.total_amount,
                            remaining_after=self.sponsorship.remaining_funds
                        )

                        # Обновляем количество талонов у студента
                        if self.student:
                            self.student.talon_count += self.quantity
                            self.student.save()
                    else:
                        # Если не удалось обновить средства, откатываем
                        if self.pk:
                            TalonDistribution.objects.filter(pk=self.pk).delete()
                        raise ValueError("Не удалось обновить остаток средств в спонсировании")
                else:
                    # Сохраняем без спонсирования
                    super().save(*args, **kwargs)

                    # Обновляем количество талонов у студента
                    if self.student:
                        self.student.talon_count += self.quantity
                        self.student.save()
            else:
                # При обновлении существующей записи
                old_distribution = TalonDistribution.objects.get(pk=self.pk)
                old_amount = old_distribution.total_amount

                super().save(*args, **kwargs)

                # Если изменилась сумма или спонсирование
                if old_distribution.sponsorship != self.sponsorship or old_amount != self.total_amount:
                    # Возвращаем средства в старое спонсирование
                    if old_distribution.sponsorship:
                        old_distribution.sponsorship.refund_amount(old_amount)

                    # Вычитаем средства из нового спонсирования
                    if self.sponsorship:
                        if not self.sponsorship.update_remaining_funds(self.total_amount):
                            # Откатываем изменения
                            if old_distribution.sponsorship:
                                old_distribution.sponsorship.update_remaining_funds(old_amount)
                            raise ValueError("Недостаточно средств в новом спонсировании")

        except Exception as e:
            # Логируем ошибку и пробрасываем дальше
            print(f"Ошибка при сохранении TalonDistribution: {e}")
            raise

    def delete(self, *args, **kwargs):
        """Переопределяем удаление для возврата средств"""
        if not self.is_deleted and self.sponsorship:
            # Возвращаем средства в спонсирование
            self.sponsorship.refund_amount(self.total_amount)

            # Уменьшаем количество талонов у студента
            if self.student:
                self.student.talon_count = max(0, self.student.talon_count - self.quantity)
                self.student.save()

        # Вызываем мягкое удаление
        super().delete(*args, **kwargs)

    def hard_delete(self):
        """Полное удаление без возврата средств"""
        super().hard_delete()


class TalonIssueHistory(models.Model):
    """История выдачи талонов для отчетов"""
    distribution = models.ForeignKey(
        TalonDistribution,
        on_delete=models.CASCADE,
        verbose_name='Выдача талонов',
        related_name='history'
    )
    sponsorship = models.ForeignKey(
        Sponsorship,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Спонсирование'
    )
    amount_used = models.DecimalField('Использованная сумма', max_digits=10, decimal_places=2)
    remaining_before = models.DecimalField('Остаток до выдачи', max_digits=10, decimal_places=2)
    remaining_after = models.DecimalField('Остаток после выдачи', max_digits=10, decimal_places=2)
    timestamp = models.DateTimeField('Время операции', auto_now_add=True)

    class Meta:
        verbose_name = 'История выдачи талонов'
        verbose_name_plural = 'История выдачи талонов'
        ordering = ['-timestamp']

    def __str__(self):
        return f"История: {self.distribution} - {self.amount_used} руб."