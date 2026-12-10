import os,secrets
from datetime import timedelta
from django.shortcuts import render,redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.utils import timezone
from django.db import transaction
from .models import Alert
KINDS={'A':('Metal Detector – Exit','Maaf Pak, izin kami mau keluar. Mohon bantu buka pintu di area metal detector.'),'B':('Warehouse – Incoming','Maaf Pak, izin ada barang masuk di area warehouse.'),'C':('Warehouse – Outgoing','Maaf Pak, izin ada barang keluar di area warehouse.'),'D':('Security Assistance','Mohon bantuan Security.')}
def request_page(request):
    msg=''
    if request.method=='POST':
        code=os.getenv('REQUEST_CODE','')
        kind=request.POST.get('kind','')
        if not code or not secrets.compare_digest(code,request.POST.get('code','')): msg='Kode akses salah.'
        elif kind not in KINDS: msg='Jenis request tidak valid.'
        else:
            with transaction.atomic():
                if Alert.objects.filter(kind=kind,created__gte=timezone.now()-timedelta(seconds=30)).exists(): msg='Request serupa baru dikirim. Mohon tunggu.'
                else:
                    a=Alert.objects.create(kind=kind); msg=f'Request #{a.pk} berhasil dikirim. Tunggu Security.'
    return render(request,'request.html',{'kinds':KINDS,'msg':msg})
@staff_member_required
def security(request): return render(request,'security.html')
@staff_member_required
def queue(request):
    return JsonResponse({'alerts':[{'id':a.pk,'name':KINDS[a.kind][0],'voice':KINDS[a.kind][1],'status':a.status,'time':timezone.localtime(a.created).strftime('%H:%M:%S')} for a in Alert.objects.exclude(status='Completed').order_by('created')[:100] if a.kind in KINDS]})
@staff_member_required
@require_POST
def action(request):
    now=timezone.now(); act=request.POST.get('action'); pk=request.POST.get('id','')
    if not pk.isdigit(): return JsonResponse({'ok':False},status=400)
    q=Alert.objects.filter(pk=pk)
    if act=='ack': n=q.filter(status='Waiting').update(status='Acknowledged',acknowledged=now)
    elif act=='complete': n=q.filter(status='Acknowledged').update(status='Completed',completed=now)
    else: n=0
    return JsonResponse({'ok':bool(n)})
