from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, UserRole


class UserChangeForm(forms.ModelForm):
    roles = forms.MultipleChoiceField(
        label='Роли',
        choices=UserRole.choices,
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = User
        fields = '__all__'


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    list_display = ('username', 'first_name', 'last_name', 'roles_display', 'is_active', 'is_staff')
    list_filter = ('is_active', 'is_staff', 'is_superuser')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Роли в системе', {'fields': ('roles',)}),
    )

    @admin.display(description='Роли')
    def roles_display(self, obj):
        return obj.get_roles_display()
