from django.contrib import messages

class SoftDeleteMixin:
    """Миксин для работы с soft delete"""
    
    def soft_delete_object(self, request, obj, success_message=None):
        """Мягкое удаление объекта"""
        obj.soft_delete()
        
        if success_message:
            messages.success(request, success_message)
        else:
            messages.success(request, f'{obj} успешно удален')
    
    def restore_object(self, request, obj, success_message=None):
        """Восстановление объекта"""
        obj.restore()
        
        if success_message:
            messages.success(request, success_message)
        else:
            messages.success(request, f'{obj} успешно восстановлен')
    
    def hard_delete_object(self, request, obj, success_message=None):
        """Полное удаление объекта"""
        obj_name = str(obj)
        obj.delete()
        
        if success_message:
            messages.success(request, success_message)
        else:
            messages.success(request, f'{obj_name} полностью удален')

class ModalMixin:
    """Миксин для работы с модальными окнами"""
    
    def get_modal_context(self, modal_type, **kwargs):
        """Возвращает контекст для модального окна"""
        modal_configs = {
            'soft_delete': {
                'modal_id': 'softDeleteModal',
                'modal_color': 'warning',
                'modal_icon': 'trash',
                'modal_title': 'Мягкое удаление',
                'modal_message': 'Вы уверены, что хотите удалить этот элемент?',
                'confirm_button_text': 'Удалить',
            },
            'hard_delete': {
                'modal_id': 'hardDeleteModal',
                'modal_color': 'danger',
                'modal_icon': 'exclamation-triangle',
                'modal_title': 'Полное удаление',
                'modal_message': 'Вы уверены, что хотите полностью удалить этот элемент?',
                'confirm_button_text': 'Удалить навсегда',
                'additional_info': '⚠️ Это действие необратимо!',
            },
            'restore': {
                'modal_id': 'restoreModal',
                'modal_color': 'success',
                'modal_icon': 'arrow-clockwise',
                'modal_title': 'Восстановление',
                'modal_message': 'Вы уверены, что хотите восстановить этот элемент?',
                'confirm_button_text': 'Восстановить',
            },
        }
        
        config = modal_configs.get(modal_type, {})
        config.update(kwargs)
        return config