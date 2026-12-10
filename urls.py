from django.contrib import admin
from django.urls import path
from alerts import views
urlpatterns=[path('',views.request_page),path('security/',views.security),path('api/queue/',views.queue),path('api/action/',views.action),path('admin/',admin.site.urls)]
