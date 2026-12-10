from django.db import migrations,models
class Migration(migrations.Migration):
    initial=True
    dependencies=[]
    operations=[migrations.CreateModel(name='Alert',fields=[('id',models.BigAutoField(primary_key=True,serialize=False)),('kind',models.CharField(max_length=30)),('status',models.CharField(default='Waiting',max_length=20)),('created',models.DateTimeField(auto_now_add=True)),('acknowledged',models.DateTimeField(null=True,blank=True)),('completed',models.DateTimeField(null=True,blank=True))])]
