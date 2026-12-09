from django.urls import path
from .views import (
    SignUpView,
    ProfileUpdate,
    EmailUpdate,
    AdminUserListView,
    AdminToggleUserActiveView,
    AdminToggleStaffView,
    AdminDeleteUserView,
)

urlpatterns = [
    path('signup/', SignUpView.as_view(), name="signup"),
    path('profile/', ProfileUpdate.as_view(), name="profile"),
    path('profile/email/', EmailUpdate.as_view(), name="profile_email"),
    path('admin-usuarios/', AdminUserListView.as_view(), name="admin_users"),
    path('admin-usuarios/<int:pk>/toggle-active/', AdminToggleUserActiveView.as_view(), name="admin_user_toggle_active"),
    path('admin-usuarios/<int:pk>/toggle-staff/', AdminToggleStaffView.as_view(), name="admin_user_toggle_staff"),
    path('admin-usuarios/<int:pk>/delete/', AdminDeleteUserView.as_view(), name="admin_user_delete"),
]
