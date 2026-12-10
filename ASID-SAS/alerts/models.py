from django.db import models
class Alert(models.Model):
    kind=models.CharField(max_length=30)
    status=models.CharField(max_length=20,default='Waiting')
    created=models.DateTimeField(auto_now_add=True)
    acknowledged=models.DateTimeField(null=True,blank=True)
    completed=models.DateTimeField(null=True,blank=True)
