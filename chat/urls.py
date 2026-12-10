from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.inbox, name='inbox'),
    path('destinatarios/', views.share_targets, name='share_targets'),
    path('<str:username>/', views.thread, name='thread'),
    path('<str:username>/enviar/', views.send, name='send'),
    path('<str:username>/nuevos/', views.poll, name='poll'),
    path('<str:username>/compartir/', views.share_post, name='share_post'),
]
