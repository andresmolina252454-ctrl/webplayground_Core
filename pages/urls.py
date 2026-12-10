from django.urls import path
from .views import (
    PageListView, PageDetailView, PageCreate, PageUpdate, PageDelete,
    react_page, save_page, pin_page, share_page, comment_page, delete_comment,
)

pages_patterns = ([
    path('', PageListView.as_view(), name='pages'),
    # Funciones sociales (van antes del detalle para evitar choques de rutas)
    path('react/<int:pk>/', react_page, name='react'),
    path('save/<int:pk>/', save_page, name='save'),
    path('pin/<int:pk>/', pin_page, name='pin'),
    path('share/<int:pk>/', share_page, name='share'),
    path('comment/<int:pk>/', comment_page, name='comment'),
    path('comment/delete/<int:pk>/', delete_comment, name='comment_delete'),
    path('<int:pk>/<slug:slug>/', PageDetailView.as_view(), name='page'),
    path('create/', PageCreate.as_view(), name='create'),
    path('update/<int:pk>/', PageUpdate.as_view(), name='update'),
    path('delete/<int:pk>/', PageDelete.as_view(), name='delete'),
], 'pages')