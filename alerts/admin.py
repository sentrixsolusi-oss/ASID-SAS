from django.contrib import admin
from .models import Alert
@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display=('id','kind','status','created','acknowledged','completed')
    list_filter=('kind','status')
