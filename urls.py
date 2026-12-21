from django.contrib import admin
from django.urls import path

from alerts import views
from alerts import device_views


urlpatterns = [

    path('', views.request_page),

    path('security/', views.security),

    path('api/queue/', views.queue),

    path('api/action/', views.action),

    path('api/internal/alerts/', views.internal_alert, name='internal_alert'),

    path(
        'api/device/status/',
        device_views.device_status
    ),

    path(
        'api/device/queue/',
        device_views.device_queue
    ),

    path(
        'api/device/action/',
        device_views.device_action
    ),

    path('admin/', admin.site.urls),

]
