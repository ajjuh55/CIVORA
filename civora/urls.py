"""
URL configuration for civora project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from CivoraApp.views import *

urlpatterns = [
    path('admin/', admin.site.urls),
    path('register/',UserRegView.as_view()),
    path('login/',UserLoginView.as_view()),
    path('complaints/',ComplaintListView.as_view()),
    path('complaints/<int:pk>/',ComplaintDetailsView.as_view()),
    path('departments/',DepartmentView.as_view()),
    path('department-complaints/<int:pk>/', DepartmentComplaintsView.as_view()),
    path('feedback/',FeedbackView.as_view()),
    path('dashboard/',DashboardView.as_view()),
    path('reports/', ReportsView.as_view()),
    path('notifications/',NotificationView.as_view()),
    path('notifications/<int:pk>/',NotificationView.as_view()),
    path('department-dashboard/<int:pk>/', DepartmentDashboardView.as_view()),
    path('complaint-filter/', ComplaintFilterView.as_view()),
    path('locations/', LocationView.as_view()),
    path('locations/<int:pk>/', LocationView.as_view()),

]
