from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'Система управления предприятием'
admin.site.site_title = 'Система управления предприятием'
admin.site.index_title = 'Панель управления'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('web_ui.urls')),
    path('api/', include('scheduling.urls')),
]
