"""Маршруты веб-интерфейса: разделение на Рабочую (/work/) и Административную (/manage/) области."""

from django.urls import path
from .views.auth import CustomLoginView, LogoutView, RootRedirectView
from .views.manage_dashboard import ManageDashboardView
from .views.manage_organization import ManageOrganizationView
from .views.manage_users import ManageUsersView
from .views.work_dashboard import WorkDashboardView
from .views.work_employees import WorkEmployeesView
from .views.work_finance import WorkFinanceView
from .views.work_schedules import WorkScheduleDetailView, WorkSchedulesListView

urlpatterns = [
    # Точка входа и авторизация
    path('', RootRedirectView.as_view(), name='root_redirect'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),

    # === РАБОЧАЯ ОБЛАСТЬ ===
    path('work/', WorkDashboardView.as_view(), name='work_dashboard'),
    path('work/employees/', WorkEmployeesView.as_view(), name='work_employees'),
    path('work/schedules/', WorkSchedulesListView.as_view(), name='work_schedules'),
    path('work/schedules/<int:pk>/', WorkScheduleDetailView.as_view(), name='work_schedule_detail'),
    path('work/finance/', WorkFinanceView.as_view(), name='work_finance'),

    # === АДМИНИСТРАТИВНАЯ ОБЛАСТЬ ===
    path('manage/', ManageDashboardView.as_view(), name='manage_dashboard'),
    path('manage/organization/', ManageOrganizationView.as_view(), name='manage_organization'),
    path('manage/users/', ManageUsersView.as_view(), name='manage_users'),
]
